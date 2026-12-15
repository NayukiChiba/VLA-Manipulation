"""从手工可算样本检查成功条件、分母与样本方差。"""

import pytest

from src.vla_manipulation.domain.evaluation.metrics import seed_metrics, summarize


def _row(seed, ok):
    return {
        "config": {"case": {"seed": seed, "suite": "a", "task_id": 0}},
        "steps": 4 if ok else 8,
        "loop_seconds": 2,
        "success": ok,
        "inference_ms": [2, 4],
        "chunks": 2,
    }


def test_only_successes_contribute_steps():
    m = seed_metrics([_row(42, True), _row(42, False)])
    assert (m["success_rate"], m["successful_steps"], m["effective_hz"]) == (0.5, 4, 3)
    assert (m["inference_median_ms"], m["inference_p95_ms"]) == (3, 4)


def test_variance_and_missing_success():
    data = [_row(s, s == 42) for s in (42, 43, 44)]
    out = summarize(data, [42, 43, 44])
    assert out["a"] == out["a/task_0"] == out["all"]
    agg = out["all"]["aggregate"]
    assert agg["successful_steps"] is None
    assert agg["success_rate"] == {"mean": 1 / 3, "sample_variance": 1 / 3}
    with pytest.raises(ValueError):
        summarize(data[:-1], [42, 43, 44])


def test_corrupt_latency():
    with pytest.raises(ValueError):
        seed_metrics([dict(_row(42, False), loop_seconds=float("nan"))])
