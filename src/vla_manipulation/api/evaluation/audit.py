"""只读复核已完成的研究包，拒绝不完整的总体结论。"""

import json
from dataclasses import asdict
from hashlib import sha256
from pathlib import Path

from configs import (
    controlled_config,
    dataset_config,
    evaluation_config,
    language_dev_config,
    model_config,
    study_config,
    training_config,
)
from src.vla_manipulation.api.evaluation.controlled import design
from src.vla_manipulation.domain.evaluation.controlled import (
    CONDITIONS,
    GROUPS,
    instruction,
)
from src.vla_manipulation.domain.evaluation.metrics import seed_metrics, summarize
from src.vla_manipulation.domain.evaluation.pairs import compare, pair_rows
from src.vla_manipulation.domain.evaluation.study import benchmark
from src.vla_manipulation.infrastructure.storage.study_store import unpack


def _check_case(row: dict, case) -> None:
    config = row["config"]
    expected = instruction(case, row["task"], controlled_config, language_dev_config)
    decision = row["language"]
    scale = controlled_config["lighting_scale"] if case.condition == "lighting" else 1.0
    if (
        not row["physics_sha256"]
        or config["lighting_scale"] != scale
        or decision["input"] != expected
        or len(row["decisions"])
        != (row["chunks"] if case.group in {"adaptive", "combined"} else 0)
    ):
        raise ValueError(f"受控条件或调度记录不符 {case.key}")
    if case.group in {"language", "combined"}:
        accepted = decision["reason"] == "matched"
        if (
            decision["candidate"] not in dataset_config["instructions"].values()
            or decision["retrieval_ms"] <= 0
            or decision["instruction"]
            != (decision["candidate"] if accepted else expected)
        ):
            raise ValueError(f"检索记录不符 {case.key}")
    elif decision["instruction"] != (None if case.group == "act" else expected):
        raise ValueError(f"策略输入不符 {case.key}")


def _matrix(name: str, data: dict):
    development = name.startswith(("pilot_", "curve_"))
    cases, protocol = design(development)
    prefix = "pilot" if development else "controlled"
    act = data["act"]
    if name.startswith("curve_"):
        prefix = f"curve_{act['step']}"
        cases = [c for c in cases if c.group == "act" and c.condition == "standard"]
        protocol["cases"] = [asdict(c) for c in cases]
    if (
        any(data.get(k) != v for k, v in protocol.items())
        or act["step"]
        not in range(
            training_config["validate_every"],
            training_config["steps"] + 1,
            training_config["validate_every"],
        )
        or act["run"] != "act_" + act["signature"][:16]
        or act["file"] != f"act_{act['step']:05d}_{act['sha256'][:12]}.safetensors"
    ):
        raise ValueError("受控实验清单与预登记条件不一致")
    return cases, prefix


def audit(directory: Path, progress: bool = False) -> dict:
    """逐包核对预登记条件和控制上限，复算全样本统计。

    Args:
        directory: 已下载或挂载的基准、开发或受控实验目录。
        progress: 只给出完成数量，允许有未执行样本。
    """
    return read_study(directory, progress)[0]


def read_study(directory: Path, progress: bool = False) -> tuple[dict, list]:
    """一次只读核验，同时提供与汇总严格对应的回合行。"""
    plan = (directory / "plan.json").read_bytes()
    digest = sha256(plan).hexdigest()
    data = json.loads(plan)
    if not directory.name.startswith(("benchmark_", "controlled_", "pilot_", "curve_")):
        raise ValueError("未知实验目录")
    paired = not directory.name.startswith("benchmark_")
    cases, prefix = (
        _matrix(directory.name, data)
        if paired
        else (benchmark(study_config), "benchmark")
    )
    if (
        directory.name != prefix + "_" + digest[:16]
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
            or config["model"] != data["act" if case.group == "act" else "model"]
            or config["evaluation"] != settings
            or not 1 <= row["steps"] <= case.max_steps
            or row["reason"] == "timeout"
            and row["steps"] != case.max_steps
            or not row["initial_sha256"]
            or len(row["state"]) != 8
        ):
            raise ValueError(f"归档条件不符 {key}")
        if paired:
            _check_case(row, case)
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
    if paired:
        pairs = pair_rows(rows)
        status["complete_blocks"] = sum(
            len(b) == len(CONDITIONS) * len(GROUPS) for b in pairs.values()
        )
    if progress:
        return status, rows
    if len(rows) != len(cases):
        raise ValueError(f"仅验证 {len(rows)}/{len(cases)} 条，不能导出总体统计")
    if prefix == "controlled":
        return {**status, "metrics": compare(pairs, study_config["seeds"])}, rows
    if paired:
        return {
            **status,
            "development": {
                f"{g}_{c}": seed_metrics(subset)
                for g in GROUPS
                for c in CONDITIONS
                if (
                    subset := [
                        r
                        for r in rows
                        if (
                            r["config"]["case"]["group"],
                            r["config"]["case"]["condition"],
                        )
                        == (g, c)
                    ]
                )
            },
        }, rows
    return {**status, "metrics": summarize(rows, study_config["seeds"])}, rows
