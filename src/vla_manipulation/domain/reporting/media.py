"""按配对初态分别比较策略变化和指令变化。"""

from src.vla_manipulation.domain.evaluation.controlled import CONDITIONS


def frame_indices(steps: int) -> list[int]:
    """采样首帧、两个等间隔中间帧及结束帧，保留实际步号。"""
    if steps < 3:
        raise ValueError("无法选取四个不同帧")
    return [round(i * steps / 3) for i in range(4)]


def _direction(base, other):
    return {
        (False, True): "gain",
        (True, False): "loss",
        (True, True): "both_success",
        (False, False): "both_fail",
    }[base["success"], other["success"]]


def wording_comparison(pairs: dict) -> dict:
    """固定基座及初态，登记原句到改写的成败变化。

    Args:
        pairs: 经 pair_rows 核验物理状态、首帧与指令的配对块。

    Returns:
        各方向计数、全部回合对和优先复查的失败样本。全成功时样本为空。

    Raises:
        ValueError: 缺少配对或原句和改写相同。
    """

    def evidence(row):
        return {
            "input": row["language"]["input"],
            **{
                k: row[k] for k in ("key", "success", "reason", "steps", "video_sha256")
            },
        }

    if not pairs:
        raise ValueError("缺少原句与改写的配对")
    counts = dict.fromkeys(("loss", "gain", "both_fail", "both_success"), 0)
    records = []
    for (suite, task, seed, state), block in sorted(pairs.items()):
        a = block.get(("standard", "smolvla"))
        b = block.get(("paraphrase", "smolvla"))
        if not a or not b or a["language"]["input"] == b["language"]["input"]:
            raise ValueError("缺少有效的基座指令对")
        direction = _direction(a, b)
        counts[direction] += 1
        records.append(
            {
                "suite": suite,
                "task_id": task,
                "seed": seed,
                "initial_state": state,
                "direction": direction,
                "standard": evidence(a),
                "paraphrase": evidence(b),
            }
        )
    example = next(
        (
            [r["standard"]["key"], r["paraphrase"]["key"]]
            for label in ("loss", "gain", "both_fail")
            for r in records
            if r["direction"] == label
        ),
        None,
    )
    return {"counts": counts, "pairs": records, "example": example}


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
                label = _direction(base, other)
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
    # 同一初态的改写经校验后可能还原为原句，两个回合键也可能对应同一段画面。
    paired_videos = {
        row["video_sha256"] for row in rows if improvement and row["key"] in improvement
    }
    long = [
        row
        for row in rows
        if row["config"]["case"]["suite"] == "libero_10"
        and row["config"]["case"]["group"] != "act"
    ]
    long.sort(
        key=lambda r: (
            not r["success"],
            r["video_sha256"] in paired_videos,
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
