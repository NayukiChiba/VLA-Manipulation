"""绑定本地检出、进程和断点，执行并核验各阶段输出。"""

import json
import os
from collections.abc import Callable
from hashlib import sha256
from pathlib import Path

from configs import paths, reproduction_config, training_config
from src.vla_manipulation.application.use_cases.execution.reproduction import (
    STAGES,
    sequence,
)
from src.vla_manipulation.infrastructure.datasets.prepare import prepare_data
from src.vla_manipulation.infrastructure.runtime.runner import (
    checkout,
    clean_revision,
    current_revision,
    exclusive,
    execute_cli,
)
from src.vla_manipulation.infrastructure.storage.checkpoints import checkpoint
from src.vla_manipulation.infrastructure.storage.eval import EVAL_DIR
from src.vla_manipulation.infrastructure.storage.study_store import (
    archive_root,
    canonical,
    publish,
)


def _dataset(folder: Path):
    if folder == paths.root:
        return
    target = paths.dataset_dir
    target.mkdir(parents=True, exist_ok=True)
    link = folder / "outputs/dataset"
    link.parent.mkdir(exist_ok=True)
    if not link.exists():
        link.symlink_to(target, target_is_directory=True)
    if link.resolve() != target:
        raise ValueError("示范目录指向了其他工作区")


def _training(folder: Path, root: Path, version: str) -> dict:
    pinned = folder != paths.root
    _dataset(folder)
    try:
        info = prepare_data(check=True)
    except FileNotFoundError:
        execute_cli(
            folder,
            *(["prepare-data"] if pinned else ["act", "data", "prepare"]),
            revision=version,
        )
        info = prepare_data(check=True)
    if info["sha256"] != training_config["dataset_sha256"]:
        raise ValueError("示范数据摘要不符")
    plan = canonical(
        {"commit": version, "dataset": info, "training": dict(training_config)}
    )
    run = "act_" + sha256(plan).hexdigest()[:16]
    path = root / "training" / run
    if not (path / "plan.json").exists():
        execute_cli(
            folder,
            *(["train"] if pinned else ["act", "train"]),
            "--until",
            str(training_config["save_every"]),
            revision=version,
        )
    if (path / "plan.json").read_bytes() != plan:
        raise ValueError("训练记录与执行协议不匹配")
    if not (path / "result.json").exists():
        execute_cli(
            folder,
            *(["train", "--resume"] if pinned else ["act", "resume"]),
            revision=version,
        )
    ref, stats = checkpoint(run)
    if sha256((path / ref["file"]).read_bytes()).hexdigest() != ref["sha256"]:
        raise ValueError("选定训练权重损坏")
    manifest = json.loads(
        (paths.dataset_dir / info["cache"] / "manifest.json").read_bytes()
    )
    if stats != manifest["stats"]:
        raise ValueError("训练统计不一致")
    return ref


def run_pipeline(
    through: str, plan: bool, *, study: Callable, design: Callable, audit: Callable
) -> dict:
    """展示或逐段执行完整实验。

    Args:
        through: 最后执行的阶段，之前的阶段先验证原有记录。
        plan: 只复算清单及输出版本，不访问归档和设备。
    """
    repo = paths.root
    pinned = bool(os.environ.get("VLA_STORAGE_BACKEND"))
    cfg = dict(reproduction_config)
    if not pinned:
        version = current_revision(repo) if plan else clean_revision(repo)
        cfg = {key: version for key in ("benchmark", "training", "controlled")}
    benchmark = {**study(plan=True), "commit": cfg["benchmark"]}
    if pinned and "parallel" in benchmark:
        raise ValueError("冻结版本只支持串行复跑，请关闭并行或在新版本中独立评测")
    signature = sha256(canonical(benchmark)).hexdigest()
    if pinned and signature != cfg["benchmark_signature"]:
        raise ValueError("当前配置已偏离基准清单")
    cfg["benchmark_signature"] = signature
    if through not in STAGES:
        raise ValueError("未知复现实验终点")
    if plan:
        return {
            "versions": cfg,
            **({"parallel": benchmark["parallel"]} if "parallel" in benchmark else {}),
            "through": through,
            "benchmark": len(benchmark["cases"]),
            "training": training_config["steps"],
            "curve": 4 * training_config["steps"] // training_config["validate_every"],
            "pilot": len(design(True)[0]),
            "controlled": len(design()[0]),
        }
    root = archive_root()
    root.mkdir(parents=True, exist_ok=True)
    lock = paths.run_lock

    def batch_dir(name):
        # 只有显式检出冻结版 CLI 时，子进程才会用当时的归档格式。
        if pinned:
            legacy = root / "studies" / name
            if legacy.is_dir():
                return legacy
        return root / EVAL_DIR / name

    def verify(name, version):
        folder = batch_dir(name)
        result = audit(folder)
        if result["commit"] != version:
            raise ValueError("评测版本与登记不符")
        publish(paths.audits_dir / (name + ".json"), canonical(result))
        return {
            "study": name,
            "verified": result["verified"],
            "errors": result["errors"],
        }

    def perform(stage, done):
        version = cfg[stage if stage in ("benchmark", "training") else "controlled"]
        folder = checkout(repo, version, paths.worktrees_dir) if pinned else repo
        if stage == "benchmark":
            expected = "benchmark_" + cfg["benchmark_signature"][:16]
            path = batch_dir(expected)
            if len(list(path.glob("*.zip"))) < len(benchmark["cases"]):
                if execute_cli(
                    folder,
                    *(["study"] if pinned else ["baseline", "run"]),
                    revision=version,
                ) != [expected]:
                    raise ValueError("基准签名已变化")
            path = batch_dir(expected)
            result = verify(expected, version)
            if (
                sha256((path / "plan.json").read_bytes()).hexdigest()
                != cfg["benchmark_signature"]
            ):
                raise ValueError("基准摘要不符")
            return result
        if stage == "training":
            return _training(folder, root, version)
        _dataset(folder)
        run = done["training"]["run"]
        extra = {
            "curve": ["--development", "--curve"],
            "pilot": ["--development"],
            "controlled": [],
        }
        command = (
            ["ablate", "--act-run", run, *extra[stage]]
            if pinned
            else {
                "curve": ["act", "curve", run],
                "pilot": ["ablate", "pilot", run],
                "controlled": ["ablate", "run", run],
            }[stage]
        )
        names = execute_cli(folder, *command, revision=version)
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
            data = json.loads((batch_dir(name) / "plan.json").read_bytes())
            if data.get("parallel") != benchmark.get("parallel"):
                raise ValueError("评测阶段的并行设置与基准不一致")
            if data["act"]["run"] != run or (
                stage != "curve" and data["act"] != done["training"]
            ):
                raise ValueError("配对清单与训练权重不符")
            results.append(verify(name, version))
        return results

    with exclusive(lock):
        return sequence(through, perform)
