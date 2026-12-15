"""按平台配置绑定运行环境，保留旧实验的冻结版本入口。"""

import os
import sys

from src.vla_manipulation.launchers.bootstrap import project_paths


def configure_platform(*, initialize: bool = False) -> None:
    """只在准备训练资源或运行实验前校验设备与归档，计划和帮助无需设备。"""
    paths = project_paths()
    if paths.platform == "local":
        return
    if paths.platform == "autodl":
        from scripts.autodl import configure

        configure(paths, initialize=initialize)
    elif paths.platform == "colab":
        from scripts.colab import configure

        configure(paths)
    os.environ.update(
        MUJOCO_GL="egl",
        MPLBACKEND="Agg",
        TOKENIZERS_PARALLELISM="false",
        __EGL_VENDOR_LIBRARY_FILENAMES=str(paths.egl_file),
        OMP_NUM_THREADS="1",
        OPENBLAS_NUM_THREADS="1",
    )


def launch(backend: str) -> None:
    """仅旧版复跑显式绑定历史提交，正常启动沿用当前检出。"""
    os.environ["VLA_PLATFORM"] = backend
    os.environ["VLA_STORAGE_BACKEND"] = backend
    if backend == "colab":
        os.environ["VLA_EXPERIMENT"] = "preliminary"
    else:
        os.environ.pop("VLA_EXPERIMENT", None)
    paths = project_paths()
    os.chdir(paths.root)
    os.execv(
        sys.executable,
        [sys.executable, str(paths.entry_file.relative_to(paths.root)), *sys.argv[1:]],
    )
