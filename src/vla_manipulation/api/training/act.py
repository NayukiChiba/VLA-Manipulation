"""从已锁定的示范缓存启动共享 ACT 训练。"""

import subprocess
from hashlib import sha256

from configs import paths, training_config
from src.vla_manipulation.api.training.data import prepare_data
from src.vla_manipulation.domain.learning.training import validate_budget
from src.vla_manipulation.infrastructure.storage.study_store import (
    canonical,
    drive_root,
)


def train(resume: bool = False, until: int | None = None) -> dict:
    """运行到指定步或训练终点，同配置恢复时必须显式指定。

    Args:
        resume: 恢复最后一个完成的检查点。
        until: 本段末尾的绝对步号，默认使用完整预算。
    """
    cfg = dict(training_config)
    validate_budget(cfg)
    stop = cfg["steps"] if until is None else until
    if not 0 < stop <= cfg["steps"] or stop % cfg["save_every"]:
        raise ValueError("训练终点应为预算内保存周期的整数倍")
    root = drive_root()
    info = prepare_data(check=True)
    if cfg["dataset_sha256"] != info["sha256"]:
        raise ValueError("训练数据清单摘要不匹配")

    def git(*args):
        return subprocess.check_output(
            ["git", *args], cwd=paths.config_dir.parent, text=True
        ).strip()

    if git("status", "--porcelain"):
        raise ValueError("请使用干净检出进行训练")
    from src.vla_manipulation.infrastructure.training.act_training import fit

    protocol = {"commit": git("rev-parse", "HEAD"), "training": cfg, "dataset": info}
    key = "act_" + sha256(canonical(protocol)).hexdigest()[:16]
    return fit(
        protocol,
        paths.output_dir / "dataset" / info["cache"],
        root / "outputs" / "training" / key,
        resume,
        stop,
    )
