"""根据受控条件组装实际传给策略的指令和诊断记录。"""

from collections.abc import Callable, Mapping

from src.vla_manipulation.domain.evaluation.controlled import instruction
from src.vla_manipulation.domain.evaluation.study import Case


def policy_input(
    case: Case, task: str, settings: Mapping, dev: Mapping, retrieve: Callable | None
) -> dict:
    """只将改写后的用户输入交给检索器，ACT 不接收语言。

    Args:
        case: 预登记任务、工况和策略组。
        task: 环境原始指令。
        settings: 正式改写配置。
        dev: 开发改写配置。
        retrieve: 仅语言和组合组需要的检索实现。
    """
    text = instruction(case, task, settings, dev)
    if case.group in {"language", "combined"}:
        if retrieve is None:
            raise ValueError("语言组缺少检索器")
        return retrieve(text)
    is_act = case.group == "act"
    return {
        "input": text,
        "instruction": None if is_act else text,
        "reason": "no_language" if is_act else "original",
        "retrieval_ms": 0.0,
    }
