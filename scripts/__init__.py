"""根据已解析的配置选择平台适配器。"""

import os


def configure_platform(paths, *, initialize: bool = False) -> None:
    """只在准备训练资源或运行实验前校验设备与归档，计划和帮助无需设备。"""
    backend = os.environ.get("VLA_STORAGE_BACKEND")
    if backend and backend != paths.platform:
        raise ValueError("冻结实验的存储平台与 platform.yaml 的生效值不一致")
    if paths.platform == "local":
        return
    if paths.platform == "autodl":
        from scripts.autodl import configure

        configure(paths, initialize=initialize)
    elif paths.platform == "colab":
        from scripts.colab import configure

        configure(paths)
    else:
        raise ValueError(f"未知平台 {paths.platform}")
    os.environ.update(
        MUJOCO_GL="egl",
        MPLBACKEND="Agg",
        TOKENIZERS_PARALLELISM="false",
        __EGL_VENDOR_LIBRARY_FILENAMES=str(paths.egl_file),
        OMP_NUM_THREADS="1",
        OPENBLAS_NUM_THREADS="1",
    )
