"""从锁定的完整清单生成评测表、统计图和可追溯的机器记录。"""

import json
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

from configs import paths, reproduction_config, training_config
from src.vla_manipulation.application.use_cases.training.optimization import (
    choose_checkpoint,
)
from src.vla_manipulation.domain.reporting.report import episodes, evaluation
from src.vla_manipulation.domain.reporting.review import public_row
from src.vla_manipulation.domain.reporting.series import training_points
from src.vla_manipulation.infrastructure.storage.eval import EVAL_DIR
from src.vla_manipulation.infrastructure.storage.study_store import canonical, publish


def _load_training(folder: Path, protocol: dict):
    plan = (folder / "plan.json").read_bytes()
    signature = sha256(plan).hexdigest()
    record = json.loads(
        (folder / f"step_{training_config['steps']:05d}.json").read_bytes()
    )
    summary = json.loads((folder / "result.json").read_bytes())
    source = json.loads(plan)
    act = protocol["act"]
    if (
        act["signature"] != signature
        or record["signature"] != signature
        or summary["signature"] != signature
        or source["commit"] != act["commit"]
        or source["training"] != dict(training_config)
        or summary["stats"] != protocol["stats"]
        or summary["validation"] != record["validation"]
        or summary["selected"] != choose_checkpoint(record["validation"])
        or any(act[k] != v for k, v in summary["selected"].items())
    ):
        raise ValueError("汇总与实际训练或验证选择不一致")
    training_points(record, training_config)
    return record


def _curve(eval_dir: Path, protocol: dict, record: dict, read_study):
    curve = []
    for ref in record["validation"]:
        matches = []
        for folder in sorted(eval_dir.glob(f"curve_{ref['step']}_*")):
            data = json.loads((folder / "plan.json").read_bytes())
            act = {**protocol["act"], **ref}
            if (
                data["act"] == act
                and data["commit"] == protocol["commit"]
                and data.get("parallel") == protocol.get("parallel")
                and data["stats"] == protocol["stats"]
            ):
                matches.append(folder)
        if len(matches) != 1:
            raise ValueError("每个检查点必须唯一对应一组开发记录")
        result, _ = read_study(matches[0])
        curve.append(
            {
                "step": ref["step"],
                "study": matches[0].name,
                **result["development"]["act_standard"],
            }
        )
    return curve


def render_figures(root: Path, study: str, *, read_study, baseline_plan) -> dict:
    """在归档目录内关联两种正式实验和 ACT 训练，验证完毕才输出。

    Args:
        root: 同时含 eval 和 training 的 outputs 目录。
        study: 完整受控清单的目录名。
    """
    if not study.startswith("controlled_") or not study.isidentifier():
        raise ValueError("需要受控清单名")
    source = root / EVAL_DIR
    controlled = source / study
    paired, rows = read_study(controlled)
    protocol = json.loads((controlled / "plan.json").read_bytes())
    version = paired["commit"]
    if version == reproduction_config["controlled"]:
        signature = reproduction_config["benchmark_signature"]
        training_version = reproduction_config["training"]
    else:
        # 复算时从受控清单取并行度，避免把另一种并行度的时延当作基准。
        baseline = {**baseline_plan(), "commit": version}
        baseline.pop("parallel", None)
        if "parallel" in protocol:
            baseline["parallel"] = protocol["parallel"]
        signature = sha256(canonical(baseline)).hexdigest()
        training_version = version
    base, original = read_study(source / ("benchmark_" + signature[:16]))
    if base["signature"] != signature or protocol["act"]["commit"] != training_version:
        raise ValueError("报告输入的训练与评测版本不匹配")
    if not protocol["act"]["run"].isidentifier():
        raise ValueError("无效的 ACT 训练编号")
    record = _load_training(root / "training" / protocol["act"]["run"], protocol)
    curve = _curve(source, protocol, record, read_study)
    output = paths.figures_dir / study
    assets = {}

    def save(name, data):
        publish(output / name, data)
        assets[name] = sha256(data).hexdigest()

    save("evaluation.md", evaluation(base, paired, protocol).encode())
    save("episodes.csv", episodes(original + rows).encode())
    for name, records, paired_flag in (
        ("baseline", original, False),
        ("paired", rows, True),
    ):
        save(
            name + ".jsonl",
            b"".join(canonical(public_row(r, paired_flag)) + b"\n" for r in records),
        )
    for label, data in (
        ("benchmark", base),
        ("controlled", paired),
        ("curve", curve),
        ("history", record["history"]),
        ("validation", record["validation"]),
    ):
        save(label + ".json", canonical(data))

    from src.vla_manipulation.infrastructure.reporting.charts import (
        ablation_chart,
        benchmark_chart,
        controlled_chart,
        latency_chart,
        training_chart,
    )

    metrics = paired["metrics"]
    with TemporaryDirectory() as tmp:
        for name, draw, args in (
            (
                "training",
                training_chart,
                (
                    record["history"],
                    record["validation"],
                    curve,
                    protocol["act"]["step"],
                ),
            ),
            ("benchmark", benchmark_chart, (base["metrics"],)),
            ("success", controlled_chart, (metrics, "success_rate")),
            ("ablation", ablation_chart, (metrics,)),
            ("latency", latency_chart, (metrics,)),
            ("frequency", controlled_chart, (metrics, "effective_hz")),
        ):
            file = Path(tmp) / (name + ".png")
            draw(*args, file)
            save(file.name, file.read_bytes())
    index = {
        "act": protocol["act"],
        "benchmark": signature,
        "controlled": paired["signature"],
        "curves": [v["study"] for v in curve],
        "files": assets,
    }
    publish(output / "figures.json", canonical(index))
    return index
