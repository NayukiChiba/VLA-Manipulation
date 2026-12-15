"""校验原始证据，再将其数值视图送入独立项目。"""

import json
from hashlib import sha256
from pathlib import Path

from configs import (
    language_config,
    paths,
    study_config,
    swanlab_config,
    training_config,
)
from src.vla_manipulation.api.evaluation.audit import audit
from src.vla_manipulation.domain.reporting.series import (
    evaluation_points,
    numeric,
    training_points,
)
from src.vla_manipulation.infrastructure.reporting.tracking import sync_series
from src.vla_manipulation.infrastructure.storage.study_store import canonical, publish


def series(kind: str, source: Path) -> tuple[str, list]:
    """从指定数据源重建可追溯的数字序列，禁止从半成品获取成绩。"""
    if kind == "language":
        raw = source.read_bytes()
        digest = sha256(raw).hexdigest()
        data = json.loads(raw)
        if (
            source.stem != digest
            or data["settings"] != dict(language_config)
            or data["manifest"] != training_config["dataset_sha256"]
            or len(data["records"]) != data["positives"] + data["negatives"]
        ):
            raise ValueError("开发记录与配置不匹配")
        keys = ("positives", "correct", "negatives", "false_replacements", "median_ms")
        return digest, [(1, numeric(data, keys, "development"))]
    if kind == "training":
        plan = (source / "plan.json").read_bytes()
        raw = (source / f"step_{training_config['steps']:05d}.json").read_bytes()
        record = json.loads(raw)
        if (
            record["signature"] != sha256(plan).hexdigest()
            or json.loads(plan)["training"] != dict(training_config)
            or source.name != "act_" + record["signature"][:16]
        ):
            raise ValueError("训练记录不匹配")
        return sha256(raw).hexdigest(), training_points(record, training_config)
    if kind in ("benchmark", "controlled") and source.name.startswith(kind + "_"):
        data = audit(source)
        return sha256(canonical(data)).hexdigest(), evaluation_points(
            data, study_config["seeds"], kind == "controlled"
        )
    raise ValueError("不支持该记录来源")


def track(kind: str, source: Path, online: bool = False) -> dict:
    """先保存可复算标量，再记录实验。

    Args:
        kind: 开发语言记录、训练、完整基准或受控比较。
        source: 证据文件或目录。
        online: 显式要求上传到独立项目。
    """
    digest, points = series(kind, source)
    settings = dict(swanlab_config)
    if online:
        settings["mode"] = "online"
    if settings["mode"] not in ("offline", "online"):
        raise ValueError("无效的记录模式")
    directory = paths.output_dir / "runs/tracking" / f"{kind}_{digest}"
    publish(directory / "series.json", canonical(points))
    receipt = directory / (settings["mode"] + ".json")
    if receipt.exists():
        return json.loads(receipt.read_bytes())
    result = sync_series(
        kind, digest, points, settings, paths.env_file, directory / "swanlab"
    )
    publish(receipt, canonical(result))
    return result
