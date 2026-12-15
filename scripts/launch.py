"""两个平台共用的进程环境与根入口转发。"""

import os
import sys
from pathlib import Path

from src.vla_manipulation.launchers.bootstrap import project_paths


def launch(archive: Path, lock: Path, backend: str) -> None:
    """仅设置当前进程和子进程的环境，交由统一入口解析命令。"""
    paths = project_paths()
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
        __EGL_VENDOR_LIBRARY_FILENAMES=str(paths.egl_file),
        OMP_NUM_THREADS="1",
        OPENBLAS_NUM_THREADS="1",
    )
    os.chdir(paths.root)
    os.execv(
        sys.executable,
        [sys.executable, str(paths.entry_file.relative_to(paths.root)), *sys.argv[1:]],
    )
