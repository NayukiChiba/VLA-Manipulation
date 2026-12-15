"""ACT 的在线训练曲线与离线日志。"""

import os
import platform
from contextlib import contextmanager
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

from dotenv import dotenv_values

from configs import paths, swanlab_config
from src.vla_manipulation.domain.reporting.series import (
    experiment_name,
    training_metrics,
)
from src.vla_manipulation.infrastructure.reporting.tracking import experiment
from src.vla_manipulation.infrastructure.storage.study_store import publish


@contextmanager
def training_log(
    folder: Path,
    signature: str,
    cfg: dict,
    start: int,
    *,
    commit: str,
    workers: int = 0,
):
    """在同一训练归档中保存日志与恢复编号。

    Args:
        folder: 与训练签名对应的归档目录。
        signature: 训练计划 SHA-256。
        cfg: 当前实际训练配置。
        start: 已完成的更新步号。
        commit: 本次实际执行的代码版本。
        workers: 额外的示范加载进程数。
    """
    mode = swanlab_config["training_mode"]
    if mode == "auto":
        values = {**dotenv_values(paths.env_file), **os.environ}
        mode = (
            "online"
            if all(values.get(k) for k in ("SWANLAB_API_KEY", "WHU_SWANLAB_WORKSPACE"))
            else "offline"
        )
    settings = {**swanlab_config, "mode": mode}
    root = folder / "swanlab"
    receipt = root / "online.id"
    # SDK 会将日志目录打印到标准输出，外置归档的绝对路径可能包含用户名。
    if root.absolute().is_relative_to(Path.cwd()):
        log_dir = root.absolute().relative_to(Path.cwd())
    else:
        log_dir = paths.sdk_dir / folder.name
        if not log_dir.is_relative_to(Path.cwd()):
            raise ValueError("请将 sdk_dir 设在工作目录内，避免日志暴露个人路径")
        log_dir = log_dir.relative_to(Path.cwd())
    previous = (
        receipt.read_text().strip() if mode == "online" and receipt.is_file() else None
    )
    if previous is not None and not previous:
        raise ValueError("SwanLab 实验编号为空")
    public = {
        k: cfg[k]
        for k in (
            "steps",
            "batch_size",
            "seed",
            "lr",
            "save_every",
            "validate_every",
            "backbone_lr",
            "weight_decay",
            "clip_norm",
            "kl_weight",
            "validation_samples",
            "chunk_size",
            "n_action_steps",
            "dataset_sha256",
            "vision_weights",
            "image_mean",
            "image_std",
        )
    }
    public.update(
        sha256=signature,
        commit=commit,
        python=platform.python_version(),
        os=platform.system(),
        arch=platform.machine(),
        policy="ACT",
        loader_workers=workers,
        platform=settings["platform"],
    )
    for package in ("lerobot", "torch", "torchvision", "numpy", "swanlab", "protobuf"):
        try:
            public[package] = version(package)
        except PackageNotFoundError:
            continue
    with experiment(
        experiment_name(settings["platform"], "act", signature),
        public,
        settings,
        paths.env_file,
        log_dir,
        resume_id=previous,
        training=True,
    ) as run:
        if mode == "online":
            publish(receipt, run.id.encode())
        print(f"SwanLab {mode} run={run.id} start={start}", flush=True)

        def log(update, validation=None):
            metrics = training_metrics(update, validation)
            step = update["step"]
            run.log(metrics, step=step)
            if step == start + 1 or step % 100 == 0 or validation is not None:
                fields = " ".join(f"{k}={v:.6g}" for k, v in metrics.items())
                print(f"ACT step={step}/{cfg['steps']} {fields}", flush=True)

        yield log
