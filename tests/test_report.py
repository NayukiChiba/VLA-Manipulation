"""评测表每个工况必须给出三个种子的独立原值。"""

import pytest

from src.vla_manipulation.domain.evaluation.controlled import CONDITIONS, GROUPS
from src.vla_manipulation.domain.reporting.report import evaluation


def test_raw_seeds():
    def table(n):
        return {
            "per_seed": {
                s: dict(
                    episodes=n,
                    successes=s - 42,
                    successful_steps=None if s == 42 else 12,
                    inference_median_ms=30,
                    inference_p95_ms=34,
                    effective_hz=10,
                )
                for s in (44, 42, 43)
            }
        }

    meta = {"commit": "a", "signature": "b"}
    b = {**meta, "metrics": {"all": table(400)}}
    c = {
        **meta,
        "metrics": {
            k: {"groups": {g: {"all": table(20)} for g in GROUPS}} for k in CONDITIONS
        },
    }
    cfg = {
        "model": {"repo": "test", "revision": "rev"},
        "act": {"run": "sample", "step": 1, "sha256": "abc"},
        "training": {"seed": 42},
    }
    result = evaluation(b, c, cfg)
    assert result.count("0/20 · 1/20 · 2/20") == 15
    assert result.count("— · 12.000 · 12.000") == 16
    b["metrics"]["all"] = table(399)
    with pytest.raises(ValueError, match="分母"):
        evaluation(b, c, cfg)


def test_no_partial_report(tmp_path):
    from src.vla_manipulation.api import figures

    with pytest.raises(ValueError):
        figures(tmp_path, "controlled_../../data")
    with pytest.raises(FileNotFoundError):
        figures(tmp_path, "controlled_missing")
