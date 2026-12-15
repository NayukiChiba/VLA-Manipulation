"""从随代码提交的真实记录测试换机后的离线复核。"""

from hashlib import sha256
from pathlib import Path

import pytest

from src.vla_manipulation.api import audit
from src.vla_manipulation.infrastructure.storage.compare import compare

RUNS = Path(__file__).resolve().parents[1] / "outputs/runs"
REFERENCE = RUNS / "reference"


def test_reference_files():
    checks = (REFERENCE / "SHA256SUMS").read_text().splitlines()
    for line in checks:
        digest, name = line.split("  ", 1)
        path = (REFERENCE / name).resolve()
        assert path.is_relative_to(RUNS)
        assert sha256(path.read_bytes()).hexdigest() == digest, name
    assert len(checks) >= 12


def test_recorded_repeat():
    result = compare(
        RUNS / "smolvla_libero_spatial_s42_20261214T153544449552Z",
        RUNS / "smolvla_libero_spatial_s42_20261214T153657015265Z",
    )
    assert result["same_initial_state"] and result["same_initial_images"]
    assert result["same_video"] and result["first_different_step"] is None
    assert result["steps"] == [77, 77]
    assert result["reasons"] == ["success", "success"]


def test_audit_single_example():
    sample = REFERENCE / "benchmark_b6ca1929ef97b1f5"
    status = audit(sample, progress=True)
    assert (status["verified"], status["total"], status["errors"]) == (1, 1200, 0)
    with pytest.raises(ValueError, match="不能导出总体统计"):
        audit(sample)
