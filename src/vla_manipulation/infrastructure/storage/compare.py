"""从本地回合记录验证重放条件与轨迹差异。"""

import json
from hashlib import sha256
from pathlib import Path


def _read(directory: Path):
    result = json.loads((directory / "result.json").read_text())
    if result["command"] != "eval" or result["run_id"] != directory.name:
        raise ValueError("需要两个独立的完整 eval 目录")
    rows = [
        json.loads(line)
        for line in (directory / "steps.jsonl").read_text().splitlines()
    ]
    if (
        not rows
        or [row["step"] for row in rows] != list(range(1, result["steps"] + 1))
        or result["frames"] != len(rows) + 1
    ):
        raise ValueError("日志步号或视频帧数不匹配")
    if (
        rows[-1]["reason"] != result["reason"]
        or rows[-1]["success"] != result["success"]
    ):
        raise ValueError("末步与回合汇总不一致")
    if (
        sha256((directory / "episode.mp4").read_bytes()).hexdigest()
        != result["video_sha256"]
    ):
        raise ValueError("回放摘要不匹配")
    return result, rows


def compare(first: Path, second: Path) -> dict:
    """核对独立回合的输入条件，标明首次轨迹差异。

    Args:
        first: 首次运行的目录。
        second: 复跑的目录。

    Raises:
        ValueError: 条件不同、复用目录或归档不完整。
    """
    if first.resolve() == second.resolve():
        raise ValueError("不能将同一回合作为复跑")
    left, a = _read(first)
    right, b = _read(second)
    for key in ("commit", "model", "evaluation", "task", "runtime"):
        if left[key] != right[key]:
            raise ValueError(f"复跑条件不同 {key}")
    difference = next((x["step"] for x, y in zip(a, b) if x != y), None)
    if difference is None and len(a) != len(b):
        difference = min(len(a), len(b)) + 1
    return {
        "runs": [first.name, second.name],
        "same_initial_images": left["initial_sha256"] == right["initial_sha256"],
        "same_initial_state": left["state"] == right["state"],
        "first_different_step": difference,
        "steps": [len(a), len(b)],
        "reasons": [left["reason"], right["reason"]],
        "same_video": left["video_sha256"] == right["video_sha256"],
    }
