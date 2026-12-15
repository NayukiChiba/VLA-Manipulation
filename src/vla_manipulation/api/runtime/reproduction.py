"""使用冻结的工程版本顺序复现两类正式实验。"""

import json
from hashlib import sha256
from pathlib import Path

from configs import paths, reproduction_config, storage_config, training_config
from src.vla_manipulation.api.evaluation.audit import audit
from src.vla_manipulation.api.evaluation.controlled import checkpoint, design
from src.vla_manipulation.api.evaluation.study import study
from src.vla_manipulation.api.training.data import prepare_data
from src.vla_manipulation.application.use_cases.execution.reproduction import (
    STAGES,
    sequence,
)
from src.vla_manipulation.infrastructure.runtime.runner import (
    checkout,
    exclusive,
    execute_cli,
)
from src.vla_manipulation.infrastructure.storage.study_store import (
    canonical,
    drive_root,
    publish,
)


def _dataset(folder: Path):
    target = paths.output_dir / "dataset"
    target.mkdir(parents=True, exist_ok=True)
    link = folder / "outputs/dataset"
    link.parent.mkdir(exist_ok=True)
    if not link.exists():
        link.symlink_to(target, target_is_directory=True)
    if link.resolve() != target:
        raise ValueError("示范目录指向了其他工作区")


def _training(folder: Path, root: Path) -> dict:
    _dataset(folder)
    try:
        info = prepare_data(check=True)
    except FileNotFoundError:
        execute_cli(folder, "prepare-data")
        info = prepare_data(check=True)
    if info["sha256"] != training_config["dataset_sha256"]:
        raise ValueError("缓存数据摘要不符")
    plan = canonical(
        {"commit": folder.name, "dataset": info, "training": dict(training_config)}
    )
    run = "act_" + sha256(plan).hexdigest()[:16]
    path = root / "training" / run
    if not (path / "plan.json").exists():
        execute_cli(folder, "train", "--until", str(training_config["save_every"]))
    if (path / "plan.json").read_bytes() != plan:
        raise ValueError("训练记录与执行协议不匹配")
    if not (path / "result.json").exists():
        execute_cli(folder, "train", "--resume")
    ref, stats = checkpoint(run)
    if sha256((path / ref["file"]).read_bytes()).hexdigest() != ref["sha256"]:
        raise ValueError("选定训练权重损坏")
    manifest = json.loads(
        (paths.output_dir / "dataset" / info["cache"] / "manifest.json").read_bytes()
    )
    if stats != manifest["stats"]:
        raise ValueError("训练统计不一致")
    return ref


def reproduce(through: str = "controlled", plan: bool = False) -> dict:
    """展示或逐段执行完整实验。

    Args:
        through: 最后执行的阶段，之前的阶段先验证原有记录。
        plan: 只复算清单及输出版本，不访问 Drive 和设备。
    """
    cfg = dict(reproduction_config)
    benchmark = {**study(plan=True), "commit": cfg["benchmark"]}
    if sha256(canonical(benchmark)).hexdigest() != cfg["benchmark_signature"]:
        raise ValueError("当前配置已偏离基准清单")
    if through not in STAGES:
        raise ValueError("未知复现实验终点")
    if plan:
        return {
            "versions": cfg,
            "through": through,
            "benchmark": len(benchmark["cases"]),
            "training": training_config["steps"],
            "curve": 4 * training_config["steps"] // training_config["validate_every"],
            "pilot": len(design(True)[0]),
            "controlled": len(design()[0]),
        }
    root = drive_root() / "outputs"
    repo = paths.config_dir.parent
    lock = Path("/content/vla-manipulation.lock")
    if storage_config["backend"] == "autodl":
        if (
            not repo.is_relative_to(paths.autodl_disk)
            or repo.is_relative_to(root.parent)
            or root.parent.is_relative_to(repo)
        ):
            raise ValueError("请在 AutoDL 数据盘上分开存放仓库与实验归档")
        lock = root.parent / ".reproduce.lock"
    elif not repo.is_relative_to(Path("/content")) or repo.is_relative_to(
        Path("/content/drive")
    ):
        raise ValueError("请从 Colab 临时磁盘上的仓库运行")

    def verify(name, version):
        folder = root / "studies" / name
        result = audit(folder)
        if result["commit"] != version:
            raise ValueError("评测版本与登记不符")
        publish(paths.output_dir / "audits" / (name + ".json"), canonical(result))
        return {
            "study": name,
            "verified": result["verified"],
            "errors": result["errors"],
        }

    def perform(stage, done):
        version = cfg[stage if stage in ("benchmark", "training") else "controlled"]
        folder = checkout(repo, version, paths.output_dir / "reproduction")
        if stage == "benchmark":
            expected = "benchmark_" + cfg["benchmark_signature"][:16]
            path = root / "studies" / expected
            if len(list(path.glob("*.zip"))) < len(benchmark["cases"]):
                if execute_cli(folder, "study") != [expected]:
                    raise ValueError("基准签名已变化")
            result = verify(expected, version)
            if (
                sha256((path / "plan.json").read_bytes()).hexdigest()
                != cfg["benchmark_signature"]
            ):
                raise ValueError("基准摘要不符")
            return result
        if stage == "training":
            return _training(folder, root)
        _dataset(folder)
        run = done["training"]["run"]
        extra = {
            "curve": ["--development", "--curve"],
            "pilot": ["--development"],
            "controlled": [],
        }
        names = execute_cli(folder, "ablate", "--act-run", run, *extra[stage])
        n = (
            training_config["steps"] // training_config["validate_every"]
            if stage == "curve"
            else 1
        )
        if (
            len(set(names)) != n
            or len(names) != n
            or any(not k.startswith(stage + "_") for k in names)
        ):
            raise ValueError("返回的配对清单数量或类型不符")
        results = []
        for name in names:
            data = json.loads((root / "studies" / name / "plan.json").read_bytes())
            if data["act"]["run"] != run or (
                stage != "curve" and data["act"] != done["training"]
            ):
                raise ValueError("配对清单与训练权重不符")
            results.append(verify(name, version))
        return results

    with exclusive(lock):
        return sequence(through, perform)
