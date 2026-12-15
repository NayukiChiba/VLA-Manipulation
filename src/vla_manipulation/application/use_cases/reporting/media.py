"""将成对样本转换成可复查的图像和视频选取方案。"""

from dataclasses import dataclass

from src.vla_manipulation.domain.reporting.media import (
    select_examples,
    shortlist,
    wording_comparison,
)


@dataclass(frozen=True)
class MediaPlan:
    """同条件对照与不同指令的诊断样本分别保存。"""

    candidates: dict
    wording: dict
    selected: dict
    by_key: dict
    figures: dict
    videos: dict


def plan_media(pairs: dict, rows: list) -> MediaPlan:
    """选出同初态的对照组、退步样例和长程视频。"""
    options = shortlist(pairs)
    wording = wording_comparison(pairs)
    selected = select_examples(options, rows)
    by_key = {r["key"]: r for r in rows}
    figures = {
        f"frames_{c}": [by_key[k] for k in keys]
        for c, keys in selected["sequences"].items()
    }
    if selected["regression"]:
        figures["frames_regression"] = [by_key[k] for k in selected["regression"]]
    videos = {"long_horizon": by_key[selected["long"]]}
    if selected["improvement"]:
        a, b = selected["improvement"]
        videos.update(baseline_failure=by_key[a], improved_success=by_key[b])

    return MediaPlan(options, wording, selected, by_key, figures, videos)
