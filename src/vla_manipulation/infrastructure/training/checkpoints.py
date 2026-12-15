"""Torch 训练断点和推理候选的独立存储。"""

import io
import json
from hashlib import sha256
from pathlib import Path

import torch
from safetensors.torch import save

from src.vla_manipulation.infrastructure.storage.study_store import canonical, publish


def _digest(data: bytes) -> str:
    return sha256(data).hexdigest()


def restore(folder: Path, signature: str) -> dict:
    """核对最后一次完整提交的状态和摘要，拒绝错配。"""
    records = sorted(folder.glob("step_*.json"))
    if not records:
        raise ValueError("无可恢复的检查点")
    record = json.loads(records[-1].read_bytes())
    expected = f"state_{record['step']:05d}_{record['sha256'][:16]}.pt"
    if record["file"] != expected or Path(expected).name != expected:
        raise ValueError("恢复文件名不匹配")
    data = (folder / expected).read_bytes()
    if record["sha256"] != _digest(data) or record["signature"] != signature:
        raise ValueError("恢复文件摘要或配置不匹配")
    state = torch.load(io.BytesIO(data), map_location="cpu", weights_only=True)
    if state["step"] != record["step"] or state["signature"] != signature:
        raise ValueError("恢复步号或训练协议不一致")
    return state


def save_candidate(folder, policy, step, total, count):
    """导出单个验证候选并记录有效动作上的平均绝对误差。"""
    data = save(policy.state_dict())
    code = _digest(data)
    filename = f"act_{step:05d}_{code[:12]}.safetensors"
    publish(folder / filename, data)
    record = {
        "step": step,
        "l1": total / count,
        "valid_elements": count,
        "file": filename,
        "sha256": code,
    }
    return record


def save_state(
    folder, signature, step, policy, optimizer, history, validation, seconds
):
    """先发布模型、优化器和随机数状态，最后写入恢复索引。"""
    stream = io.BytesIO()
    state = {
        "signature": signature,
        "step": step,
        "model": policy.state_dict(),
        "optimizer": optimizer.state_dict(),
        "cpu_rng": torch.get_rng_state(),
        "cuda_rng": torch.cuda.get_rng_state(),
        "history": history,
        "validation": validation,
        "seconds": seconds,
    }
    torch.save(state, stream)
    data = stream.getvalue()
    file = folder / f"step_{step:05d}"
    meta = {
        "signature": signature,
        "step": step,
        "sha256": _digest(data),
        "seconds": seconds,
        "gpu": torch.cuda.get_device_name(),
        "history": history,
        "validation": validation,
    }
    meta["file"] = f"state_{step:05d}_{meta['sha256'][:16]}.pt"
    publish(folder / meta["file"], data)
    publish(file.with_suffix(".json"), canonical(meta))
    print("checkpoint", step, meta["sha256"], flush=True)
