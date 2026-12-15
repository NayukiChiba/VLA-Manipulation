"""从随代码提交的真实记录测试换机后的离线复核。"""

import json
from hashlib import sha256
from zipfile import ZipFile

import pytest

from configs import paths
from src.vla_manipulation.api import audit
from src.vla_manipulation.domain.evaluation.metrics import seed_metrics
from src.vla_manipulation.infrastructure.storage.compare import compare

FIXTURES = paths.root / "tests/fixtures"
REFERENCE = FIXTURES / "reference"


def test_reference_files():
    checks = (REFERENCE / "SHA256SUMS").read_text().splitlines()
    for line in checks:
        digest, name = line.split("  ", 1)
        path = (REFERENCE / name).resolve()
        assert path.is_relative_to(FIXTURES)
        assert sha256(path.read_bytes()).hexdigest() == digest, name
    assert len(checks) >= 12


def test_recorded_repeat():
    result = compare(
        FIXTURES / "episodes/smolvla_libero_spatial_s42_20261214T153544449552Z",
        FIXTURES / "episodes/smolvla_libero_spatial_s42_20261214T153657015265Z",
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


def test_documented_spatial_task():
    figures = paths.root / "docs/project/figures"
    sample = json.loads((figures / "spatial-task0.json").read_bytes())
    source = REFERENCE / sample["study"]
    raw = (source / "plan.json").read_bytes()
    plan = json.loads(raw)
    assert sha256(raw).hexdigest() == sample["signature"]
    assert plan["commit"] == sample["commit"]
    cases = [
        c for c in plan["cases"] if c["suite"] == "libero_spatial" and c["task_id"] == 0
    ]
    rows = sample["rows"]
    assert len(rows) == len(cases) == 30
    for row, case in zip(rows, cases, strict=True):
        seed, state = case["seed"], case["initial_state"]
        assert (row["seed"], row["initial_state"]) == (seed, state)
        assert row["key"] == f"smolvla_standard_libero_spatial_t0_s{seed}_i{state}"
        assert row["success"] == (row["reason"] == "success")
        if state in (1, 2):
            movie = figures / f"spatial-i{state}.mp4"
            assert sha256(movie.read_bytes()).hexdigest() == row["video_sha256"]
    assert [r["initial_state"] for r in rows if r["reason"] == "timeout"] == [2, 11]
    for seed, count in ((42, 9), (43, 9), (44, 10)):
        metrics = seed_metrics([row for row in rows if row["seed"] == seed])
        assert (metrics["episodes"], metrics["successes"]) == (10, count)

    # 仓库只附首个完整回合，文档中的两张原始截图应与其逐字节一致。
    packet = source / (rows[0]["key"] + ".zip")
    assert sha256(packet.read_bytes()).hexdigest() == rows[0]["archive_sha256"]
    with ZipFile(packet) as archive:
        for name in ("initial.png", "terminal.png"):
            assert (figures / name).read_bytes() == archive.read(name)
