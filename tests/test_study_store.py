"""不依赖 Colab 或模型的归档完整性测试。"""

from hashlib import sha256
from pathlib import Path

import pytest

from src.vla_manipulation.infrastructure.study_store import (
    FILES,
    canonical,
    drive_root,
    pack,
    publish,
    unpack,
)


def test_drive_unmounted(monkeypatch):
    monkeypatch.setattr("os.path.ismount", lambda _: False)
    with pytest.raises(RuntimeError, match="Drive"):
        drive_root()


def test_publish_conflict(tmp_path: Path):
    path = tmp_path / "archive" / "f"
    publish(path, b"1")
    publish(path, b"1")
    with pytest.raises(ValueError, match="冲突"):
        publish(path, b"2")
    assert path.read_bytes() == b"1"


def test_roundtrip_and_damage(tmp_path):
    for f in FILES:
        (tmp_path / f).write_bytes(b"test")
    end = dict(reason="timeout", success=False)
    result = dict(
        key="k",
        signature="v",
        config={},
        steps=1,
        frames=2,
        **end,
        video_sha256=sha256(b"test").hexdigest(),
    )
    (tmp_path / "result.json").write_bytes(canonical(result))
    (tmp_path / "config.json").write_bytes(canonical({}))
    (tmp_path / "steps.jsonl").write_bytes(canonical(dict(step=1, **end)))
    data = pack(tmp_path)
    assert unpack(data, "k", "v") == result
    for bad, key, sig in [
        (data[:-40], "k", "v"),
        (data, "k", "other"),
        (data, "wrong", "v"),
    ]:
        with pytest.raises(ValueError):
            unpack(bad, key, sig)
    (tmp_path / "episode.mp4").write_bytes(b"corrupt")
    with pytest.raises(ValueError):
        unpack(pack(tmp_path), "k", "v")
