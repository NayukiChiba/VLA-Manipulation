"""在数据盘定位模型并绑定唯一显卡，然后转发项目命令。"""

import os
import sys

from scripts.autodl import autodl_root
from scripts.launch import launch, project_paths


def main() -> None:
    """只在首次 download 时初始化空的实验归档。"""
    paths = project_paths()
    disk, root = paths.autodl_disk, paths.autodl_archive
    if (
        not paths.root.is_relative_to(disk)
        or paths.root.is_relative_to(root)
        or root.is_relative_to(paths.root)
    ):
        raise ValueError("请在数据盘上分开存放仓库与实验归档")
    archive = autodl_root(
        disk,
        initialize=sys.argv[1:2] == ["download"]
        and not set(sys.argv[2:]) - {"--training", "--deps-only"},
    )
    os.environ.setdefault("HF_HOME", str(paths.autodl_hf))
    os.environ.setdefault("TORCH_HOME", str(paths.autodl_torch))
    os.environ.pop("VLA_EXPERIMENT", None)
    launch(archive, paths.autodl_lock, "autodl")


if __name__ == "__main__":
    main()
