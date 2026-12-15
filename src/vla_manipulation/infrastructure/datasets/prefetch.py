"""让多个 CPU 进程按绝对更新步预取 ACT 示范，主进程按序接收批次。"""

from collections.abc import Iterator, Mapping
from contextlib import closing, contextmanager

import torch
from torch.utils.data import DataLoader

from src.vla_manipulation.domain.learning.training import sample_batch
from src.vla_manipulation.infrastructure.datasets.batches import (
    Demonstrations,
    RawBatches,
)


@contextmanager
def training_batches(
    demos: Demonstrations,
    train: list[tuple[int, int]],
    cfg: Mapping,
    start: int,
    stop: int,
    workers: int,
) -> Iterator[Iterator[dict]]:
    """在一次训练或测速中按固定顺序返回批次，提前结束也释放预取进程。

    Args:
        demos: 主进程持有的示范读取器和设备变换。
        train: 训练划分内全部轨迹号和帧号。
        cfg: 含采样种子和批次大小的训练配置。
        start: 已完成的绝对更新步数。
        stop: 最后一个要执行的更新步，包含该步。
        workers: CPU 预取进程数，0 表示在主进程同步读取。

    Yields:
        从 start + 1 到 stop 的模型输入迭代器，每次取一批。

    Raises:
        ValueError: 进程数或步数范围无效。
    """
    if type(workers) is not int or workers < 0:
        raise ValueError("ACT 数据预取进程数必须为非负整数")
    if not 0 <= start <= stop:
        raise ValueError("ACT 批次起止步数无效")

    # 只有主进程进行采样，工作进程按完整批次取数。恢复无需消费先前步数的样本。
    samples = (
        sample_batch(train, cfg["seed"], step, cfg["batch_size"])
        for step in range(start + 1, stop + 1)
    )
    if not workers or start == stop:
        with closing(demos.batch(items) for items in samples) as batches:
            yield batches
        return

    # 使用全新的 CPU 读取器，不把主进程的 CUDA 张量和内存映射发给子进程。
    # 为加载器独立设种子，避免创建迭代器消耗模型或断点恢复后的随机数。
    loader = DataLoader(
        RawBatches(demos.path, demos.chunk),
        sampler=samples,
        batch_size=None,
        num_workers=workers,
        multiprocessing_context="spawn",
        prefetch_factor=2,
        pin_memory=torch.device(demos.transform.device).type == "cuda",
        generator=torch.Generator().manual_seed(cfg["seed"]),
    )
    stream = iter(loader)
    try:
        with closing(demos.prepare(raw) for raw in stream) as batches:
            yield batches
    finally:
        # 读盘错误的调用栈可能持续持有迭代器，阻止自动回收。当前锁定的 PyTorch
        # 未提供公开的 close，显式停止锁页线程并等待子进程，避免干扰后续测速。
        stream._shutdown_workers()
