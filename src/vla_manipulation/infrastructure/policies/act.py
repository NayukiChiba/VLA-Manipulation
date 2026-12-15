"""共享的无语言 ACT，训练与推理使用同一组观测变换。"""

from pathlib import Path

import torch
from lerobot.configs import FeatureType, PolicyFeature
from lerobot.policies.act import ACTConfig, ACTPolicy
from safetensors.torch import load_file

from src.vla_manipulation.domain.policy.observation import (
    ACTION_DIM,
    CAMERAS,
    RGB_SHAPE,
    STATE_DIM,
)
from src.vla_manipulation.infrastructure.datasets.transforms import Transform


def make_act(cfg: dict, pretrained: bool = True, device: str = "cuda") -> ACTPolicy:
    """构建双相机、八维状态、七维动作的共享策略。

    Args:
        cfg: 已登记训练配置。
        pretrained: 首次训练时用 ImageNet 初始化视觉编码器。
        device: 明确目标设备。
    """
    features = {
        k: PolicyFeature(type=FeatureType.VISUAL, shape=(RGB_SHAPE[2], *RGB_SHAPE[:2]))
        for k in CAMERAS
    }
    features["observation.state"] = PolicyFeature(
        type=FeatureType.STATE, shape=(STATE_DIM,)
    )
    settings = ACTConfig(
        device=device,
        input_features=features,
        output_features={
            "action": PolicyFeature(type=FeatureType.ACTION, shape=(ACTION_DIM,))
        },
        chunk_size=cfg["chunk_size"],
        n_action_steps=cfg["n_action_steps"],
        pretrained_backbone_weights=cfg["vision_weights"] if pretrained else None,
        optimizer_lr_backbone=cfg["backbone_lr"],
        kl_weight=cfg["kl_weight"],
        push_to_hub=False,
    )
    return ACTPolicy(settings).to(device)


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
        if pred.shape != (1, cfg["chunk_size"], ACTION_DIM):
            raise ValueError("ACT 动作形状不匹配")
        raw = (
            pred[0, : cfg["n_action_steps"]] * transform.std[STATE_DIM:]
            + transform.mean[STATE_DIM:]
        )
        return raw.cpu().tolist()

    def begin():
        policy.reset()
        return predict

    return begin
