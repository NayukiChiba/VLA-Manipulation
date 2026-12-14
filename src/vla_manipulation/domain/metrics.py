"""对冻结样本按种子等权汇总，保留成功回合条件分母。"""

from collections import defaultdict
from math import ceil, isfinite
from statistics import mean, median, variance


def seed_metrics(rows: list[dict]) -> dict:
    """计算同一随机种子的成功率、步数、耗时与有效频率。

    Args:
        rows: 非空的回合摘要列表，含预热后每次模型调用耗时。
    """
    if not rows:
        raise ValueError("空样本无法计算指标")
    for row in rows:
        if (
            not row["inference_ms"]
            or row["chunks"] != len(row["inference_ms"])
            or row["steps"] < 1
            or not all(
                isfinite(x) and x > 0
                for x in [row["loop_seconds"], *row["inference_ms"]]
            )
        ):
            raise ValueError("缺少有效的控制时长或推理记录")
    success = [r["steps"] for r in rows if r["success"]]
    latency = sorted(ms for r in rows for ms in r["inference_ms"])
    return {
        "episodes": len(rows),
        "successes": len(success),
        "success_rate": len(success) / len(rows),
        "successful_steps": mean(success) if success else None,
        "inference_median_ms": median(latency),
        "inference_p95_ms": latency[ceil(0.95 * len(latency)) - 1],
        "effective_hz": sum(r["steps"] for r in rows)
        / sum(r["loop_seconds"] for r in rows),
    }


def summarize(rows: list[dict], seeds: list[int]) -> dict:
    """报告总体、逐套件和逐任务结果，并拒绝不平衡的分母。

    Args:
        rows: 同一组别和条件的完整评测。
        seeds: 预登记的独立种子列表。
    """
    if len(set(seeds)) != len(seeds) or len(seeds) < 2 or not rows:
        raise ValueError("缺少独立种子或有效样本")
    buckets = defaultdict(lambda: defaultdict(list))
    for row in rows:
        case = row["config"]["case"]
        suite = case["suite"]
        for label in ("all", suite, f"{suite}/task_{case['task_id']}"):
            buckets[label][case["seed"]].append(row)
    result = {}
    for label, group in buckets.items():
        if set(group) != set(seeds) or len({len(v) for v in group.values()}) != 1:
            raise ValueError("各种子分母不匹配")
        values = {s: seed_metrics(group[s]) for s in seeds}
        aggregate = {}
        for metric in (
            "success_rate",
            "successful_steps",
            "inference_median_ms",
            "inference_p95_ms",
            "effective_hz",
        ):
            xs = [v[metric] for v in values.values()]
            aggregate[metric] = (
                None
                if None in xs
                else {"mean": mean(xs), "sample_variance": variance(xs)}
            )
        result[label] = {"per_seed": values, "aggregate": aggregate}
    return result
