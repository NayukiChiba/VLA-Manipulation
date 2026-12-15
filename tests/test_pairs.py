"""确保五组初态相同，反向退步也记入差值。"""

from dataclasses import asdict

import pytest

from src.vla_manipulation.api.evaluation.controlled import design
from src.vla_manipulation.domain.evaluation.pairs import compare, pair_rows


def sample():
    for c in design()[0]:
        lit = c.condition == "lighting"
        yield {
            "config": {"case": asdict(c)},
            "task": c.suite,
            "state": [0] * 8,
            "language": {"input": c.condition},
            "standard_rgb_sha256": {"a": "1", "b": "2"},
            "rgb_sha256": {"a": "3", "b": "4"} if lit else {"a": "1", "b": "2"},
            "initial_sha256": "dim" if lit else "normal",
            "physics_sha256": "one",
            "success": (c.group == "combined" and c.suite != "libero_10")
            or (c.group == "smolvla" and c.suite == "libero_10"),
            "chunks": 1,
            "inference_ms": [10],
            "loop_seconds": 1,
            "steps": 10,
        }


def test_differences():
    pairs = pair_rows(list(sample())[::-1])
    assert len(pairs) == 60
    metrics = compare(pairs, [42, 43, 44])
    contrast = metrics["lighting"]["contrasts"]
    result = contrast["combined_minus_smolvla"]
    assert result["mean"] == 0.5 and result["sample_variance"] == 0
    assert result["per_seed"][42] == dict(delta=0.5, n=20, gained=15, lost=5)
    assert contrast["interaction"]["mean"] == 1
    assert (
        metrics["standard"]["groups"]["act"]["all"]["aggregate"]["successful_steps"]
        is None
    )


@pytest.mark.parametrize("key", ["state", "physics_sha256", "initial_sha256", "task"])
def test_mismatch(key):
    rows = list(sample())[:15]
    rows[1][key] = "wrong"
    with pytest.raises(ValueError, match="配对"):
        pair_rows(rows)


def test_change_and_completeness():
    rows = list(sample())[:15]
    with pytest.raises(ValueError, match="重复"):
        pair_rows(rows + rows)
    with pytest.raises(ValueError, match="不完整"):
        compare(pair_rows(rows[:-1]), [42, 43, 44])
    rows[-1]["rgb_sha256"]["b"] = "2"
    with pytest.raises(ValueError, match="光照"):
        pair_rows(rows)
