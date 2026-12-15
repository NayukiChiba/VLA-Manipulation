"""不依赖 Colab 或模型的归档完整性测试。"""

from hashlib import sha256
from pathlib import Path

import pytest

from src.vla_manipulation.infrastructure.storage.study_store import (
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


def test_autodl_bind_and_reject_change(tmp_path, monkeypatch):
    from src.vla_manipulation.infrastructure.storage import study_store as store

    monkeypatch.setattr(store, "_device_digest", lambda: b"first")
    with pytest.raises(RuntimeError, match="初始化"):
        store.autodl_root(tmp_path)
    root = store.autodl_root(tmp_path, initialize=True)
    assert store.autodl_root(tmp_path) == root
    monkeypatch.setattr(store, "_device_digest", lambda: b"second")
    with pytest.raises(RuntimeError, match="GPU"):
        store.autodl_root(tmp_path, initialize=True)
    assert (root / ".vla-device.sha256").read_bytes() == b"first"


def test_autodl_preserves_unmarked_directory(tmp_path, monkeypatch):
    from src.vla_manipulation.infrastructure.storage import study_store as store

    monkeypatch.setattr(store, "_device_digest", lambda: b"gpu")
    root = tmp_path / "VLA-Manipulation-archive"
    root.mkdir()
    (root / "unrelated").touch()
    with pytest.raises(RuntimeError, match="已有内容"):
        store.autodl_root(tmp_path, initialize=True)
    assert list(root.iterdir()) == [root / "unrelated"]
    (root / "outputs").symlink_to(tmp_path, target_is_directory=True)
    with pytest.raises(RuntimeError, match="数据盘"):
        store.autodl_root(tmp_path, initialize=True)


def test_autodl_rejects_multiple_devices(monkeypatch):
    from types import SimpleNamespace

    from src.vla_manipulation.infrastructure.storage import study_store as store

    monkeypatch.setattr(
        store.subprocess,
        "run",
        lambda *a, **k: SimpleNamespace(returncode=0, stdout="GPU-a\nGPU-b\n"),
    )
    with pytest.raises(RuntimeError, match="一张"):
        store._device_digest()
