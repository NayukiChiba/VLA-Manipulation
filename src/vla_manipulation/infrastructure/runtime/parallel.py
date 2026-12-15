"""用独立进程并行推进同一设备上的仿真回合。"""

import os
import signal
from collections.abc import Iterator
from concurrent.futures import FIRST_COMPLETED, ProcessPoolExecutor, wait
from multiprocessing import get_context

from src.vla_manipulation.application.ports.evaluation import FailureRecorder, Rollout
from src.vla_manipulation.domain.evaluation.study import Case

# 只在 spawn 创建的工作进程中绑定一次。每个回合只跨进程传递 Case。
_evaluate: Rollout


def _initialize(evaluate: Rollout) -> None:
    global _evaluate
    # 中断由调度进程接收，已开始的回合仍可完成原子归档。
    signal.signal(signal.SIGINT, signal.SIG_IGN)
    os.environ.setdefault("OMP_NUM_THREADS", "1")
    os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
    os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
    _evaluate = evaluate


def _run(case: Case) -> None:
    _evaluate(case)


def parallel(
    cases: Iterator[Case], evaluate: Rollout, failure: FailureRecorder, *, workers: int
) -> int:
    """按空闲进程数补发任务，失败后停止派发并等待已开始的回合归档。

    Args:
        cases: 已去除可复用回合、受总预算约束的迭代器。
        evaluate: 可序列化的延迟加载策略，进程间不共享 CUDA 或 EGL 状态。
        failure: 主进程的异常归档函数。
        workers: 同时在途的回合数上限。

    Returns:
        实际完成的回合数，包含正常的任务超时。
    """
    if workers < 2:
        raise ValueError("并行评测需要至少两个工作进程")
    completed = 0
    pending = {}
    with ProcessPoolExecutor(
        max_workers=workers,
        mp_context=get_context("spawn"),
        initializer=_initialize,
        initargs=(evaluate,),
    ) as pool:
        try:
            while True:
                while len(pending) < workers:
                    case = next(cases, None)
                    if case is None:
                        break
                    pending[pool.submit(_run, case)] = case
                if not pending:
                    return completed
                done, _ = wait(pending, return_when=FIRST_COMPLETED)
                for task in done:
                    task.result()
                    del pending[task]
                    completed += 1
        except BaseException:
            for task in pending:
                task.cancel()
            # 同一批在途任务可能有多个异常，每条失败记录只由主进程写一次。
            wait_for = [task for task in pending if not task.cancelled()]
            for task in wait_for:
                error = task.exception()
                if error is not None:
                    failure(pending[task], type(error).__name__)
            raise
