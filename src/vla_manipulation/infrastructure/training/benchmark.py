"""用同一组 ACT 更新比较示范读取进程数，独立保存吞吐和显存采样。"""

import gc
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from statistics import fmean
from threading import Event
from time import perf_counter

import torch

from src.vla_manipulation.domain.learning.training import indices
from src.vla_manipulation.infrastructure.datasets.batches import Demonstrations
from src.vla_manipulation.infrastructure.datasets.prefetch import training_batches
from src.vla_manipulation.infrastructure.datasets.transforms import Transform
from src.vla_manipulation.infrastructure.policies.act import make_act
from src.vla_manipulation.infrastructure.storage.study_store import canonical, publish
from src.vla_manipulation.infrastructure.training.act_steps import optimize_batch


def _sample_gpu(stop: Event):
    # 按时间采样，避免只在每步完成时观测而遗漏等待读盘的空闲时段。
    start = perf_counter()
    samples = []
    while True:
        samples.append(
            (
                perf_counter() - start,
                torch.cuda.utilization(0),
                torch.cuda.device_memory_used(0) / 2**20,
            )
        )
        if stop.wait(0.2):
            return samples


def _measure(cfg, dataset_dir, manifest, count, warmup, steps):
    torch.manual_seed(cfg["seed"])
    train = indices(manifest, "train")
    demos = Demonstrations(
        dataset_dir, Transform(cfg, manifest["stats"]), cfg["chunk_size"]
    )
    policy = make_act(cfg)
    optimizer = torch.optim.AdamW(
        policy.get_optim_params(), lr=cfg["lr"], weight_decay=cfg["weight_decay"]
    )
    stop = Event()
    history = []
    with training_batches(demos, train, cfg, 0, warmup + steps, count) as batches:
        for step in range(1, warmup + 1):
            history.append(optimize_batch(policy, optimizer, next(batches), cfg, step))
        torch.cuda.synchronize()
        torch.cuda.reset_peak_memory_stats()
        with ThreadPoolExecutor(max_workers=1) as pool:
            monitor = pool.submit(_sample_gpu, stop)
            try:
                started = perf_counter()
                for step in range(warmup + 1, warmup + steps + 1):
                    history.append(
                        optimize_batch(policy, optimizer, next(batches), cfg, step)
                    )
                torch.cuda.synchronize()
                elapsed = perf_counter() - started
            finally:
                stop.set()
            samples = monitor.result()
    row = {
        "workers": count,
        "seconds": elapsed,
        "updates_per_second": steps / elapsed,
        "samples_per_second": steps * cfg["batch_size"] / elapsed,
        "gpu_samples": len(samples),
        "gpu_utilization_pct": fmean(sample[1] for sample in samples),
        "peak_gpu_memory_mib": max(sample[2] for sample in samples),
        "peak_allocated_bytes": torch.cuda.max_memory_allocated(),
        "final_loss": history[-1]["loss"],
    }
    return row, samples, history


def benchmark(
    cfg: dict,
    dataset_dir: Path,
    folder: Path,
    workers: list[int],
    warmup: int,
    steps: int,
) -> dict:
    """逐组重建 ACT 与优化器，只测量预热后的完整更新。

    Args:
        cfg: 与正式训练一致的 ACT 配置。
        dataset_dir: 已校验的示范目录。
        folder: 本次测速专用目录，不保存训练检查点。
        workers: 互不重复的预取进程数，0 为串行参照。
        warmup: 每组不计时的预热更新步数。
        steps: 每组计时的更新步数。

    Returns:
        各组吞吐、整卡采样、进程显存峰值及推荐的预取进程数。

    Raises:
        ValueError: 进程数或步数不合法。
        RuntimeError: 无可用 CUDA 设备。
    """
    if (
        not workers
        or any(type(n) is not int or n < 0 for n in workers)
        or len(set(workers)) != len(workers)
        or min(warmup, steps) < 1
    ):
        raise ValueError("测速进程数应为互异的非负整数，预热与计时步数须为正")
    if not torch.cuda.is_available():
        raise RuntimeError("ACT 测速需要 CUDA")
    manifest = json.loads((dataset_dir / "manifest.json").read_bytes())
    results = []
    for count in workers:
        # 清除前一组已释放的保留显存，整卡采样才可跨组对比。
        gc.collect()
        torch.cuda.empty_cache()
        row, samples, history = _measure(
            cfg, dataset_dir, manifest, count, warmup, steps
        )
        csv = "seconds,gpu_utilization_pct,memory_mib\n" + "".join(
            f"{t},{gpu},{memory}\n" for t, gpu, memory in samples
        )
        publish(folder / f"gpu_{count}.csv", csv.encode())
        publish(
            folder / f"workers_{count}.json", canonical({**row, "history": history})
        )
        results.append(row)
        print(json.dumps(row, allow_nan=False), flush=True)

    # 保留串行对照，优先在并行候选中选取达到最快吞吐 98% 的最小进程数。
    candidates = [row for row in results if row["workers"]] or results
    threshold = max(row["updates_per_second"] for row in candidates) * 0.98
    result = {
        "device": torch.cuda.get_device_name(),
        "seed": cfg["seed"],
        "batch_size": cfg["batch_size"],
        "warmup": warmup,
        "steps": steps,
        "results": results,
        "recommended_workers": min(
            row["workers"]
            for row in candidates
            if row["updates_per_second"] >= threshold
        ),
    }
    publish(folder / "result.json", canonical(result))
    return result
