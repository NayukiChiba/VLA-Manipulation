"""面向课程复核的单页指标与按回合检索表。"""

import csv
import io

from src.vla_manipulation.domain.evaluation.controlled import CONDITIONS, GROUPS

LABELS = {
    "act": "ACT",
    "smolvla": "SmolVLA",
    "language": "Language",
    "adaptive": "Adaptive",
    "combined": "Combined",
    "standard": "标准",
    "paraphrase": "改写",
    "lighting": "降光",
}


def _format(x):
    return "—" if x is None else f"{x:.3f}"


def evaluation(benchmark: dict, controlled: dict, policy: dict) -> str:
    """每个条件一行；每列三项值始终按 42、43、44 的顺序排列。"""
    act = policy["act"]
    lines = [
        "# LIBERO 评测清单",
        "",
        "各列由左到右为评测种子 **42 / 43 / 44**。成功率给出成功数与分母。步数只统计成功样本，无成功时标为 —。延迟以动作块为单位，频率为整个控制循环的每秒执行步数。小数保留三位，未舍入值和样本方差见对应 JSON。",
        "",
        f"- B 全套件，状态 1–30，代码 `{benchmark['commit'][:12]}`，清单 `benchmark_{benchmark['signature'][:16]}`。",
        f"- C 各套件任务 0，状态 31–45，代码 `{controlled['commit'][:12]}`，清单 `controlled_{controlled['signature'][:16]}`。改写和降光系数见同版本 `configs/controlled.yaml`。",
        f"- 基座 `{policy['model']['repo']}` 修订 `{policy['model']['revision'][:12]}`。ACT 训练 `{act['run']}`，种子 {policy['training']['seed']}，验证选中第 {act['step']} 步，权重摘要 `{act['sha256'][:12]}`。",
        "",
        "| 组别与条件 | 成功数/回合数 | 平均步数 | 延迟中位数 ms | P95 ms | 控制 Hz |",
        "| --- | --- | --- | --- | --- | --- |",
    ]

    def line(name, item, n):
        rows = [item["per_seed"][s] for s in (42, 43, 44)]
        if any(r["episodes"] != n for r in rows):
            raise ValueError("各组单种子分母不匹配")
        cols = [name, " · ".join(f"{r['successes']}/{n}" for r in rows)]
        for k in (
            "successful_steps",
            "inference_median_ms",
            "inference_p95_ms",
            "effective_hz",
        ):
            cols.append(" · ".join(_format(r[k]) for r in rows))
        lines.append("| " + " | ".join(cols) + " |")

    line("B SmolVLA", benchmark["metrics"]["all"], 400)
    for c in CONDITIONS:
        for g in GROUPS:
            line(
                f"C {LABELS[g]} · {LABELS[c]}",
                controlled["metrics"][c]["groups"][g]["all"],
                20,
            )
    return "\n".join(lines) + "\n"


def episodes(rows: list[dict]) -> str:
    """保留每个回合的工况、终止、消融触发、耗时与原始归档键。"""
    stream = io.StringIO()
    out = csv.writer(stream, lineterminator="\n")
    fields = ("suite", "task_id", "seed", "initial_state", "group", "condition")
    metrics = (
        "success",
        "reason",
        "steps",
        "chunks",
        "loop_seconds",
        "clipped_steps",
        "peak_allocated_bytes",
        "video_sha256",
    )
    out.writerow(
        [
            "signature",
            "key",
            *fields,
            *metrics,
            "retrieval_ms",
            "language_reason",
            "shortened",
            "slow",
            "gripper",
        ]
    )
    for row in rows:
        case = row["config"]["case"]
        decision = row.get("language", {})
        reduced = [x for x in row.get("decisions", []) if x["steps"] < x["available"]]
        out.writerow(
            [
                row["signature"],
                row["key"],
                *[case[k] for k in fields],
                *[row[k] for k in metrics],
                decision.get("retrieval_ms", 0),
                decision.get("reason", "original"),
                len(reduced),
                *[
                    sum(x["reason"] == reason for x in reduced)
                    for reason in ("slow", "gripper")
                ],
            ]
        )
    return stream.getvalue()
