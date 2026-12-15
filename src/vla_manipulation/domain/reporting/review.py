"""由匿名回合数值重算论文中的基准与配对差异。"""

from dataclasses import asdict

from src.vla_manipulation.domain.evaluation.metrics import summarize
from src.vla_manipulation.domain.evaluation.pairs import compare, pair_rows

COMMON = (
    "key",
    "signature",
    "reason",
    "success",
    "steps",
    "chunks",
    "inference_ms",
    "loop_seconds",
    "video_sha256",
)
PAIRED = (
    "state",
    "task",
    "physics_sha256",
    "initial_sha256",
    "standard_rgb_sha256",
    "rgb_sha256",
)


def public_row(row: dict, paired: bool) -> dict:
    """仅保留本地重算所需的字段，不复制运行环境和账号。"""
    result = {k: row[k] for k in COMMON}
    result["config"] = {"case": row["config"]["case"]}
    if paired:
        result.update({k: row[k] for k in PAIRED})
        result["language"] = {"input": row["language"]["input"]}
    return result


def recalculate(
    rows: list[dict], cases: list, signature: str, seeds: list[int], paired: bool
) -> dict:
    """检查每条记录的身份、结束条件和分母，重新计算种子内与种子间指标。

    Args:
        rows: 公开摘要行。
        cases: 由源代码配置重建的样本。
        signature: 冻结协议的完整摘要。
        seeds: 评测种子。
        paired: 是否核对成组初态并计算消融。
    """
    expected = {case.key: case for case in cases}
    if len(expected) != len(rows) or set(expected) != {r["key"] for r in rows}:
        raise ValueError("复核包缺少样本或有重复")
    for row in rows:
        case = expected[row["key"]]
        if (
            public_row(row, paired) != row
            or row["signature"] != signature
            or row["config"]["case"] != asdict(case)
            or not 1 <= row["steps"] <= case.max_steps
            or row["reason"] not in ("timeout", "success", "terminated")
            or row["success"] != (row["reason"] == "success")
            or row["reason"] == "timeout"
            and row["steps"] != case.max_steps
        ):
            raise ValueError(f"回合身份或终止条件不匹配 {case.key}")
    return compare(pair_rows(rows), seeds) if paired else summarize(rows, seeds)
