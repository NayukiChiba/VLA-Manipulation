"""只根据策略输出的平移和夹爪预测决定动作执行前缀。"""

from math import hypot

from src.vla_manipulation.domain.policy.episode import bounded_action


def gripper_sign(value: float, previous: int, threshold: float) -> int:
    """死区内沿用上个稳定命令，避免零附近抖动误触发。"""
    if value > threshold:
        return 1
    if value < -threshold:
        return -1
    return previous


def schedule(actions: list[list[float]], previous: int, cfg: dict) -> dict:
    """从默认执行段选最早的稳定事件，绝不执行更长的序列。

    Args:
        actions: 解归一化后的策略动作，不含特权观测。
        previous: 上个执行段结束时的稳定夹爪符号，初始为零。
        cfg: 连续低速、夹爪死区、最短和默认执行长度。
    """
    if (
        not actions
        or not 1 <= cfg["minimum_steps"] <= cfg["execution_steps"]
        or not 1 <= cfg["slow_steps"] <= cfg["execution_steps"]
        or cfg["speed_threshold"] <= 0
        or not 0 < cfg["gripper_threshold"] < 1
        or previous not in {-1, 0, 1}
    ):
        raise ValueError("执行段长度、状态或阈值非法")
    prefix = actions[: cfg["execution_steps"]]
    sign = previous
    slow = 0
    reason = "fixed"
    event = None
    steps = len(prefix)
    for i, action in enumerate(prefix, 1):
        bounded_action(action)
        slow = slow + 1 if hypot(*action[:3]) < cfg["speed_threshold"] else 0
        new = gripper_sign(action[6], sign, cfg["gripper_threshold"])
        if event is None:
            if sign * new == -1:
                reason = "gripper"
            elif slow >= cfg["slow_steps"]:
                reason = "slow"
            if reason != "fixed":
                event = i
                steps = min(len(prefix), max(i, cfg["minimum_steps"]))
        sign = new
        if i >= steps:
            break
    return {
        "reason": reason,
        "event": event,
        "steps": steps,
        "last_sign": sign,
        "available": len(prefix),
    }
