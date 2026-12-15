"""按里程碑逐项核对，禁止在验收失败时越过当前阶段。"""

from collections.abc import Callable

STAGES = ("benchmark", "training", "curve", "pilot", "controlled")


def sequence(through: str, perform: Callable) -> dict:
    """每个阶段均验收已有记录或完成剩余工作，异常立即传出。

    Args:
        through: 本轮验收的最后一个阶段。
        perform: 执行指定阶段，读取此前的验收结果。
    """
    if through not in STAGES:
        raise ValueError("未知复现实验终点")
    done = {}
    for stage in STAGES:
        done[stage] = perform(stage, done)
        if stage == through:
            break
    return done
