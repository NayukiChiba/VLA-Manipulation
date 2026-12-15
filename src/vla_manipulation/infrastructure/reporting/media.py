"""按已完成的受控实验导出正式素材，开发回放与交付分开。"""

from dataclasses import asdict
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

from configs import paths, study_config
from src.vla_manipulation.application.use_cases.reporting.media import plan_media
from src.vla_manipulation.domain.evaluation.pairs import pair_rows
from src.vla_manipulation.domain.evaluation.study import benchmark
from src.vla_manipulation.infrastructure.storage.study_store import (
    canonical,
    publish,
    unpack,
)


def _development(source: Path):
    plan = (source / "plan.json").read_bytes()
    signature = sha256(plan).hexdigest()
    if source.name != "dev_" + signature[:16]:
        raise ValueError("开发素材必须来自独立开发清单")
    rows = {}
    for case in benchmark(study_config, True):
        row = unpack((source / (case.key + ".zip")).read_bytes(), case.key, signature)
        if row["config"]["case"] != asdict(case):
            raise ValueError("开发回合与清单不一致")
        rows[case.suite] = row
    return signature, rows


def render_media(source: Path, development: bool, *, read_study) -> dict:
    """从完整清单制作关键帧和视频，各文件写入后再发布最终索引。

    Args:
        source: 按清单摘要命名的归档目录。
        development: 只用四套件初态 46，输出到单独的开发目录。
    """
    if development:
        signature, dev = _development(source)
        figures = {f"development_{k}": [v] for k, v in dev.items()}
        videos = {"development_object": dev["libero_object"]}
        selected = {}
    else:
        if not source.name.startswith("controlled_"):
            raise ValueError("正式素材仅接受受控比较目录")
        audit, rows = read_study(source)
        signature = audit["signature"]
        pairs = pair_rows(rows)
        plan = plan_media(pairs, rows)
        options, wording, selected = plan.candidates, plan.wording, plan.selected
        by_key, figures, videos = plan.by_key, plan.figures, plan.videos

    from src.vla_manipulation.infrastructure.reporting.rollout_media import (
        movie,
        stills,
    )

    index = {
        "study": source.name,
        "signature": signature,
        "development": development,
        "selection": selected,
        "figures": [],
        "videos": [],
    }
    folder = paths.output_dir / "figures/media" / source.name
    if not development:
        publish(folder / "candidates.json", canonical(options))
    with TemporaryDirectory() as tmp:
        for category, items, render, suffix in (
            ("figures", figures, stills, ".png"),
            ("videos", videos, movie, ".mp4"),
        ):
            for label, samples in items.items():
                file = Path(tmp) / (label + suffix)
                entry = render(source, samples, file)
                publish(folder / category / file.name, file.read_bytes())
                index[category].append(entry)
        if not development:
            # 两张图对应不同输入，单独保存，避免混入同指令的干预证据。
            diagnostics = folder / "diagnostics"
            plots = []
            if wording["example"]:
                for label, key in zip(
                    ("standard", "paraphrase"), wording["example"], strict=True
                ):
                    file = Path(tmp) / f"{label}.png"
                    plots.append(stills(source, [by_key[key]], file))
                    publish(diagnostics / file.name, file.read_bytes())
            publish(
                diagnostics / "wording.json",
                canonical({"signature": signature, **wording, "figures": plots}),
            )
    publish(folder / "media.json", canonical(index))
    return {
        "study": source.name,
        "figures": len(figures),
        "videos": len(videos),
        "matched_improvement": bool(selected.get("improvement")),
    }
