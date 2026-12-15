"""导出独立 ACT 推理包与恢复 VLA 所需的公开引用。"""

import json
from hashlib import sha256
from pathlib import Path

from configs import (
    dataset_config,
    language_config,
    paths,
    schedule_config,
    training_config,
)
from src.vla_manipulation.infrastructure.policies.retrieval import training_texts
from src.vla_manipulation.infrastructure.policies.snapshot import describe_model
from src.vla_manipulation.infrastructure.storage.checkpoints import checkpoint
from src.vla_manipulation.infrastructure.storage.study_store import (
    archive_root,
    canonical,
    publish,
)


def verify_bundle(folder: Path) -> dict:
    """离线校验训练配置、数据、归一化统计及选中的权重，禁止路径跳转。"""
    info = json.loads((folder / "policy.json").read_bytes())
    ref = info["act"]
    name = f"act_{ref['step']:05d}_{ref['sha256'][:12]}.safetensors"
    manifest = folder / "manifest.json"
    training_texts(manifest, training_config["dataset_sha256"])
    data = json.loads(manifest.read_bytes())
    if (
        info["training"] != dict(training_config)
        or info["language"] != dict(language_config)
        or info["schedule"] != dict(schedule_config)
        or info["stats"] != data["stats"]
        or data["settings"] != dict(dataset_config)
        or not name.removesuffix(".safetensors").isidentifier()
        or ref["file"] != name
        or sha256((folder / name).read_bytes()).hexdigest() != ref["sha256"]
    ):
        raise ValueError("权重、归一化统计或运行配置与交付记录不符")
    return info


def export_model(run: str, folder: Path) -> dict:
    """只交付验证选中的 ACT 及处理信息，不拷贝原始示范或优化器。

    Args:
        run: 已完成的 ACT 训练目录名。
        folder: 导出目录，已存在且内容不同的文件拒绝覆盖。
    """
    ref, stats = checkpoint(run)
    weights = (archive_root() / "training" / run / ref["file"]).read_bytes()
    if sha256(weights).hexdigest() != ref["sha256"]:
        raise ValueError("训练权重摘要错误")
    key = sha256(canonical(dict(dataset_config))).hexdigest()[:16]
    file = paths.output_dir / "dataset" / key / "manifest.json"
    training_texts(file, training_config["dataset_sha256"])
    if json.loads(file.read_bytes())["stats"] != stats:
        raise ValueError("训练统计与示范不匹配")
    policy = {
        "act": ref,
        "stats": stats,
        "training": dict(training_config),
        "language": dict(language_config),
        "schedule": dict(schedule_config),
        "smolvla": describe_model(),
    }
    publish(folder / ref["file"], weights)
    publish(folder / "manifest.json", file.read_bytes())
    publish(folder / "policy.json", canonical(policy))
    return verify_bundle(folder)
