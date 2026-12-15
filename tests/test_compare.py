"""用合成记录检查复跑校验，测试无需模型或渲染器。"""

import json
from hashlib import sha256

import pytest

from src.vla_manipulation.infrastructure.storage.compare import compare


def _sample(directory, value=1, seed=42):
    directory.mkdir()
    video = b"test fixture"
    (directory / "episode.mp4").write_bytes(video)
    row = {"step": 1, "action": [value] * 7, "success": False, "reason": "timeout"}
    (directory / "steps.jsonl").write_text(json.dumps(row) + "\n")
    result = {
        "command": "eval",
        "run_id": directory.name,
        "commit": "abc",
        "model": {},
        "runtime": {},
        "evaluation": {"seed": seed},
        "task": "test",
        "state": [0] * 8,
        "initial_sha256": "sample",
        "steps": 1,
        "reason": "timeout",
        "success": False,
        "frames": 2,
        "video_sha256": sha256(video).hexdigest(),
    }
    (directory / "result.json").write_text(json.dumps(result))
    return directory


@pytest.mark.parametrize(("value", "difference"), [(1, None), (0, 1)])
def test_compare(tmp_path, value, difference):
    a = _sample(tmp_path / "first")
    b = _sample(tmp_path / "second", value)
    assert compare(a, b)["first_different_step"] == difference
    with pytest.raises(ValueError, match="同一回合"):
        compare(a, a)


def test_reject_incompatible_conditions(tmp_path):
    with pytest.raises(ValueError, match="evaluation"):
        compare(_sample(tmp_path / "a"), _sample(tmp_path / "b", seed=43))


@pytest.mark.parametrize("file", ["episode.mp4", "steps.jsonl"])
def test_reject_truncated_record(tmp_path, file):
    a, b = _sample(tmp_path / "a"), _sample(tmp_path / "b")
    (b / file).write_bytes(b"")
    with pytest.raises(ValueError):
        compare(a, b)


def test_mirror_isolated_and_idempotent(tmp_path):
    from scripts.colab.archive import mirror

    local = tmp_path / "a"
    dest = tmp_path / "b"
    names = ("smolvla_first", "smolvla_second")
    (local / "outputs/runs/episodes").mkdir(parents=True)
    for name in names:
        folder = _sample(local / "outputs/runs/episodes" / name)
        for f in ("initial.json", "initial.png", "terminal.png", ".env"):
            (folder / f).write_bytes(b"fixture")
        snapshot = local / "configs/snapshots" / name
        snapshot.mkdir(parents=True)
        (snapshot / "config.json").write_bytes((folder / "result.json").read_bytes())
    with pytest.raises(ValueError, match="编号"):
        mirror("../a", names[1], local, dest)
    assert mirror(*names, local, dest)["verified_files"] == 14
    assert not list(dest.rglob(".env"))
    assert mirror(*names, dest, local)["same_video"]
    terminal = dest / "outputs/runs/episodes" / names[0] / "terminal.png"
    terminal.write_bytes(b"conflict")
    with pytest.raises(ValueError, match="冲突"):
        mirror(*names, local, dest)
    terminal.unlink()
    terminal.symlink_to(tmp_path / "outside")
    with pytest.raises(ValueError, match="链接"):
        mirror(*names, local, dest)


def test_setup_failure_records_only_in_episodes(tmp_path, monkeypatch):
    """在依赖加载阶段中止，验证真实的建目录与异常记录路径。"""
    import sys

    from configs import paths
    from src.vla_manipulation.infrastructure.simulation import baseline

    runs = tmp_path / "runs"
    locations = paths._replace(
        runs_dir=runs,
        episodes_dir=runs / "episodes",
        snapshots_dir=tmp_path / "snapshots",
    )
    monkeypatch.setattr(baseline, "paths", locations)
    monkeypatch.setitem(sys.modules, "torch", None)
    with pytest.raises(RuntimeError, match="dependencies") as error:
        baseline.run("setup")
    assert set(runs.iterdir()) == {locations.episodes_dir}
    (record,) = locations.episodes_dir.glob("smolvla_*/error.json")
    assert str(record) in str(error.value)
    assert json.loads(record.read_bytes())["run_id"] == record.parent.name
    assert (locations.snapshots_dir / record.parent.name).is_dir()
