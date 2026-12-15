"""检查锁定环境是否能在目标 NVIDIA 设备执行算子、渲染和初始化视觉骨干。"""

import hashlib
import os
from pathlib import Path


def probe() -> dict:
    """在下载大文件前验证实际 CUDA 运算和离屏渲染器。"""
    os.environ.setdefault("MUJOCO_GL", "egl")
    import mujoco
    import torch
    from OpenGL import GL

    if not torch.cuda.is_available() or torch.cuda.device_count() != 1:
        raise RuntimeError("无法访问唯一 CUDA 设备")
    if torch.ones(1, device="cuda").sum().item() != 1:
        raise RuntimeError("CUDA 张量运算错误")
    ctx = mujoco.GLContext(256, 256)
    try:
        ctx.make_current()
        vendor = GL.glGetString(GL.GL_VENDOR)
        renderer = GL.glGetString(GL.GL_RENDERER)
        if not renderer or not vendor or b"NVIDIA" not in vendor:
            raise RuntimeError("请检查容器 NVIDIA EGL 映射与渲染驱动")
        return {
            "torch": torch.__version__,
            "cuda": torch.version.cuda,
            "mujoco": mujoco.__version__,
            "gpu": torch.cuda.get_device_name(),
            "renderer": renderer.decode(),
        }
    finally:
        ctx.free()


def prepare_backbone(weights: str) -> str:
    """预取 ACT 的 ResNet18 初始权重，核对官方文件名中的摘要前缀。

    Args:
        weights: 训练配置声明的 TorchVision 权重枚举。
    """
    import torch
    from torchvision.models import get_weight

    entry = get_weight(weights)
    name = Path(entry.url).name
    file = Path(torch.hub.get_dir()) / "checkpoints" / name
    if not file.is_file():
        entry.get_state_dict(progress=False, check_hash=True)
    with file.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    prefix = file.stem.rsplit("-", 1)[-1]
    if len(prefix) < 8 or not digest.startswith(prefix):
        raise ValueError("ACT 视觉初始化文件校验失败")
    return digest
