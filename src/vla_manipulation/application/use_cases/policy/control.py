"""在实际预测动作上应用执行调度，按调用隔离回合历史。"""

from collections import deque
from collections.abc import Callable

from src.vla_manipulation.domain.policy.schedule import schedule


def adapt(infer: Callable, cfg: dict, records: list | deque) -> Callable:
    """绑定一次回合的夹爪历史和决策记录，返回动作前缀预测器。

    Args:
        infer: 仅接收策略可见观测的基座预测器。
        cfg: 冻结调度规则。
        records: 逐动作块决策记录。
    """
    previous = 0

    def predict(obs):
        nonlocal previous
        actions = infer(obs)
        item = schedule(actions, previous, cfg)
        previous = item["last_sign"]
        records.append(item)
        return actions[: item["steps"]]

    return predict
