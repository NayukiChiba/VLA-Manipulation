"""核对配对单位，并在种子内部按回合估计干预差异。"""

from collections import defaultdict
from statistics import mean, variance

from src.vla_manipulation.domain.evaluation.controlled import CONDITIONS, GROUPS
from src.vla_manipulation.domain.evaluation.metrics import summarize


def pair_rows(rows: list[dict]) -> dict:
    """按套件、任务、种子及初态核对同一个场景的所有试验。"""
    pairs = defaultdict(dict)
    for row in rows:
        c = row["config"]["case"]
        key = (c["suite"], c["task_id"], c["seed"], c["initial_state"])
        block = pairs[key]
        cell = (c["condition"], c["group"])
        if cell in block or cell[0] not in CONDITIONS or cell[1] not in GROUPS:
            raise ValueError(f"重复或未知的条件 {cell}")
        reference = row["standard_rgb_sha256"]
        actual = row["rgb_sha256"]
        if (
            len(reference) != 2
            or actual.keys() != reference.keys()
            or any(
                (actual[k] != v) != (cell[0] == "lighting")
                for k, v in reference.items()
            )
        ):
            raise ValueError(f"光照条件不符 {key}")
        for (condition, _), previous in block.items():
            if any(
                previous[k] != row[k]
                for k in ("task", "physics_sha256", "state", "standard_rgb_sha256")
            ):
                raise ValueError(f"配对初态不同 {key}")
            if (condition == "lighting") == (cell[0] == "lighting") and any(
                previous[k] != row[k] for k in ("initial_sha256", "rgb_sha256")
            ):
                raise ValueError(f"配对首帧不同 {key}")
            if (
                condition == cell[0]
                and previous["language"]["input"] != row["language"]["input"]
            ):
                raise ValueError(f"配对指令不同 {key}")
        block[cell] = row
    return dict(pairs)


def compare(pairs: dict, seeds: list[int]) -> dict:
    """报告五组成绩、同初态胜负和语言与调度的差分之差。

    Args:
        pairs: 已核对物理状态和观测的配对块。
        seeds: 按预登记顺序排列的种子。
    """
    if not pairs or any(
        len(b) != len(GROUPS) * len(CONDITIONS) for b in pairs.values()
    ):
        raise ValueError("不完整的配对块")
    contrasts = (
        ("language", "smolvla"),
        ("adaptive", "smolvla"),
        ("combined", "smolvla"),
        ("combined", "language"),
        ("combined", "adaptive"),
        ("smolvla", "act"),
    )
    result = {}
    for condition in CONDITIONS:
        groups = {
            g: summarize([b[condition, g] for b in pairs.values()], seeds)
            for g in GROUPS
        }
        differences = {}
        for a, b in (*contrasts, ("interaction", None)):
            values = {}
            for seed in seeds:
                changes = []
                for key, block in pairs.items():
                    if key[2] != seed:
                        continue
                    scores = {g: int(block[condition, g]["success"]) for g in GROUPS}
                    if b:
                        changes.append(scores[a] - scores[b])
                    else:
                        changes.append(
                            scores["combined"]
                            - scores["language"]
                            - scores["adaptive"]
                            + scores["smolvla"]
                        )
                values[seed] = {"n": len(changes), "delta": mean(changes)}
                if b:
                    values[seed].update(gained=changes.count(1), lost=changes.count(-1))
            rates = [v["delta"] for v in values.values()]
            differences[f"{a}_minus_{b}" if b else a] = {
                "per_seed": values,
                "mean": mean(rates),
                "sample_variance": variance(rates),
            }
        result[condition] = {"groups": groups, "contrasts": differences}
    return result
