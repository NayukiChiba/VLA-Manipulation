"""从指定来源冻结匿名附件，并提供无需训练环境的离线复核入口。"""

import json
import webbrowser
from pathlib import Path

from configs import (
    model_config,
    paths,
    reproduction_config,
    study_config,
    training_config,
)
from src.vla_manipulation.api.evaluation.controlled import design
from src.vla_manipulation.api.training.bundle import verify_bundle
from src.vla_manipulation.application.use_cases.training.optimization import (
    choose_checkpoint,
)
from src.vla_manipulation.domain.evaluation.study import benchmark
from src.vla_manipulation.domain.reporting.report import evaluation
from src.vla_manipulation.domain.reporting.review import recalculate
from src.vla_manipulation.domain.reporting.series import training_points
from src.vla_manipulation.infrastructure.storage.release import (
    CHARTS,
    MOVIES,
    PAIRS,
    TABLES,
    download,
    package,
    verify_files,
)
from src.vla_manipulation.infrastructure.storage.study_store import canonical


def _root():
    return paths.output_dir / "reproduction-v1"


def download_release(file: Path | None = None) -> dict:
    """下载已发布的匿名实验附件，或使用本地 ZIP 和同名摘要。"""
    return {"files": len(download(_root(), file))}


def _validate(records, info, folder, files):
    def read(name):
        return json.loads((records / name).read_bytes())

    index = read("figures.json")
    media = read("media.json")
    if (
        index["act"] != info["act"]
        or info["smolvla"]["model"] != dict(model_config)
        or index["benchmark"] != reproduction_config["benchmark_signature"]
        or media["signature"] != index["controlled"]
        or media["development"]
        or not media["selection"]["improvement"]
    ):
        raise ValueError("复核附件的来源不匹配或缺少同指令改善示例")
    for name, digest in index["files"].items():
        key = (
            name
            if name == "evaluation.md"
            else ("figures/" if name.endswith(".png") else "records/") + name
        )
        if files.get(key) != digest:
            raise ValueError("统计材料摘要不匹配")
    for group in ("figures", "videos"):
        for entry in media[group]:
            if files.get(group + "/" + entry["file"]) != entry["sha256"]:
                raise ValueError("演示材料摘要不匹配")
    val = read("validation.json")
    training_points(
        {
            "step": training_config["steps"],
            "history": read("history.json"),
            "validation": val,
        },
        training_config,
    )
    if any(index["act"][k] != v for k, v in choose_checkpoint(val).items()):
        raise ValueError("ACT 验证选模不一致")
    results = []
    for name, kind, cases, is_pair in (
        ("baseline", "benchmark", benchmark(study_config), False),
        ("paired", "controlled", design()[0], True),
    ):
        rows = [
            json.loads(line)
            for line in (records / (name + ".jsonl")).read_bytes().splitlines()
        ]
        computed = recalculate(rows, cases, index[kind], study_config["seeds"], is_pair)
        table = read(kind + ".json")
        if (
            table["signature"] != index[kind]
            or table["commit"] != reproduction_config[kind]
            or table["verified"] != table["total"]
            or len(rows) != table["verified"]
            or canonical(computed) != canonical(table["metrics"])
        ):
            raise ValueError(f"{kind} 无法复算")
        results.append({**table, "metrics": computed})
    plan = {
        "model": dict(model_config),
        "training": info["training"],
        "act": info["act"],
    }
    if evaluation(*results, plan).encode() != (folder / "evaluation.md").read_bytes():
        raise ValueError("评测清单与复算不一致")
    return {
        "benchmark": results[0]["verified"],
        "controlled": results[1]["verified"],
        "files": len(files),
    }


def review() -> dict:
    """核对所有文件并由公开的动作块延迟和回合记录重算正式成绩。"""
    root = _root()
    files = verify_files(root)
    info = verify_bundle(root / "model")
    return _validate(root / "records", info, root, files)


def play(name: str = "improved_success") -> dict:
    """核验后用本机浏览器打开已保存的双视角演示。"""
    if name not in MOVIES:
        raise ValueError("未登记的视频")
    root = _root()
    verify_files(root)
    path = root / "videos" / (name + ".mp4")
    return {"opened": webbrowser.open(path.as_uri()), "file": str(path)}


def freeze(study: str, model: Path, sources: Path) -> dict:
    """打包指定复核材料并回读复算，不发布附件。

    Args:
        study: 已完整验收的受控清单名。
        model: 交付模型目录。
        sources: 已复核的第三方来源与使用说明。
    """
    if (
        not study.startswith("controlled_")
        or not study.isidentifier()
        or sources.name != "SOURCES.md"
    ):
        raise ValueError("需要完整受控实验编号和 SOURCES.md")
    info = verify_bundle(model)
    charts = paths.output_dir / "figures" / study
    media = paths.output_dir / "media" / study
    items = {"evaluation.md": charts / "evaluation.md", "SOURCES.md": sources.resolve()}
    for name in ("manifest.json", "policy.json", info["act"]["file"]):
        items["model/" + name] = model.resolve() / name
    for name in TABLES:
        items["records/" + name] = (media if name == "media.json" else charts) / name
    for name in CHARTS:
        items[f"figures/{name}.png"] = charts / (name + ".png")
    for name in (*PAIRS, "frames_regression"):
        if (
            name == "frames_regression"
            and not (media / "figures/frames_regression.png").exists()
        ):
            continue
        items[f"figures/{name}.png"] = media / "figures" / (name + ".png")
    for name in MOVIES:
        items[f"videos/{name}.mp4"] = media / "videos" / (name + ".mp4")
    archive = package(items, paths.output_dir / "release" / study)
    download_release(archive)
    return {"file": archive.name, **review()}
