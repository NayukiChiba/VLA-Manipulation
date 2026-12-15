"""按绝对更新步编排训练、验证与恢复点。"""

from src.vla_manipulation.application.ports.training import TrainingStep
from src.vla_manipulation.domain.learning.training import validate_budget


def train_segment(
    cfg: dict,
    start: int,
    stop: int,
    *,
    update: TrainingStep,
    validate: TrainingStep,
    save: TrainingStep,
    report: TrainingStep | None = None,
) -> int:
    """仅在规定的恢复点结束，确保后续批次和验证时间不受分段影响。

    Args:
        cfg: 锁定的训练预算。
        start: 已保存的更新次数。
        stop: 目标更新次数，含该步。
        update: 单批更新与日志。
        validate: 固定样本上的验证与权重导出。
        save: 持久化优化器、网络与随机数状态。
        report: 在本步验证与保存完成后发送一次标量。
    """
    validate_budget(cfg)
    if (
        not 0 <= start <= stop <= cfg["steps"]
        or start % cfg["save_every"]
        or stop % cfg["save_every"]
    ):
        raise ValueError("训练分段需对齐检查点且不能回退")
    for step in range(start + 1, stop + 1):
        update(step)
        if step % cfg["validate_every"] == 0:
            validate(step)
        if step % cfg["save_every"] == 0:
            save(step)
        if report is not None:
            report(step)
    return stop


def choose_checkpoint(validation: list[dict]) -> dict:
    """按验证误差和步数排序，平局时使用较早权重。"""
    if not validation:
        raise ValueError("缺少固定验证集记录")
    return min(validation, key=lambda row: (row["l1"], row["step"]))
