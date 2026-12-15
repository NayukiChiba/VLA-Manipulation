"""两种平台的目录边界。"""

import pytest

from scripts.colab import drive_root


def test_drive_unmounted(monkeypatch):
    monkeypatch.setattr("os.path.ismount", lambda _: False)
    with pytest.raises(RuntimeError, match="Drive"):
        drive_root()


def test_autodl_bind_and_reject_change(tmp_path, monkeypatch):
    from scripts import autodl as store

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
    from scripts import autodl as store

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

    from scripts import autodl as store

    monkeypatch.setattr(
        store.subprocess,
        "run",
        lambda *a, **k: SimpleNamespace(returncode=0, stdout="GPU-a\nGPU-b\n"),
    )
    with pytest.raises(RuntimeError, match="一张"):
        store._device_digest()


@pytest.mark.parametrize(
    ("backend", "label"), [("autodl", "AutoDL"), ("colab", "Colab")]
)
def test_platform_launch_parameters(monkeypatch, tmp_path, backend, label):
    import os
    import sys

    from scripts.launch import launch

    monkeypatch.setattr(os, "environ", {})
    monkeypatch.setattr(sys, "argv", ["launcher", "baseline", "plan"])
    calls = []
    monkeypatch.setattr(os, "execv", lambda exe, args: calls.append(args))
    launch(tmp_path, tmp_path / ".lock", backend)
    assert calls[0][1:] == ["main.py", "baseline", "plan"]
    assert os.environ["VLA_ARCHIVE_DIR"] == str(tmp_path / "outputs")
    assert os.environ["VLA_STORAGE_BACKEND"] == backend
    assert os.environ["VLA_SWANLAB_PLATFORM"] == label


def test_default_archive_and_override(monkeypatch, tmp_path):
    from configs._loader import load_paths

    monkeypatch.delenv("VLA_ARCHIVE_DIR", raising=False)
    paths = load_paths()
    assert paths.archive_dir == paths.output_dir / "runs"
    assert paths.cache_dir.parent == paths.output_dir.parent
    monkeypatch.setenv("VLA_ARCHIVE_DIR", str(tmp_path))
    assert load_paths().archive_dir == tmp_path.resolve()
