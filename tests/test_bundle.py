"""用小型文件检测权重和配置替换。"""

from hashlib import sha256

import pytest

from src.vla_manipulation.infrastructure.storage import bundle
from src.vla_manipulation.infrastructure.storage.study_store import canonical


def test_verify(tmp_path, monkeypatch):
    data = canonical(
        {
            "settings": dict(bundle.dataset_config),
            "stats": {},
            "lengths": {str(i): 3 for i in range(4)},
            "groups": {
                k: {"train": [i], "validation": [i + 1], "instruction": k}
                for i, k in [(0, "a"), (2, "b")]
            },
        }
    )
    (tmp_path / "manifest.json").write_bytes(data)
    settings = dict(bundle.training_config, dataset_sha256=sha256(data).hexdigest())
    monkeypatch.setattr(bundle, "training_config", settings)
    digest = sha256(b"sample").hexdigest()
    name = f"act_02000_{digest[:12]}.safetensors"
    ref = {"file": name, "sha256": digest, "step": 2000}
    info = {
        "training": settings,
        "act": ref,
        "stats": {},
        "language": dict(bundle.language_config),
        "schedule": dict(bundle.schedule_config),
    }
    file = tmp_path / "policy.json"
    file.write_bytes(canonical(info))
    (tmp_path / name).write_bytes(b"sample")
    assert bundle.verify_bundle(tmp_path) == info
    (tmp_path / name).write_bytes(b"bad")
    with pytest.raises(ValueError):
        bundle.verify_bundle(tmp_path)
    ref["file"] = "../foreign"
    file.write_bytes(canonical(info))
    with pytest.raises(ValueError):
        bundle.verify_bundle(tmp_path)
