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


@pytest.mark.parametrize("backend", ["autodl", "colab"])
def test_platform_launch_parameters(monkeypatch, backend):
    import os
    import sys

    from scripts.launch import launch

    monkeypatch.setattr(os, "environ", {})
    monkeypatch.setattr(sys, "argv", ["launcher", "baseline", "plan"])
    calls = []
    monkeypatch.setattr(os, "execv", lambda exe, args: calls.append(args))
    launch(backend)
    assert calls[0][1:] == ["main.py", "baseline", "plan"]
    assert os.environ["VLA_PLATFORM"] == backend
    assert os.environ["VLA_STORAGE_BACKEND"] == backend
    assert (os.environ.get("VLA_EXPERIMENT") == "preliminary") == (backend == "colab")


def test_default_archive_and_override(monkeypatch, tmp_path):
    from configs._loader import load_paths

    monkeypatch.delenv("VLA_ARCHIVE_DIR", raising=False)
    paths = load_paths()
    assert paths.archive_dir == paths.output_dir / "runs"
    assert paths.dataset_dir == paths.root / "data/libero"
    monkeypatch.setenv("VLA_ARCHIVE_DIR", str(tmp_path))
    assert load_paths().archive_dir == tmp_path.resolve()


@pytest.mark.parametrize("platform", ["local", "autodl", "colab"])
def test_main_platform_binding(tmp_path, monkeypatch, platform):
    import os

    from configs import paths
    from scripts import autodl, colab, launch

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
    monkeypatch.setattr(launch, "project_paths", lambda: settings)
    monkeypatch.setattr(colab, "project_paths", lambda: settings)
    monkeypatch.setattr(autodl, "_device_digest", lambda: b"fixture")
    monkeypatch.setattr(os.path, "ismount", lambda p: p == drive)
    monkeypatch.setattr(os, "environ", {})
    launch.configure_platform(initialize=True)
    launch.configure_platform()
    assert (remote / ".vla-device.sha256").exists() == (platform == "autodl")
    assert ("HF_HOME" in os.environ) == (platform == "autodl")
    assert ("MUJOCO_GL" in os.environ) == (platform != "local")
    assert "VLA_STORAGE_BACKEND" not in os.environ
    if platform != "local":
        settings = settings._replace(archive_dir=tmp_path / "unrelated")
        with pytest.raises(ValueError, match="归档"):
            launch.configure_platform()
