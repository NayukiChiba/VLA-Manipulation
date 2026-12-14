"""只从实际匹配的回合挑选代表性素材，不跨工况拼接。"""

from .controlled import CONDITIONS


def frame_indices(steps: int) -> list[int]:
    """采样首帧、两个等间隔中间帧及结束帧，保留实际步号。"""
    if steps < 3:
        raise ValueError("无法选取四个不同帧")
    return [round(i * steps / 3) for i in range(4)]


def shortlist(pairs: dict) -> dict:
    """按预先约定的组别和初态顺序列出改善、退步及其余配对。"""
    result = {}
    for condition in CONDITIONS:
        options = {"gain": [], "loss": [], "both_success": [], "both_fail": []}
        for group in ("combined", "language", "adaptive"):
            for key, block in sorted(pairs.items()):
                base = block[condition, "smolvla"]
                other = block[condition, group]
                if base["language"]["input"] != other["language"]["input"]:
                    raise ValueError("配对的用户输入不同")
                label = {
                    (False, True): "gain",
                    (True, False): "loss",
                    (True, True): "both_success",
                    (False, False): "both_fail",
                }[base["success"], other["success"]]
                options[label].append([base["key"], other["key"]])
        result[condition] = options
    return result


def select_examples(options: dict, rows: list[dict]) -> dict:
    """选择每个工况的示例、同指令成败对与长程任务，缺项明确标为空。"""
    preference = ("paraphrase", "standard", "lighting")
    improvement = next(
        (options[c]["gain"][0] for c in preference if options[c]["gain"]), None
    )
    regression = next(
        (options[c]["loss"][0] for c in preference if options[c]["loss"]), None
    )
    sequences = {c: next(v[0] for v in options[c].values() if v) for c in CONDITIONS}
    long = [
        row
        for row in rows
        if row["config"]["case"]["suite"] == "libero_10"
        and row["config"]["case"]["group"] != "act"
    ]
    long.sort(
        key=lambda r: (
            not r["success"],
            r["config"]["case"]["condition"] != "standard",
            r["config"]["case"]["group"] != "combined",
            r["key"],
        )
    )
    return {
        "improvement": improvement,
        "regression": regression,
        "sequences": sequences,
        "long": long[0]["key"] if long else None,
    }
