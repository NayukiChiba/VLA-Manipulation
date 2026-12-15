"""临时运行时的项目盘检查。"""

import os
from pathlib import Path

from scripts.launch import project_paths


def drive_root() -> Path:
    """仅允许已挂载、有项目标志的独立目录。"""
    paths = project_paths()
    mount, root = paths.colab_mount, paths.colab_archive
    if (
        not os.path.ismount(mount)
        or root == mount
        or not root.is_relative_to(mount)
        or root.resolve() != root
        or (root / "outputs").is_symlink()
        or (root / "README.txt").is_symlink()
        or not (root / "README.txt").is_file()
    ):
        raise RuntimeError("请先挂载 Drive 并核对 VLA-Manipulation 目录")
    return root
