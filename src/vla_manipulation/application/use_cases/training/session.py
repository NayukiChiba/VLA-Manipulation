"""在装载 GPU 实现前验证训练参数、输入摘要与版本。"""

from collections.abc import Callable

from src.vla_manipulation.application.ports.training import TrainingBackend
from src.vla_manipulation.domain.learning.training import validate_budget


def train_session(
    settings: dict,
    resume: bool,
    until: int | None,
    *,
    dataset: Callable[[], dict],
    revision: Callable[[], str],
    fit: TrainingBackend,
) -> dict:
    """将运行条件冻结到训练协议后执行一次训练或恢复。

    Args:
        settings: 训练参数快照。
        resume: 是否从归档恢复。
        until: 可选的绝对更新步。
        dataset: 返回已核验的本地示范信息。
        revision: 只返回干净检出的提交号。
        fit: 绑定存储与模型训练实现的执行函数。
    """
    validate_budget(settings)
    stop = settings["steps"] if until is None else until
    if not 0 < stop <= settings["steps"] or stop % settings["save_every"]:
        raise ValueError("训练终点应为预算内保存周期的整数倍")
    info = dataset()
    if settings["dataset_sha256"] != info["sha256"]:
        raise ValueError("训练数据清单摘要不匹配")
    protocol = {"commit": revision(), "training": settings, "dataset": info}
    return fit(protocol, resume, stop)
