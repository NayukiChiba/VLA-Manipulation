"""两种平台的目录边界。"""

import pytest

from configs import paths
from scripts.colab import drive_root


def test_drive_unmounted(monkeypatch):
    monkeypatch.setattr("os.path.ismount", lambda _: False)
    with pytest.raises(RuntimeError, match="Drive"):
        drive_root(paths)


def test_autodl_bind_and_reject_change(tmp_path, monkeypatch):
    from scripts import autodl as store

    settings = paths._replace(
        autodl_disk=tmp_path, autodl_archive=tmp_path / "VLA-Manipulation-archive"
    )
    monkeypatch.setattr(store, "_device_digest", lambda: b"first")
    with pytest.raises(RuntimeError, match="初始化"):
        store.autodl_root(settings)
    root = store.autodl_root(settings, initialize=True)
    assert store.autodl_root(settings) == root
    settings = paths._replace(
        autodl_disk=tmp_path, autodl_archive=tmp_path / "VLA-Manipulation-archive"
    )
    monkeypatch.setattr(store, "_device_digest", lambda: b"second")
    with pytest.raises(RuntimeError, match="GPU"):
        store.autodl_root(settings, initialize=True)
    assert (root / ".vla-device.sha256").read_bytes() == b"first"


def test_autodl_preserves_unmarked_directory(tmp_path, monkeypatch):
    from scripts import autodl as store

    settings = paths._replace(
        autodl_disk=tmp_path, autodl_archive=tmp_path / "VLA-Manipulation-archive"
    )
    monkeypatch.setattr(store, "_device_digest", lambda: b"gpu")
    root = tmp_path / "VLA-Manipulation-archive"
    root.mkdir()
    (root / "unrelated").touch()
    with pytest.raises(RuntimeError, match="已有内容"):
        store.autodl_root(settings, initialize=True)
    assert list(root.iterdir()) == [root / "unrelated"]
    (root / "outputs").symlink_to(tmp_path, target_is_directory=True)
    with pytest.raises(RuntimeError, match="数据盘"):
        store.autodl_root(settings, initialize=True)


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


def test_default_archive_and_override(monkeypatch, tmp_path):
    from configs._loader import load_paths

    monkeypatch.setenv("VLA_PLATFORM", "local")
    monkeypatch.delenv("VLA_ARCHIVE_DIR", raising=False)
    paths = load_paths()
    assert paths.archive_dir == paths.output_dir / "runs"
    assert paths.dataset_dir == paths.root / "data/libero"
    monkeypatch.setenv("VLA_ARCHIVE_DIR", str(tmp_path))
    assert load_paths().archive_dir == tmp_path.resolve()


@pytest.mark.parametrize("platform", ["local", "autodl", "colab"])
def test_main_platform_binding(tmp_path, monkeypatch, platform):
    import os

    from scripts import autodl
    from src.vla_manipulation.launchers import download

    disk = tmp_path / "disk"
    repo = disk / "checkout"
    repo.mkdir(parents=True)
    drive = disk / "drive"
    project = drive / "MyDrive/VLA-Manipulation"
    project.mkdir(parents=True)
    (project / "README.txt").touch()
    remote = disk / paths.autodl_archive.relative_to(paths.autodl_disk)
    archive = remote if platform == "autodl" else project
    settings = paths._replace(
        root=repo,
        platform=platform,
        autodl_disk=disk,
        autodl_archive=remote,
        colab_disk=disk,
        colab_mount=drive,
        colab_archive=project,
        archive_dir=archive / "outputs",
    )
    monkeypatch.setattr(download, "project_paths", lambda: settings)
    monkeypatch.setattr(autodl, "_device_digest", lambda: b"fixture")
    monkeypatch.setattr(os.path, "ismount", lambda p: p == drive)
    monkeypatch.setattr(os, "environ", {})
    download.configure_platform(settings, initialize=True)
    download.configure_runtime()
    assert (remote / ".vla-device.sha256").exists() == (platform == "autodl")
    assert ("HF_HOME" in os.environ) == (platform == "autodl")
    assert ("MUJOCO_GL" in os.environ) == (platform != "local")
    assert "VLA_STORAGE_BACKEND" not in os.environ
    if platform != "local":
        settings = settings._replace(archive_dir=tmp_path / "unrelated")
        with pytest.raises(ValueError, match="归档"):
            download.configure_runtime()


def test_reject_mismatched_archive(monkeypatch):
    from scripts import configure_platform

    monkeypatch.setenv("VLA_STORAGE_BACKEND", "autodl")
    with pytest.raises(ValueError, match="存储平台"):
        configure_platform(paths._replace(platform="colab"), initialize=True)
