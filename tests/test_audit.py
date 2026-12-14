"""完整统计不接受部分清单和清单外包。"""

from hashlib import sha256

import pytest

from src.vla_manipulation.api import audit, study
from src.vla_manipulation.infrastructure.study_store import canonical


def test_missing_packages(tmp_path):
    plan = canonical(dict(study(plan=True), commit="sample"))
    root = tmp_path / ("benchmark_" + sha256(plan).hexdigest()[:16])
    root.mkdir()
    (root / "plan.json").write_bytes(plan)
    assert audit(root, progress=True)["verified"] == 0
    with pytest.raises(ValueError, match="0/1200"):
        audit(root)
    (root / "extra.zip").touch()
    with pytest.raises(ValueError, match="清单外"):
        audit(root, progress=True)
    (root / "plan.json").write_bytes(plan + b" ")
    with pytest.raises(ValueError, match="不一致"):
        audit(root, progress=True)
