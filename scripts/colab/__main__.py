"""隔离临时检出和云盘，使用预实验版本。"""

import os

from scripts.colab import drive_root
from scripts.launch import launch, project_paths


def main() -> None:
    """挂载完成后，使用独立解释器和本机会话锁。"""
    paths = project_paths()
    if not paths.root.is_relative_to(paths.colab_disk) or paths.root.is_relative_to(
        paths.colab_mount
    ):
        raise ValueError("请从 Colab 临时磁盘上的仓库运行")
    os.environ["VLA_EXPERIMENT"] = "preliminary"
    os.environ.setdefault("UV_PROJECT_ENVIRONMENT", str(paths.colab_venv))
    launch(drive_root(), paths.colab_lock, "colab")


if __name__ == "__main__":
    main()
