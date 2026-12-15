"""单卡实例的设备绑定和持久化目录检查。"""

import subprocess
from hashlib import sha256
from pathlib import Path


def _device_digest() -> bytes:
    result = subprocess.run(
        ["nvidia-smi", "--query-gpu=uuid", "--format=csv,noheader"],
        capture_output=True,
        text=True,
        timeout=10,
    )
    ids = result.stdout.strip().splitlines()
    if result.returncode or len(ids) != 1 or not ids[0].startswith("GPU-"):
        raise RuntimeError("AutoDL 实验要求只分配一张可识别的 NVIDIA GPU")
    return sha256(ids[0].encode()).hexdigest().encode()


def autodl_root(disk: Path, *, initialize: bool = False) -> Path:
    """在独立数据盘中绑定本次实验的唯一设备。

    Args:
        disk: 已解析的 AutoDL 数据盘挂载路径。
        initialize: 只允许在空的专用目录首次写入设备标记。

    Raises:
        RuntimeError: 数据盘或标志不符，存在跨设备恢复风险。
    """
    from configs import paths

    root = disk / paths.autodl_archive.relative_to(paths.autodl_disk)
    marker = root / ".vla-device.sha256"
    if (
        root == disk
        or not disk.is_dir()
        or root.resolve() != root
        or marker.is_symlink()
        or (root / "outputs").is_symlink()
    ):
        raise RuntimeError("请检查 AutoDL 数据盘和独立归档目录")
    device = _device_digest()
    if initialize and not marker.exists():
        root.mkdir(exist_ok=True)
        if any(root.iterdir()):
            raise RuntimeError("已有内容的目录不能初始化为实验归档")
        with marker.open("xb") as stream:
            stream.write(device)
    if not marker.is_file() or marker.read_bytes() != device:
        raise RuntimeError("归档未初始化或 GPU 已变化，拒绝混合设备记录")
    return root


def configure(paths, *, initialize: bool) -> None:
    """在独立的数据盘上准备归档，绑定设备和模型位置。"""
    import os

    disk, root = paths.autodl_disk, paths.autodl_archive
    if (
        not paths.root.is_relative_to(disk)
        or paths.root.is_relative_to(root)
        or root.is_relative_to(paths.root)
        or not paths.archive_dir.is_relative_to(root)
        or paths.archive_dir == root
        or paths.archive_dir.resolve() != paths.archive_dir
    ):
        raise ValueError("请在数据盘上分开存放仓库与实验归档")
    autodl_root(disk, initialize=initialize)
    os.environ.setdefault("HF_HOME", str(paths.autodl_hf))
    os.environ.setdefault("TORCH_HOME", str(paths.autodl_torch))
