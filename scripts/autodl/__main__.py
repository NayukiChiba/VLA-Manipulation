"""在数据盘设置缓存并绑定唯一显卡，然后转发项目命令。"""

import os
import sys
from pathlib import Path

from scripts.autodl import autodl_root
from scripts.launch import REPO, launch


def main() -> None:
    """只在首次 download 时初始化空的实验归档。"""
    disk = Path("/root/autodl-tmp")
    root = disk / "VLA-Manipulation-archive"
    if (
        not REPO.is_relative_to(disk)
        or REPO.is_relative_to(root)
        or root.is_relative_to(REPO)
    ):
        raise ValueError("请在数据盘上分开存放仓库与实验归档")
    archive = autodl_root(
        disk,
        initialize=sys.argv[1:2] == ["download"]
        and not set(sys.argv[2:]) - {"--training", "--deps-only"},
    )
    os.environ.setdefault("HF_HOME", str(disk / ".cache/vla/huggingface"))
    os.environ.setdefault("TORCH_HOME", str(disk / ".cache/vla/torch"))
    os.environ.pop("VLA_EXPERIMENT", None)
    launch(archive, archive / ".reproduce.lock", "autodl")


if __name__ == "__main__":
    main()
