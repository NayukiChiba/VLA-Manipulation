"""仅对可解析且与训练候选一致的英语指令执行替换。"""

import re
from math import isfinite


def constraints(text: str) -> tuple | None:
    """提取有限领域中的动作、对象、位置和目标；未解析部分导致拒绝。"""
    text = " ".join(text.lower().strip(" .!").replace("’", "'").split())
    text = re.sub(r"^(?:please |carefully |when ready, |for this task, )", "", text)
    text = re.sub(r"\bthe ", "", text)
    text = text.replace("centre", "middle").replace("center", "middle")
    if re.fullmatch(
        r"(?:open|pull open|slide open) (?:cabinet's middle drawer|middle (?:drawer of cabinet|cabinet drawer))",
        text,
    ):
        return ("open", "drawer", "middle", "cabinet")
    text = text.replace("dish", "plate")
    text = re.sub(
        r"^(?:pick up|take|lift|grasp) (.+?) and (?:place|put|set) it ",
        r"move \1 ",
        text,
    )
    move = re.fullmatch(
        r"(?:put|set|place|move|transfer|bring) (.+) (on|onto|in|into|inside) (plate|basket)",
        text,
    )
    if not move:
        return None
    objects, relation, dest = move.groups()
    relation = "on" if relation in {"on", "onto"} else "in"
    if re.fullmatch(
        "black bowl between (plate and ramekin|ramekin and plate)", objects
    ):
        return ("place", "black bowl", "between", "plate", "ramekin", relation, dest)
    both = objects.startswith("both ")
    parts = objects.removeprefix("both ").split(" and ")
    if both and len(parts) != 2:
        return None
    items = []
    for part in parts:
        match = re.fullmatch(
            r"(?:can of (alphabet soup|tomato sauce)|(alphabet soup|tomato sauce)(?: can)?)",
            part,
        )
        if not match:
            return None
        items.append(match[1] or match[2])
    return ("place", tuple(sorted(items)), relation, dest)


def select_instruction(
    text: str, candidates: list[str], scores: list[float], cfg: dict
) -> dict:
    """依据两名相似度、领先差距与可验证语义决定执行文本。

    Args:
        text: 可见指令。
        candidates: 训练集原文列表。
        scores: 输入与各候选的余弦相似度。
        cfg: 已登记的最小相似度和领先差值。
    """
    if (
        len(candidates) != len(scores)
        or len(scores) < 2
        or not all(map(isfinite, scores))
    ):
        raise ValueError("检索候选与得分不一致")
    best, second = sorted(range(len(scores)), key=scores.__getitem__, reverse=True)[:2]
    score = scores[best]
    margin = score - scores[second]
    match = candidates[best]
    parsed = constraints(text)
    if text in candidates:
        reason = "original"
    elif score < cfg["min_score"]:
        reason = "score"
    elif margin < cfg["min_margin"]:
        reason = "margin"
    elif parsed is None or parsed != constraints(match):
        reason = "constraints"
    else:
        reason = "matched"
    return {
        "input": text,
        "instruction": match if reason == "matched" else text,
        "candidate": match,
        "runner_up": candidates[second],
        "score": score,
        "margin": margin,
        "reason": reason,
    }
