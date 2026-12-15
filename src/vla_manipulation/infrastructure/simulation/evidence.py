"""记录可逐步复核的状态、控制量和双视角回放。"""

import json
from contextlib import closing
from hashlib import sha256
from pathlib import Path

import imageio_ffmpeg as ffmpeg
import numpy as np
from PIL import Image

from src.vla_manipulation.infrastructure.simulation.libero import CAMERAS


def write_json(path: Path, data: dict):
    """将本地运行数据保存为 UTF-8 JSON，禁止非有限浮点值。

    Args:
        path: 目标文件。
        data: 不含密钥的配置或结果。
    """
    path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
    )


def frame(obs: dict) -> np.ndarray:
    """拼接外部和腕部观测，左侧为外部相机。

    Args:
        obs: LeRobot 规范化观测。
    """
    return np.concatenate([obs[key] for key in CAMERAS], axis=1)


def save_initial(directory: Path, obs: dict) -> dict:
    """保存双路首帧与初始位姿。

    Args:
        directory: 运行目录。
        obs: 重置和稳定后的首个观测。
    """
    first = frame(obs)
    Image.fromarray(first).save(directory / "initial.png")
    return {
        "initial_sha256": sha256(first).hexdigest(),
        "state": obs["observation.state"].tolist(),
    }


def encode(directory: Path, frames: list, fps: int) -> dict:
    """离线编码全部观测并解码回读，帧数不符时拒绝验收。

    Args:
        directory: 运行目录。
        frames: 含首帧和末帧的双视角 RGB 数组。
        fps: 仿真控制频率。
    """
    path = directory / "episode.mp4"
    h, w, _ = frames[0].shape
    Image.fromarray(frames[-1]).save(directory / "terminal.png")
    with closing(
        ffmpeg.write_frames(str(path), (w, h), fps=fps, codec="libx264")
    ) as writer:
        next(writer)
        for image in frames:
            writer.send(image.tobytes())
    with closing(ffmpeg.read_frames(str(path))) as reader:
        meta = next(reader)
        count = sum(1 for _ in reader)
    if count != len(frames) or meta["size"] != (w, h):
        raise RuntimeError("视频回读的帧数或分辨率不匹配")
    return {
        "video": path.name,
        "video_sha256": sha256(path.read_bytes()).hexdigest(),
        "frames": count,
    }
