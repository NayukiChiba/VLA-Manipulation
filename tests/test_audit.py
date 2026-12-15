"""完整统计不接受部分清单和清单外包。"""

from hashlib import sha256

import pytest

from src.vla_manipulation.api import audit, study
from src.vla_manipulation.infrastructure.storage.study_store import canonical


def test_missing_packages(tmp_path):
    plan = canonical(dict(study(plan=True), commit="sample"))
    root = tmp_path / ("benchmark_" + sha256(plan).hexdigest()[:16])
    root.mkdir()
    (root / "plan.json").write_bytes(plan)
    from src.vla_manipulation.api.evaluation.audit import read_study

    status, rows = read_study(root, True)
    assert rows == [] and status == audit(root, progress=True)
    assert status["verified"] == 0
    with pytest.raises(ValueError, match="0/1200"):
        audit(root)
    (root / "extra.zip").touch()
    with pytest.raises(ValueError, match="清单外"):
        audit(root, progress=True)
    (root / "plan.json").write_bytes(plan + b" ")
    with pytest.raises(ValueError, match="不一致"):
        audit(root, progress=True)


@pytest.mark.parametrize(
    "kind,n", [("pilot", 60), ("curve_2000", 4), ("controlled", 900)]
)
def test_matrix_progress(tmp_path, kind, n):
    from src.vla_manipulation.api import ablate

    config = ablate(
        plan=True, development=kind != "controlled", curve=kind.startswith("curve")
    )
    config.update(
        commit="test",
        act={
            "run": "act_" + "a" * 16,
            "signature": "a" * 64,
            "step": 2000,
            "sha256": "b" * 64,
            "file": "act_02000_bbbbbbbbbbbb.safetensors",
        },
    )
    plan = canonical(config)
    root = tmp_path / (kind + "_" + sha256(plan).hexdigest()[:16])
    root.mkdir()
    (root / "plan.json").write_bytes(plan)
    assert audit(root, True)["total"] == n
    with pytest.raises(ValueError, match=f"0/{n}"):
        audit(root)
