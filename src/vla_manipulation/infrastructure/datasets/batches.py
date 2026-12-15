"""按轨迹边界采样，将时间维不足的动作标为填充。"""

from pathlib import Path

import numpy as np
import torch

from src.vla_manipulation.domain.learning.training import window
from src.vla_manipulation.domain.policy.observation import ACTION_DIM, STATE_DIM
from src.vla_manipulation.infrastructure.datasets.transforms import Transform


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
        actions = np.zeros((len(items), self.chunk, ACTION_DIM), dtype=np.float32)
        mask = np.ones(actions.shape[:2], dtype=bool)
        for b, (eid, start) in enumerate(items):
            if eid not in self.arrays:
                self.arrays[eid] = [
                    np.load(self.path / f"{eid}{suffix}.npy", mmap_mode="r")
                    for suffix in ("", "_0", "_1")
                ]
            values, front, wrist = self.arrays[eid]
            end, pad = window(start, len(values), self.chunk)
            states.append(values[start, :STATE_DIM])
            images[0].append(front[start])
            images[1].append(wrist[start])
            actions[b, : self.chunk - pad] = values[start:end, STATE_DIM:]
            mask[b, : self.chunk - pad] = False
        t = self.transform
        batch = t.observations([np.stack(cam) for cam in images], np.stack(states))
        batch["action_is_pad"] = torch.as_tensor(mask, device=t.device)
        raw = torch.as_tensor(actions, device=t.device)
        normalized = (raw - t.mean[STATE_DIM:]) / t.std[STATE_DIM:]
        batch["action"] = normalized.masked_fill(
            batch["action_is_pad"].unsqueeze(-1), 0
        )
        return batch
