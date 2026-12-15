"""训练与推理共享的双相机和状态归一化。"""

import numpy as np
import torch

from src.vla_manipulation.domain.policy.observation import CAMERAS, STATE_DIM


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
        batch["observation.state"] = (state - self.mean[:STATE_DIM]) / self.std[
            :STATE_DIM
        ]
        return batch
