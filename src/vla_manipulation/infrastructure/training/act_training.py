"""独立 GPU 上的 ACT 训练、固定留出帧验证和检查点管理。"""

import io
import json
from hashlib import sha256
from pathlib import Path
from random import Random
from time import perf_counter

import torch
from safetensors.torch import save

from src.vla_manipulation.application.use_cases.training.optimization import (
    choose_checkpoint,
    train_segment,
)
from src.vla_manipulation.domain.learning.training import indices, sample_batch
from src.vla_manipulation.infrastructure.datasets.batches import Demonstrations
from src.vla_manipulation.infrastructure.datasets.transforms import Transform
from src.vla_manipulation.infrastructure.policies.act import make_act
from src.vla_manipulation.infrastructure.storage.study_store import canonical, publish


def _digest(data: bytes) -> str:
    return sha256(data).hexdigest()


def _restore(folder, signature):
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


def fit(protocol: dict, cache: Path, folder: Path, resume: bool, stop: int) -> dict:
    """按验证集 L1 选择最优策略，不以测试成绩选参。

    Args:
        protocol: 代码、配置及数据清单摘要。
        cache: 本地只读示范。
        folder: 项目内训练归档。
        resume: 恢复到最后一个已提交更新。
        stop: 本进程目标更新步。
    """
    if not torch.cuda.is_available():
        raise RuntimeError("ACT 训练需要 CUDA")
    cfg = protocol["training"]
    plan = canonical(protocol)
    signature = _digest(plan)
    if not resume and (folder / "plan.json").exists():
        raise ValueError("已存在同配置训练，请显式使用 --resume")
    if resume:
        if (
            not (folder / "plan.json").exists()
            or (folder / "plan.json").read_bytes() != plan
        ):
            raise ValueError("没有完全匹配的恢复计划")
        resume = any(folder.glob("step_*.json"))
    manifest = json.loads((cache / "manifest.json").read_bytes())
    seed = cfg["seed"]
    torch.manual_seed(seed)
    size = cfg["batch_size"]
    train = indices(manifest, "train")
    val = Random(seed).sample(
        indices(manifest, "validation"), cfg["validation_samples"]
    )
    demos = Demonstrations(cache, Transform(cfg, manifest["stats"]), cfg["chunk_size"])
    policy = make_act(cfg, pretrained=not resume)
    optimizer = torch.optim.AdamW(
        policy.get_optim_params(), lr=cfg["lr"], weight_decay=cfg["weight_decay"]
    )
    start = 0
    history = []
    validation = []
    elapsed = 0.0
    if resume:
        state = _restore(folder, signature)
        policy.load_state_dict(state["model"], strict=True)
        optimizer.load_state_dict(state["optimizer"])
        torch.set_rng_state(state["cpu_rng"])
        torch.cuda.set_rng_state(state["cuda_rng"])
        start = state["step"]
        history, validation, elapsed = (
            state["history"],
            state["validation"],
            state["seconds"],
        )
        del state
    publish(folder / "plan.json", plan)
    started = perf_counter()
    print(folder.name, "start", start, "stop", stop, flush=True)

    def update(step):
        policy.train()
        batch = demos.batch(sample_batch(train, seed, step, size))
        optimizer.zero_grad(set_to_none=True)
        loss, metrics = policy(batch)
        if not torch.isfinite(loss):
            raise RuntimeError(f"非有限损失，更新步 {step}")
        loss.backward()
        grad = torch.nn.utils.clip_grad_norm_(
            policy.parameters(), cfg["clip_norm"], error_if_nonfinite=True
        )
        optimizer.step()
        history.append(
            {
                "step": step,
                "loss": float(loss.detach()),
                "norm": float(grad),
                **{k: float(v) for k, v in metrics.items()},
            }
        )
        if step == 1 or step % 100 == 0:
            print(history[-1], flush=True)

    @torch.inference_mode()
    def validate(step):
        policy.eval()
        policy.reset()
        total = count = 0
        for i in range(0, len(val), size):
            batch = demos.batch(val[i : i + size])
            target = batch.pop("action")
            valid = ~batch.pop("action_is_pad")
            error = (policy.predict_action_chunk(batch) - target).abs()
            total += error[valid].sum().item()
            count += int(valid.sum()) * target.shape[-1]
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
        validation.append(record)
        print(record, flush=True)

    def checkpoint(step):
        stream = io.BytesIO()
        seconds = elapsed + perf_counter() - started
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

    train_segment(cfg, start, stop, update=update, validate=validate, save=checkpoint)
    result = {
        "run": folder.name,
        "step": stop,
        "signature": signature,
        "validation": validation,
        "parameters": sum(p.numel() for p in policy.parameters()),
    }
    if stop == cfg["steps"]:
        result["selected"] = choose_checkpoint(validation)
        result["stats"] = manifest["stats"]
        publish(folder / "result.json", canonical(result))
    return result
