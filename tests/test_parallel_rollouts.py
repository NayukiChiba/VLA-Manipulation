"""用随仓库分发的回合样本测试多进程入口，不在本机加载仿真或权重。"""

import json
from dataclasses import asdict, replace
from zipfile import ZipFile

import pytest

from configs import paths
from src.vla_manipulation.api import _wiring, ablate, audit, study
from src.vla_manipulation.infrastructure.storage import eval as eval_storage
from src.vla_manipulation.infrastructure.storage.study_store import FILES, canonical


def _configure(monkeypatch, workers=None):
    settings = replace(
        _wiring._settings,
        parallel={"enabled": workers is not None, "workers": workers or 2},
    )
    monkeypatch.setattr(_wiring, "_settings", settings)


def _sample_factory(protocol, archive, *_):
    # 在工作进程内建立闭包，借用已脱敏的媒体和步记录测试真实打包、校验和续跑。
    sample = next((paths.root / "outputs/runs/reference").glob("benchmark_*/*.zip"))

    def replay(case):
        folder = archive.local / "runs" / archive.session / case.key
        folder.mkdir(parents=True)
        with ZipFile(sample) as packet:
            for name in FILES:
                (folder / name).write_bytes(packet.read(name))
        row = json.loads((folder / "result.json").read_bytes())
        row.update(key=case.key, signature=archive.signature, session=archive.session)
        effective = dict(protocol["evaluation"])
        effective.update({k: v for k, v in asdict(case).items() if k in effective})
        row["config"].update(
            commit=protocol["commit"],
            case=asdict(case),
            evaluation=effective,
            parallel=protocol["parallel"],
        )
        (folder / "result.json").write_bytes(canonical(row))
        (folder / "config.json").write_bytes(canonical(row["config"]))
        archive.save(case, folder)

    return replay


def test_parallel_rollouts_resume_and_offline_review(monkeypatch, tmp_path):
    monkeypatch.setattr(_wiring, "clean_revision", lambda _: "f" * 40)
    monkeypatch.setattr(_wiring, "paths", paths._replace(runs_dir=tmp_path / "local"))
    monkeypatch.setattr(eval_storage, "archive_root", lambda: tmp_path / "archive")
    monkeypatch.setattr(_wiring, "create_rollout", _sample_factory)
    _configure(monkeypatch, 2)
    first = study(limit=2)
    assert first["completed"] == 2 and first["resumed"] == 0
    resumed = study(limit=1)
    assert resumed == {**first, "resumed": 2, "completed": 1}
    _configure(monkeypatch, 3)
    other = study(limit=1)
    assert other["study"] != first["study"] and other["resumed"] == 0
    _configure(monkeypatch)
    root = tmp_path / "archive/eval"
    status = audit(root / first["study"], progress=True)
    assert status["verified"] == 3 and status["errors"] == 0
    assert status["parallel"] == {"enabled": True, "workers": 2}
    assert audit(root / other["study"], progress=True)["verified"] == 1


@pytest.mark.parametrize(
    ("entry", "kwargs"),
    [
        (study, {}),
        (study, {"development": True}),
        (ablate, {}),
        (ablate, {"development": True}),
        (ablate, {"development": True, "curve": True}),
    ],
)
def test_only_execution_changes_in_parallel_plan(monkeypatch, entry, kwargs):
    _configure(monkeypatch)
    serial = entry(plan=True, **kwargs)
    assert "parallel" not in serial
    _configure(monkeypatch, 2)
    assert entry(plan=True, **kwargs) == {
        **serial,
        "parallel": {"enabled": True, "workers": 2},
    }


@pytest.mark.parametrize(
    "mode",
    [
        None,
        {"enabled": False, "workers": 2},
        {"enabled": True, "workers": 1},
        {"enabled": True, "workers": 2.5},
        {"enabled": True},
    ],
)
def test_audit_rejects_invalid_parallel_mode(tmp_path, mode):
    (tmp_path / "plan.json").write_bytes(canonical({"parallel": mode}))
    with pytest.raises(ValueError, match="并行设置"):
        audit(tmp_path, progress=True)


def test_audit_rejects_mixed_workers(tmp_path):
    from hashlib import sha256

    from src.vla_manipulation.infrastructure.storage.reader import DirectoryReader

    source = next((paths.root / "outputs/runs/reference").glob("benchmark_*"))
    serial = DirectoryReader(source)
    protocol = json.loads(serial.plan())
    protocol["parallel"] = {"enabled": True, "workers": 2}
    data = canonical(protocol)
    folder = tmp_path / ("benchmark_" + sha256(data).hexdigest()[:16])
    folder.mkdir()
    (folder / "plan.json").write_bytes(data)

    class MixedReader(DirectoryReader):
        def keys(self):
            return serial.keys()

        def episode(self, key, digest):
            return serial.episode(key, sha256(serial.plan()).hexdigest())

    with pytest.raises(ValueError, match="归档条件不符"):
        _wiring.inspect_study(_wiring._settings, MixedReader(folder), progress=True)
