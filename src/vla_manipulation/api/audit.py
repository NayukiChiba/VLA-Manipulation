"""只读复核已完成的研究包，拒绝不完整的总体结论。"""

import json
from dataclasses import asdict
from hashlib import sha256
from pathlib import Path

from configs import evaluation_config, model_config, study_config

from ..domain.metrics import seed_metrics, summarize
from ..domain.study import benchmark
from ..infrastructure.study_store import unpack


def audit(directory: Path, progress: bool = False) -> dict:
    """逐包核对预登记条件和控制上限，复算全样本统计。

    Args:
        directory: 已下载或挂载的完整基准目录。
        progress: 只给出完成数量，允许有未执行样本。
    """
    plan = (directory / "plan.json").read_bytes()
    digest = sha256(plan).hexdigest()
    data = json.loads(plan)
    cases = benchmark(study_config)
    if (
        directory.name != "benchmark_" + digest[:16]
        or data["cases"] != [asdict(c) for c in cases]
        or data["model"] != dict(model_config)
        or data["evaluation"] != dict(evaluation_config)
    ):
        raise ValueError("目录、清单或模型与已登记配置不一致")
    expected = {c.key: c for c in cases}
    available = {f.stem: f for f in directory.glob("*.zip")}
    if available.keys() - expected.keys():
        raise ValueError("清单外归档")
    rows = []
    for key, file in sorted(available.items()):
        case = expected[key]
        row = unpack(file.read_bytes(), key, digest)
        config = row["config"]
        settings = dict(data["evaluation"])
        settings.update({k: v for k, v in asdict(case).items() if k in settings})
        if (
            config["commit"] != data["commit"]
            or config["case"] != asdict(case)
            or config["model"] != data["model"]
            or config["evaluation"] != settings
            or not 1 <= row["steps"] <= case.max_steps
            or row["reason"] == "timeout"
            and row["steps"] != case.max_steps
            or not row["initial_sha256"]
            or len(row["state"]) != 8
        ):
            raise ValueError(f"归档条件不符 {key}")
        seed_metrics([row])
        rows.append(row)
    status = {
        "signature": digest,
        "commit": data["commit"],
        "verified": len(rows),
        "total": len(cases),
        "errors": len(list((directory / "errors").glob("*.json"))),
        "next": next((key for key in expected if key not in available), None),
    }
    if progress:
        return status
    if len(rows) != len(cases):
        raise ValueError(f"仅验证 {len(rows)}/{len(cases)} 条，不能导出总体统计")
    return {**status, "metrics": summarize(rows, study_config["seeds"])}
