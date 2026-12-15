"""共享的无语言 ACT，训练与推理使用同一组观测变换。"""

from pathlib import Path

import numpy as np
import torch
from lerobot.configs import FeatureType, PolicyFeature
from lerobot.policies.act import ACTConfig, ACTPolicy
from safetensors.torch import load_file

from src.vla_manipulation.domain.learning.training import window
from src.vla_manipulation.infrastructure.simulation.libero import CAMERAS


def make_act(cfg: dict, pretrained: bool = True, device: str = "cuda") -> ACTPolicy:
    """构建双相机、八维状态、七维动作的共享策略。

    Args:
        cfg: 已登记训练配置。
        pretrained: 首次训练时用 ImageNet 初始化视觉编码器。
        device: 明确目标设备。
    """
    features = {
        k: PolicyFeature(type=FeatureType.VISUAL, shape=(3, 256, 256)) for k in CAMERAS
    }
    features["observation.state"] = PolicyFeature(type=FeatureType.STATE, shape=(8,))
    settings = ACTConfig(
        device=device,
        input_features=features,
        output_features={"action": PolicyFeature(type=FeatureType.ACTION, shape=(7,))},
        chunk_size=cfg["chunk_size"],
        n_action_steps=cfg["n_action_steps"],
        pretrained_backbone_weights=cfg["vision_weights"] if pretrained else None,
        optimizer_lr_backbone=cfg["backbone_lr"],
        kl_weight=cfg["kl_weight"],
        push_to_hub=False,
    )
    return ACTPolicy(settings).to(device)


class Transform:
    """按相机通道和训练轨迹统计量变换输入与动作。"""

    def __init__(self, cfg: dict, stats: dict, device: str = "cuda"):
        self.device = device
        self.rgb_mean = torch.tensor(cfg["image_mean"], device=device).view(1, 3, 1, 1)
        self.rgb_std = torch.tensor(cfg["image_std"], device=device).view(1, 3, 1, 1)
        self.mean = torch.tensor(stats["mean"], dtype=torch.float32, device=device)
        self.std = torch.tensor(stats["std"], dtype=torch.float32, device=device)

    def observations(self, images: list, states: np.ndarray) -> dict:
        """生成仅含两个视角与本体状态的批次。"""
        batch = {}
        for k, rgb in zip(CAMERAS, images, strict=True):
            x = (
                torch.as_tensor(rgb, device=self.device).permute(0, 3, 1, 2).float()
                / 255
            )
            batch[k] = (x - self.rgb_mean) / self.rgb_std
        state = torch.as_tensor(states, dtype=torch.float32, device=self.device)
        batch["observation.state"] = (state - self.mean[:8]) / self.std[:8]
        return batch


class Demonstrations:
    """按轨迹映射只读数组，组装不跨轨迹的训练和验证样本。"""

    def __init__(self, path: Path, transform: Transform, chunk: int):
        self.path = path
        self.transform = transform
        self.chunk = chunk
        self.arrays = {}

    def batch(self, items: list[tuple[int, int]]) -> dict:
        """读取指定时间点，将动作末端的无效填充标为 True。"""
        states = []
        images = [[], []]
        actions = np.zeros((len(items), self.chunk, 7), dtype=np.float32)
        mask = np.ones(actions.shape[:2], dtype=bool)
        for b, (eid, start) in enumerate(items):
            if eid not in self.arrays:
                self.arrays[eid] = [
                    np.load(self.path / f"{eid}{suffix}.npy", mmap_mode="r")
                    for suffix in ("", "_0", "_1")
                ]
            values, front, wrist = self.arrays[eid]
            end, pad = window(start, len(values), self.chunk)
            states.append(values[start, :8])
            images[0].append(front[start])
            images[1].append(wrist[start])
            actions[b, : self.chunk - pad] = values[start:end, 8:]
            mask[b, : self.chunk - pad] = False
        t = self.transform
        batch = t.observations([np.stack(cam) for cam in images], np.stack(states))
        batch["action_is_pad"] = torch.as_tensor(mask, device=t.device)
        raw = torch.as_tensor(actions, device=t.device)
        normalized = (raw - t.mean[8:]) / t.std[8:]
        batch["action"] = normalized.masked_fill(
            batch["action_is_pad"].unsqueeze(-1), 0
        )
        return batch


def load_act(path: Path, cfg: dict, stats: dict):
    """加载本地训练权重，工厂仅接收策略可见的相机和状态。"""
    policy = make_act(cfg, False)
    policy.load_state_dict(load_file(path), strict=True)
    policy.eval()
    transform = Transform(cfg, stats)

    @torch.inference_mode()
    def predict(obs):
        batch = transform.observations(
            [obs[k][None] for k in CAMERAS], obs["observation.state"][None]
        )
        pred = policy.predict_action_chunk(batch)
        if pred.shape != (1, cfg["chunk_size"], 7):
            raise ValueError("ACT 动作形状不匹配")
        raw = pred[0, : cfg["n_action_steps"]] * transform.std[8:] + transform.mean[8:]
        return raw.cpu().tolist()

    def begin():
        policy.reset()
        return predict

    return begin
