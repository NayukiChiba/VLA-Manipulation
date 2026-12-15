"""将 LeRobot 0.7.1 的单环境接口适配到一次单回合评测。"""

import os
import platform
import random
from contextlib import contextmanager
from functools import cache
from hashlib import sha256
from importlib.metadata import version
from pathlib import Path

import numpy as np
import torch
from huggingface_hub import snapshot_download

from configs import paths
from src.vla_manipulation.domain.policy.observation import CAMERAS, RGB_SHAPE, STATE_DIM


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
    if state.shape != (STATE_DIM,) or not np.isfinite(state).all():
        raise ValueError("observation.state 必须包含 8 个有限值")
    for key in CAMERAS:
        image = obs[key]
        if image.shape != RGB_SHAPE or image.dtype != np.uint8 or not np.ptp(image):
            raise ValueError(f"{key} 必须是非空的 256 × 256 RGB 图像")
    return obs


@cache
def _assets(revision: str) -> None:
    # 避免每回合重新遍历场景仓库。仅缓存已完成的下载。
    snapshot_download(
        "lerobot/libero-assets",
        repo_type="dataset",
        revision=revision,
        local_dir=paths.assets_dir,
    )


def _physical_state(env) -> str:
    d = env._env.sim.data
    return sha256(d.qpos.tobytes() + d.qvel.tobytes()).hexdigest()


def _light(env, raw, scale: float) -> dict:
    if not 0 < scale < 1:
        raise ValueError("光照系数应在零和一之间")
    before = _observation(raw)
    physics = _physical_state(env)
    model = env._env.sim.model._model
    for component in ("ambient", "diffuse", "specular"):
        getattr(model, f"light_{component}")[:] *= scale
        getattr(model.vis.headlight, component)[:] *= scale
    # 直接读取相机，不对腕部以外的传感器额外调用 update 或改变其采样时钟。
    sensors = env._env.env._observables
    pixels = {
        env.camera_name_mapping[k]: sensors[k]._sensor({}) for k in env.camera_name
    }
    raw = {**raw, "pixels": pixels}
    after = _observation(raw)
    if physics != _physical_state(env) or not np.array_equal(
        before["observation.state"], after["observation.state"]
    ):
        raise RuntimeError("光照切换前后仿真或本体状态不同")
    if any(np.array_equal(before[k], after[k]) for k in CAMERAS):
        raise RuntimeError("双视角未同时呈现光照变化")
    return raw


@contextmanager
def environment(
    settings: dict, *, lighting_scale: float = 1.0, diagnostics: dict | None = None
):
    """按任务和真实初始状态编号构建仿真，离开时释放渲染器。

    Args:
        settings: 评测配置，控制模式须与公开权重匹配。
        lighting_scale: 仿真光强系数，默认保持原值。
        diagnostics: 可选的初始物理状态和标准画面摘要输出，仅用于校验。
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
        if diagnostics is not None:
            obs = _observation(raw)
            diagnostics.update(
                physics_sha256=_physical_state(env),
                standard_rgb_sha256={
                    k: sha256(obs[k].tobytes()).hexdigest() for k in CAMERAS
                },
            )
        if lighting_scale != 1.0:
            raw = _light(env, raw, lighting_scale)
        if diagnostics is not None:
            actual = _observation(raw)
            diagnostics["rgb_sha256"] = {
                k: sha256(actual[k].tobytes()).hexdigest() for k in CAMERAS
            }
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
