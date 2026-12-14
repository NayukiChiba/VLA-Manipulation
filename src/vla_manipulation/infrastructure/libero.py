"""将 LeRobot 0.7.1 的单环境接口适配到一次 M1 运行。"""

import os
import platform
import random
from contextlib import contextmanager
from functools import cache
from importlib.metadata import version
from pathlib import Path

import numpy as np
import torch
from huggingface_hub import snapshot_download

CAMERAS = ("observation.images.image", "observation.images.image2")


def prepare(device: str, seed: int, config_dir: Path) -> dict:
    """在导入仿真器前设置渲染后端、种子并收集设备信息。

    Args:
        device: 默认要求 CUDA，CPU 须显式指定。
        seed: NumPy、Python、Torch 与环境共享的种子。
        config_dir: 当前工作区的 LIBERO 配置缓存。
    """
    if device == "cuda" and not torch.cuda.is_available():
        raise RuntimeError("未检测到 CUDA，请检查驱动和 PyTorch")
    if device not in ("cuda", "cpu"):
        raise ValueError("device 仅支持 cuda、cpu")
    os.environ.setdefault(
        "MUJOCO_GL", "cgl" if platform.system() == "Darwin" else "egl"
    )
    os.environ.setdefault("LIBERO_CONFIG_PATH", str(config_dir))
    reseed(seed)
    packages = (
        "lerobot",
        "hf-libero",
        "robosuite",
        "torch",
        "mujoco",
        "transformers",
        "numpy",
    )
    info = {
        "os": platform.system(),
        "arch": platform.machine(),
        "python": platform.python_version(),
        "device": device,
        "cuda": torch.version.cuda,
        "packages": {name: version(name) for name in packages},
    }
    if device == "cuda":
        info.update(
            gpu=torch.cuda.get_device_name(),
            vram_bytes=torch.cuda.get_device_properties(0).total_memory,
        )
        torch.cuda.reset_peak_memory_stats()
    return info


def reseed(seed: int):
    """恢复进程中三个随机数发生器的状态。"""
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)


def _observation(raw: dict) -> dict:
    from lerobot.sim.integrations.libero import canonical_observation

    obs = canonical_observation(raw)
    state = obs["observation.state"]
    if state.shape != (8,) or not np.isfinite(state).all():
        raise ValueError("observation.state 必须包含 8 个有限值")
    for key in CAMERAS:
        image = obs[key]
        if image.shape != (256, 256, 3) or image.dtype != np.uint8 or not np.ptp(image):
            raise ValueError(f"{key} 必须是非空的 256 × 256 RGB 图像")
    return obs


@cache
def _assets(revision: str) -> None:
    # 避免每回合重新遍历场景仓库。仅缓存已完成的下载。
    snapshot_download(
        "lerobot/libero-assets",
        repo_type="dataset",
        revision=revision,
        local_dir=Path.home() / ".cache/libero/assets",
    )


@contextmanager
def environment(settings: dict):
    """按任务和真实初始状态编号构建仿真，离开时释放渲染器。

    Args:
        settings: 评测配置，控制模式须与公开权重匹配。
    """
    from lerobot.sim.integrations.libero import LiberoEnv
    from libero.libero import benchmark

    if settings["control_mode"] != "relative":
        raise ValueError("SmolVLA LIBERO 要求 relative 模式")
    _assets(settings["assets_revision"])
    name = settings["suite"]
    suite = benchmark.get_benchmark_dict()[name]()
    env = LiberoEnv(
        task_suite=suite,
        task_suite_name=name,
        task_id=settings["task_id"],
        episode_index=settings["initial_state"],
        obs_type="pixels_agent_pos",
        control_mode=settings["control_mode"],
        control_freq=settings["control_hz"],
    )
    try:
        # LeRobot 默认对编号取模，越界会悄悄复用其他样本。
        if not 0 <= env.init_state_id < len(env._init_states):
            raise ValueError("initial_state 超出可用初始状态范围")
        raw, _ = env.reset(seed=settings["seed"])
        if not env._env.robots[0].controller.use_delta or env.action_space.shape != (
            7,
        ):
            raise RuntimeError("控制器不符合 7 维相对动作约定")

        def advance(action):
            obs, _, terminated, truncated, info = env.step(
                np.asarray(action, dtype=np.float32)
            )
            return (
                _observation(obs),
                bool(info["is_success"]),
                bool(terminated),
                bool(truncated),
            )

        yield env.task_description, _observation(raw), advance
    finally:
        env.close()
