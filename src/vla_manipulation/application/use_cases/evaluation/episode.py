"""在单个初始状态运行一次策略，输出逐步记录和回合汇总。"""

from collections.abc import Callable
from time import perf_counter

from src.vla_manipulation.domain.policy.episode import bounded_action, end_reason


def run_episode(
    observation: dict,
    max_steps: int,
    *,
    predict: Callable,
    advance: Callable,
    record: Callable,
) -> dict:
    """执行动作块，在结束时丢弃尚未使用的动作。

    Args:
        observation: 已重置环境的初始观测。
        max_steps: 正整数，控制步数上限。
        predict: 从当前观测生成本次需要执行的动作列表。
        advance: 接收单步动作，返回新观测、成功、终止和截断标志。
        record: 保存该步数据和动作执行后的观测。

    Returns:
        回合状态、推理次数、动作裁剪统计和各次耗时。
    """
    if max_steps < 1:
        raise ValueError("max_steps 必须为正")
    steps = clipped = 0
    latency = []
    start = perf_counter()
    while steps < max_steps:
        before = perf_counter()
        chunk = predict(observation)
        latency.append((perf_counter() - before) * 1000)
        if not chunk:
            raise ValueError("模型返回空动作块")
        for raw in chunk:
            action = bounded_action(raw)
            clipped += int(action != raw)
            observation, success, terminated, truncated = advance(action)
            steps += 1
            reason = end_reason(success, terminated, truncated or steps == max_steps)
            record(
                observation,
                {
                    "step": steps,
                    "chunk": len(latency),
                    "raw": raw,
                    "action": action,
                    "success": success,
                    "reason": reason,
                },
            )
            if reason:
                return {
                    "steps": steps,
                    "success": success,
                    "reason": reason,
                    "clipped_steps": clipped,
                    "chunks": len(latency),
                    "inference_ms": latency,
                    "loop_seconds": perf_counter() - start,
                }
