"""隔离临时检出和云盘，使用预实验版本。"""

import os
from pathlib import Path

from scripts.colab import drive_root
from scripts.launch import REPO, launch


def main() -> None:
    """挂载完成后，使用独立解释器和本机会话锁。"""
    if not REPO.is_relative_to(Path("/content")) or REPO.is_relative_to(
        Path("/content/drive")
    ):
        raise ValueError("请从 Colab 临时磁盘上的仓库运行")
    os.environ["VLA_EXPERIMENT"] = "preliminary"
    os.environ.setdefault("UV_PROJECT_ENVIRONMENT", "/content/py-env/VLA-Manipulation")
    launch(drive_root(), Path("/content/vla-manipulation.lock"), "colab")


if __name__ == "__main__":
    main()
