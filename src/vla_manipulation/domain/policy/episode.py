"""基线回合的输入检查和结束规则。"""

from math import isfinite

from src.vla_manipulation.domain.policy.observation import ACTION_DIM


def bounded_action(values: list[float]) -> list[float]:
    """校验解归一化结果，将有限动作限制到 LIBERO 的控制范围。

    Args:
        values: 三维位移、三维旋转增量和夹爪命令。

    Raises:
        ValueError: 动作维数或数值非法。
    """
    if len(values) != ACTION_DIM or not all(map(isfinite, values)):
        raise ValueError("action 必须包含 7 个有限值")
    return [min(1.0, max(-1.0, x)) for x in values]


def end_reason(success: bool, terminated: bool, timeout: bool) -> str | None:
    """返回终止原因，最后一步成功时优先记为成功。

    Args:
        success: 环境给出的任务成功标志。
        terminated: 仿真器结束回合。
        timeout: 环境截断或已达到步数上限。
    """
    if success:
        return "success"
    if terminated:
        return "terminated"
    return "timeout" if timeout else None
