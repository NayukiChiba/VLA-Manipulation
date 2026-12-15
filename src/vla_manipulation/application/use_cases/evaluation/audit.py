"""只读复核已完成的研究包，拒绝不完整的总体结论。"""

import json
from dataclasses import asdict
from hashlib import sha256

from src.vla_manipulation.application.ports.evaluation import StudyReader
from src.vla_manipulation.application.use_cases.evaluation.plans import (
    ExperimentSettings,
    design,
)
from src.vla_manipulation.domain.evaluation.controlled import (
    CONDITIONS,
    GROUPS,
    instruction,
)
from src.vla_manipulation.domain.evaluation.metrics import seed_metrics, summarize
from src.vla_manipulation.domain.evaluation.pairs import compare, pair_rows
from src.vla_manipulation.domain.evaluation.study import benchmark


def _check_case(settings: ExperimentSettings, row: dict, case) -> None:
    config = row["config"]
    expected = instruction(
        case, row["task"], settings.controlled, settings.language_dev
    )
    decision = row["language"]
    scale = (
        settings.controlled["lighting_scale"] if case.condition == "lighting" else 1.0
    )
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
            decision["candidate"] not in settings.dataset["instructions"].values()
            or decision["retrieval_ms"] <= 0
            or decision["instruction"]
            != (decision["candidate"] if accepted else expected)
        ):
            raise ValueError(f"检索记录不符 {case.key}")
    elif decision["instruction"] != (None if case.group == "act" else expected):
        raise ValueError(f"策略输入不符 {case.key}")


def _matrix(settings: ExperimentSettings, name: str, data: dict):
    development = name.startswith(("pilot_", "curve_"))
    cases, protocol = design(settings, development)
    # 核验使用归档的并行度，不能要求复核机启用同样多的进程。
    protocol.pop("parallel", None)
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
            settings.training["validate_every"],
            settings.training["steps"] + 1,
            settings.training["validate_every"],
        )
        or act["run"] != "act_" + act["signature"][:16]
        or act["file"] != f"act_{act['step']:05d}_{act['sha256'][:12]}.safetensors"
    ):
        raise ValueError("受控实验清单与预登记条件不一致")
    return cases, prefix


def inspect_study(
    settings: ExperimentSettings, directory: StudyReader, progress: bool = False
) -> tuple[dict, list]:
    """一次只读核验，同时提供与汇总严格对应的回合行。"""
    plan = directory.plan()
    digest = sha256(plan).hexdigest()
    data = json.loads(plan)
    parallel = data.get("parallel")
    if "parallel" in data and (
        not isinstance(parallel, dict)
        or parallel.keys() != {"enabled", "workers"}
        or parallel["enabled"] is not True
        or type(parallel["workers"]) is not int
        or parallel["workers"] < 2
    ):
        raise ValueError("清单中的并行设置无效")
    if not directory.name.startswith(("benchmark_", "controlled_", "pilot_", "curve_")):
        raise ValueError("未知实验目录")
    paired = not directory.name.startswith("benchmark_")
    cases, prefix = (
        _matrix(settings, directory.name, data)
        if paired
        else (benchmark(settings.study), "benchmark")
    )
    if (
        directory.name != prefix + "_" + digest[:16]
        or data["cases"] != [asdict(c) for c in cases]
        or data["model"] != dict(settings.model)
        or data["evaluation"] != dict(settings.evaluation)
    ):
        raise ValueError("目录、清单或模型与已登记配置不一致")
    expected = {c.key: c for c in cases}
    available = directory.keys()
    if available - expected.keys():
        raise ValueError("清单外归档")
    rows = []
    for key in sorted(available):
        case = expected[key]
        row = directory.episode(key, digest)
        config = row["config"]
        effective = dict(data["evaluation"])
        effective.update({k: v for k, v in asdict(case).items() if k in effective})
        if (
            config["commit"] != data["commit"]
            or config.get("parallel") != parallel
            or config["case"] != asdict(case)
            or config["model"] != data["act" if case.group == "act" else "model"]
            or config["evaluation"] != effective
            or not 1 <= row["steps"] <= case.max_steps
            or row["reason"] == "timeout"
            and row["steps"] != case.max_steps
            or not row["initial_sha256"]
            or len(row["state"]) != 8
        ):
            raise ValueError(f"归档条件不符 {key}")
        if paired:
            _check_case(settings, row, case)
        seed_metrics([row])
        rows.append(row)
    status = {
        "signature": digest,
        **({"parallel": parallel} if parallel else {}),
        "commit": data["commit"],
        "verified": len(rows),
        "total": len(cases),
        "errors": directory.error_count(),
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
        return {**status, "metrics": compare(pairs, settings.study["seeds"])}, rows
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
    return {**status, "metrics": summarize(rows, settings.study["seeds"])}, rows
