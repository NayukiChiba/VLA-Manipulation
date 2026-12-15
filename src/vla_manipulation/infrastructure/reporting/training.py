"""ACT 的在线训练曲线与离线日志。"""

import os
from contextlib import contextmanager
from pathlib import Path

from dotenv import dotenv_values

from configs import paths, swanlab_config
from src.vla_manipulation.domain.reporting.series import training_metrics
from src.vla_manipulation.infrastructure.reporting.tracking import experiment
from src.vla_manipulation.infrastructure.storage.study_store import publish


@contextmanager
def training_log(folder: Path, signature: str, cfg: dict, start: int):
    """在同一训练归档中保存日志与恢复编号。

    Args:
        folder: 与训练签名对应的归档目录。
        signature: 训练计划 SHA-256。
        cfg: 当前实际训练配置。
        start: 已完成的更新步号。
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
    previous = (
        receipt.read_text().strip() if mode == "online" and receipt.is_file() else None
    )
    if previous is not None and not previous:
        raise ValueError("SwanLab 实验编号为空")
    public = {
        k: cfg[k]
        for k in ("steps", "batch_size", "seed", "lr", "save_every", "validate_every")
    }
    public["sha256"] = signature
    with experiment(
        folder.name, public, settings, paths.env_file, root, resume_id=previous
    ) as run:
        if mode == "online":
            publish(receipt, run.id.encode())
        print(f"SwanLab {mode} run={run.id} start={start}", flush=True)

        def log(update, validation=None):
            run.log(training_metrics(update, validation), step=update["step"])

        yield log
