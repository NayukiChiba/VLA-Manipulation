"""按轨迹边界采样，将时间维不足的动作标为填充。"""

from pathlib import Path

import numpy as np
import torch

from src.vla_manipulation.domain.learning.training import window
from src.vla_manipulation.domain.policy.observation import ACTION_DIM, STATE_DIM
from src.vla_manipulation.infrastructure.datasets.transforms import Transform


class RawBatches:
    """在本进程按需映射只读示范，整批组装 CPU 张量。"""

    def __init__(self, path: Path, chunk: int):
        """绑定数据位置，首次访问轨迹时再打开文件。

        Args:
            path: 已通过校验的示范根目录。
            chunk: 动作窗口长度。
        """
        self.path = path
        self.chunk = chunk
        self.arrays = {}

    def __getitem__(self, items: list[tuple[int, int]]) -> dict:
        """按批次索引读取双相机、状态、动作和填充掩码。"""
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
        # 跨进程保留原始 uint8 图像，预先转换成 float32 会占用四倍共享内存。
        return {
            "front": torch.from_numpy(np.stack(images[0])),
            "wrist": torch.from_numpy(np.stack(images[1])),
            "state": torch.from_numpy(np.stack(states)),
            "action": torch.from_numpy(actions),
            "action_is_pad": torch.from_numpy(mask),
        }


class Demonstrations:
    """在训练主进程共用同一套训练和验证归一化。"""

    def __init__(self, path: Path, transform: Transform, chunk: int):
        """绑定示范以及训练集统计量。

        Args:
            path: 已通过校验的示范根目录。
            transform: 目标设备上的双相机和状态变换。
            chunk: 动作窗口长度。
        """
        self.path = path
        self.transform = transform
        self.chunk = chunk
        self._reader = RawBatches(path, chunk)

    def batch(self, items: list[tuple[int, int]]) -> dict:
        """同步读取并变换一个批次。

        Args:
            items: 顺序排列的轨迹号和起始帧号。

        Returns:
            ACT 的模型输入，含动作与末端填充掩码。
        """
        return self.prepare(self._reader[items])

    def prepare(self, raw: dict) -> dict:
        """在模型所在设备变换观测并归一化有效动作。

        Args:
            raw: 本机或工作进程组装的一批 CPU 张量。

        Returns:
            可直接送入 ACT 的观测、动作和掩码。
        """
        t = self.transform
        data = {k: tensor.to(t.device, non_blocking=True) for k, tensor in raw.items()}
        batch = t.observations([data["front"], data["wrist"]], data["state"])
        batch["action_is_pad"] = data["action_is_pad"]
        normalized = (data["action"] - t.mean[STATE_DIM:]) / t.std[STATE_DIM:]
        batch["action"] = normalized.masked_fill(
            batch["action_is_pad"].unsqueeze(-1), 0
        )
        return batch
