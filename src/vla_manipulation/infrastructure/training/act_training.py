"""独立 GPU 上的 ACT 训练、固定留出帧验证和检查点管理。"""

import json
from hashlib import sha256
from pathlib import Path
from random import Random
from time import perf_counter

import torch

from src.vla_manipulation.application.use_cases.training.optimization import (
    choose_checkpoint,
    train_segment,
)
from src.vla_manipulation.domain.learning.training import indices
from src.vla_manipulation.infrastructure.datasets.batches import Demonstrations
from src.vla_manipulation.infrastructure.datasets.prefetch import training_batches
from src.vla_manipulation.infrastructure.datasets.transforms import Transform
from src.vla_manipulation.infrastructure.policies.act import make_act
from src.vla_manipulation.infrastructure.reporting.training import training_log
from src.vla_manipulation.infrastructure.storage.study_store import canonical, publish
from src.vla_manipulation.infrastructure.training.act_steps import (
    evaluate_actions,
    optimize_batch,
)
from src.vla_manipulation.infrastructure.training.checkpoints import (
    restore,
    save_candidate,
    save_state,
)


def fit(
    protocol: dict,
    dataset_dir: Path,
    folder: Path,
    resume: bool,
    stop: int,
    *,
    workers: int = 0,
) -> dict:
    """按验证集 L1 选择最优策略，不以测试成绩选参。

    Args:
        protocol: 代码、配置及数据清单摘要。
        dataset_dir: 本地只读示范。
        folder: 项目内训练归档。
        resume: 恢复到最后一个已提交更新。
        stop: 本进程目标更新步。
        workers: 额外的 CPU 加载进程数，0 表示主进程同步读取。
    """
    if not torch.cuda.is_available():
        raise RuntimeError("ACT 训练需要 CUDA")
    cfg = protocol["training"]
    plan = canonical(protocol)
    signature = sha256(plan).hexdigest()
    if not resume and (folder / "plan.json").exists():
        raise ValueError("已存在同配置训练，请使用 act resume")
    if resume:
        if (
            not (folder / "plan.json").exists()
            or (folder / "plan.json").read_bytes() != plan
        ):
            raise ValueError("没有完全匹配的恢复计划")
        resume = any(folder.glob("step_*.json"))
    manifest = json.loads((dataset_dir / "manifest.json").read_bytes())
    seed = cfg["seed"]
    torch.manual_seed(seed)
    size = cfg["batch_size"]
    train = indices(manifest, "train")
    val = Random(seed).sample(
        indices(manifest, "validation"), cfg["validation_samples"]
    )
    demos = Demonstrations(
        dataset_dir, Transform(cfg, manifest["stats"]), cfg["chunk_size"]
    )
    policy = make_act(cfg, pretrained=not resume)
    optimizer = torch.optim.AdamW(
        policy.get_optim_params(), lr=cfg["lr"], weight_decay=cfg["weight_decay"]
    )
    start = 0
    history = []
    validation = []
    elapsed = 0.0
    if resume:
        state = restore(folder, signature)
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
    publish(folder / "loader.json", canonical({"workers": workers}))
    publish(folder / "plan.json", plan)
    started = perf_counter()

    def update(step):

        history.append(optimize_batch(policy, optimizer, next(batches), cfg, step))

    @torch.inference_mode()
    def validate(step):
        total, count = evaluate_actions(policy, demos, val, size)
        record = save_candidate(folder, policy, step, total, count)
        validation.append(record)

    def checkpoint(step):
        save_state(
            folder,
            signature,
            step,
            policy,
            optimizer,
            history,
            validation,
            elapsed + perf_counter() - started,
        )

    with (
        training_batches(demos, train, cfg, start, stop, workers) as batches,
        training_log(
            folder, signature, cfg, start, commit=protocol["commit"], workers=workers
        ) as log,
    ):
        print(
            folder.name,
            "start",
            start,
            "stop",
            stop,
            "loader_workers",
            workers,
            flush=True,
        )

        def report(step):
            record = (
                validation[-1]
                if validation and validation[-1]["step"] == step
                else None
            )
            log(history[-1], record)

        train_segment(
            cfg,
            start,
            stop,
            update=update,
            validate=validate,
            save=checkpoint,
            report=report,
        )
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
