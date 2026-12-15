"""按模块加载平铺的 YAML，显式拒绝未知实验字段。"""

import os
import re
from pathlib import Path
from types import MappingProxyType
from typing import NamedTuple

import yaml
from dotenv import dotenv_values

# 仅在配置包定位一次仓库。业务模块不依赖自己的文件深度或进程工作目录。
ROOT = Path(__file__).resolve().parent.parent


class Paths(NamedTuple):
    """公开绝对路径。root 固定为当前检出，其他字段与 paths.yaml 一一对应。"""

    root: Path
    platform: str
    platform_file: Path
    config_dir: Path
    env_file: Path
    entry_file: Path
    venv_dir: Path
    egl_file: Path
    snapshots_dir: Path
    output_dir: Path
    runs_dir: Path
    episodes_dir: Path
    archive_dir: Path
    run_lock: Path
    audits_dir: Path
    worktrees_dir: Path
    swanlab_dir: Path
    sdk_dir: Path
    instructions_dir: Path
    chunks_dir: Path
    figures_dir: Path
    media_dir: Path
    dataset_dir: Path
    libero_dir: Path
    assets_dir: Path
    autodl_disk: Path
    autodl_archive: Path
    autodl_hf: Path
    autodl_torch: Path
    autodl_lock: Path
    colab_disk: Path
    colab_mount: Path
    colab_archive: Path
    colab_venv: Path
    colab_lock: Path


def _read(path: Path) -> dict:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{path.name} 必须是映射")
    return data


def load_paths(root: Path = ROOT) -> Paths:
    """合并路径默认值、机器覆盖与进程参数，统一解析仓库相对路径。"""
    root = root.resolve()
    directory = root / "configs"
    defaults = _read(directory / "paths.yaml")
    local = directory / "paths.local.yaml"
    overrides = _read(local) if local.exists() else {}
    profiles = defaults.pop("platforms")
    platform_file = directory / "platform.yaml"
    selection = _read(platform_file)
    if selection.keys() != {"platform"}:
        raise ValueError("platform.yaml 只接受 platform 字段")
    platform = os.environ.get("VLA_PLATFORM", selection["platform"])
    if not isinstance(platform, str) or platform not in ("local", "autodl", "colab"):
        raise ValueError("platform 只支持 local、autodl、colab")
    defaults.update(profiles[platform])
    keys = set(Paths._fields) - {"root", "platform", "platform_file"}
    unknown = (defaults.keys() | overrides.keys()) - keys
    if unknown:
        raise ValueError(f"未知路径字段 {sorted(unknown)}")
    values = {"root": root}

    def resolve(key: str, chain: tuple[str, ...] = ()) -> Path:
        if key in values:
            return values[key]
        if key not in keys or key in chain:
            raise ValueError(f"无效路径引用 {' -> '.join((*chain, key))}")
        raw = overrides.get(key)
        if raw is None:
            raw = defaults.get(key)
        raw = os.environ.get(f"VLA_{key.upper()}", raw)
        if key == "venv_dir":
            raw = os.environ.get("UV_PROJECT_ENVIRONMENT", raw)
        if not isinstance(raw, str) or not raw.strip():
            raise ValueError(f"{key} 需要非空路径")
        match = re.fullmatch(r"\{(\w+)\}(?:/(.*))?", raw)
        if match:
            base = resolve(match[1], (*chain, key))
            path = base / (match[2] or "")
        elif "{" in raw or "}" in raw:
            raise ValueError(f"无效路径引用 {key}")
        else:
            path = root / Path(raw).expanduser()
        # 保留符号链接本身，平台入口需要在写入前识别链接。
        values[key] = Path(os.path.abspath(path))
        return values[key]

    for key in keys:
        resolve(key)
    return Paths(platform=platform, platform_file=platform_file, **values)


def load_config(module: str, paths: Paths) -> MappingProxyType:
    """按实验、dotenv 和进程环境依次覆盖模块默认值，返回只读配置。

    Args:
        module: 模块文件名，不带后缀。
        paths: 已解析的公共路径。
    """
    data = _read(paths.config_dir / f"{module}.yaml")
    env = {**dotenv_values(paths.env_file), **os.environ}
    experiment = env.get("VLA_EXPERIMENT")
    if experiment:
        if not experiment.isidentifier():
            raise ValueError("VLA_EXPERIMENT 必须是实验文件名，不含路径或扩展名")
        sections = _read(paths.config_dir / "experiments" / f"{experiment}.yaml")
        if sections.keys() - {
            "model",
            "evaluation",
            "study",
            "parallel",
            "act_loader",
            "dataset",
            "training",
            "language",
            "language_dev",
            "schedule",
            "controlled",
            "swanlab",
            "reproduction",
        }:
            raise ValueError("实验文件包含未知模块")
        overrides = sections.get(module, {})
        if not isinstance(overrides, dict) or overrides.keys() - data.keys():
            raise ValueError(f"实验覆盖包含未知 {module} 字段")
    else:
        overrides = {}
    for key, default in data.items():
        name = f"VLA_{module}_{key}".upper()
        value = env.get(name, overrides.get(key, default))
        # 并行开关和进程数在 YAML 中必须显式给出布尔值和整数。
        if (
            isinstance(value, str)
            and type(default) in (int, float, dict, list, bool)
            and (name in env or module not in {"parallel", "act_loader"})
        ):
            value = yaml.safe_load(value)
        if type(value) is not type(default):
            raise ValueError(f"{name} 类型与默认值不一致")
        data[key] = value
    if module == "act_loader":
        if data.keys() != {"workers", "candidates", "warmup", "steps"}:
            raise ValueError(
                "act_loader.yaml 需要 workers、candidates、warmup 和 steps"
            )
        counts = data["candidates"]
        if (
            not isinstance(counts, list)
            or not counts
            or any(type(n) is not int or n < 0 for n in [data["workers"], *counts])
            or len(set(counts)) != len(counts)
            or any(type(data[k]) is not int or data[k] < 1 for k in ("warmup", "steps"))
        ):
            raise ValueError("ACT 加载进程数须为非负整数，候选不能重复，测速步数须为正")
    if module == "parallel":
        if data.keys() != {"enabled", "workers"}:
            raise ValueError("parallel.yaml 需要且只接受 enabled 和 workers")
        if type(data["enabled"]) is not bool:
            raise ValueError("parallel.enabled 必须是布尔值 true 或 false")
        if type(data["workers"]) is not int or data["workers"] < 2:
            raise ValueError("parallel.workers 必须是至少为 2 的整数")
    if module == "swanlab" and data["platform"] == "auto":
        data["platform"] = {"local": "Local", "autodl": "AutoDL", "colab": "Colab"}[
            paths.platform
        ]
    return MappingProxyType(data)
