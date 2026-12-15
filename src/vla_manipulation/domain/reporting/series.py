"""选择有明确定义的数值字段，不转发原始日志或自由文本。"""

from math import isfinite

from src.vla_manipulation.domain.evaluation.controlled import CONDITIONS, GROUPS

METRICS = (
    "episodes",
    "successes",
    "success_rate",
    "successful_steps",
    "effective_hz",
    "inference_median_ms",
    "inference_p95_ms",
)


def numeric(row: dict, keys: tuple, prefix: str) -> dict:
    """按白名单读取有限数字，无成功回合时跳过成功步数。"""
    out = {}
    for key in keys:
        x = row[key]
        if key == "successful_steps" and x is None and row["successes"] == 0:
            continue
        if type(x) not in (float, int) or not isfinite(x):
            raise ValueError("只允许有限的数值指标")
        out[f"{prefix}/{key}"] = x
    return out


def evaluation_points(data: dict, seeds: list[int], controlled: bool) -> list:
    """按评测种子生成独立数据点，拒绝进度报告。"""
    if (
        data["total"] != (900 if controlled else 1200)
        or data["verified"] != data["total"]
        or "metrics" not in data
    ):
        raise ValueError("必须通过全量复核")
    metrics = data["metrics"]
    series = (
        {f"{c}/{g}": metrics[c]["groups"][g]["all"] for c in CONDITIONS for g in GROUPS}
        if controlled
        else {
            k: metrics[k]
            for k in (
                "all",
                "libero_spatial",
                "libero_goal",
                "libero_object",
                "libero_10",
            )
        }
    )
    result = []
    for seed in seeds:
        point = {}
        for prefix, table in series.items():
            point.update(numeric(table["per_seed"][seed], METRICS, prefix))
        result.append((seed, point))
    return result


def training_points(record: dict, cfg: dict) -> list:
    """校验连续更新及验证间隔，返回每步训练和定期验证标量。"""
    steps = cfg["steps"]
    history = record["history"]
    checks = record["validation"]
    if (
        record["step"] != steps
        or [v["step"] for v in history] != list(range(1, steps + 1))
        or [v["step"] for v in checks]
        != list(range(cfg["validate_every"], steps + 1, cfg["validate_every"]))
    ):
        raise ValueError("训练或验证历史不完整")
    val = {v["step"]: numeric(v, ("l1",), "validation") for v in checks}
    return [
        (v["step"], {**numeric(v, ("loss", "norm"), "train"), **val.get(v["step"], {})})
        for v in history
    ]
