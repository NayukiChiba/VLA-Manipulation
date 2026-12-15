"""两个平台共用的进程环境与根入口转发。"""

import os
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]


def launch(archive: Path, lock: Path, backend: str) -> None:
    """仅设置当前进程和子进程的环境，交由统一入口解析命令。"""
    os.environ.update(
        VLA_ARCHIVE_DIR=str(archive / "outputs"),
        VLA_RUN_LOCK=str(lock),
        VLA_STORAGE_BACKEND=backend,
        VLA_SWANLAB_PLATFORM={"autodl": "AutoDL", "colab": "Colab"}.get(
            backend, backend
        ),
        MUJOCO_GL="egl",
        MPLBACKEND="Agg",
        TOKENIZERS_PARALLELISM="false",
        __EGL_VENDOR_LIBRARY_FILENAMES=str(REPO / "scripts/nvidia-egl.json"),
        OMP_NUM_THREADS="1",
        OPENBLAS_NUM_THREADS="1",
    )
    os.chdir(REPO)
    os.execv(sys.executable, [sys.executable, "main.py", *sys.argv[1:]])
