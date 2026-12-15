"""用真实的 spawn 进程和临时回合文件验证调度，不加载模型或仿真器。"""

import multiprocessing as mp
import os
from collections import defaultdict
from dataclasses import dataclass
from functools import partial
from pathlib import Path
from threading import Barrier

import pytest

from src.vla_manipulation.application.use_cases.evaluation.study import execute
from src.vla_manipulation.domain.evaluation.study import Case
from src.vla_manipulation.infrastructure.runtime.parallel import parallel

CASES = [Case("libero_spatial", 0, 42, i, 280) for i in range(1, 8)]
DISPATCH = partial(parallel, workers=2)


@dataclass
class _Recorder:
    """每个进程独立计数，首次调用时等待另一个进程，避免以耗时推断并发。"""

    folder: Path
    barrier: Barrier
    calls: int = 0

    def __call__(self, case: Case) -> None:
        assert mp.get_start_method() == "spawn"
        self.calls += 1
        if self.calls == 1:
            self.barrier.wait()
        with (self.folder / case.key).open("x") as stream:
            stream.write(f"{os.getpid()} {self.calls}")


def test_process_isolation_limit_and_resume(tmp_path):
    recorder = _Recorder(tmp_path, mp.get_context("spawn").Barrier(2, timeout=20))
    (tmp_path / CASES[0].key).write_text("previous")

    def run(limit=None):
        return execute(
            CASES,
            lambda case: (tmp_path / case.key).exists(),
            recorder,
            lambda case, error: pytest.fail(f"{case.key} {error}"),
            limit,
            dispatch=DISPATCH,
        )

    assert run(4) == {"completed": 4, "resumed": 1, "total": 7}
    assert (tmp_path / CASES[0].key).read_text() == "previous"
    assert {p.name for p in tmp_path.iterdir()} == {c.key for c in CASES[:5]}
    visits = defaultdict(list)
    for case in CASES[1:5]:
        pid, call = map(int, (tmp_path / case.key).read_text().split())
        visits[pid].append(call)
    assert len(visits) == 2 and os.getpid() not in visits
    for calls in visits.values():
        assert sorted(calls) == list(range(1, len(calls) + 1))
    assert recorder.calls == 0
    assert run() == {"completed": 2, "resumed": 5, "total": 7}


def test_fully_resumed_does_not_start_workers():
    # 闭包不能通过 spawn 序列化。已全部归档时连初始化参数都不应发送。
    def unexpected(*args):
        pytest.fail("不应初始化或运行策略")

    result = execute(
        CASES, lambda case: True, unexpected, unexpected, dispatch=DISPATCH
    )
    assert result == {"completed": 0, "resumed": 7, "total": 7}


def _fail_together(barrier, case):
    barrier.wait()
    raise RuntimeError(case.key)


def test_worker_failures_are_recorded_before_reraising():
    barrier = mp.get_context("spawn").Barrier(2, timeout=20)
    issued = []
    failures = []

    def pending():
        for case in CASES:
            issued.append(case)
            yield case

    with pytest.raises(RuntimeError, match="smolvla_standard"):
        DISPATCH(
            pending(),
            partial(_fail_together, barrier),
            lambda case, error: failures.append((case, error)),
        )
    assert issued == CASES[:2]
    assert len(failures) == 2
    assert set(failures) == {(case, "RuntimeError") for case in CASES[:2]}
