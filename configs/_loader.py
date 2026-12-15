"""按模块加载平铺的 YAML，显式拒绝未知实验字段。"""

import os
from pathlib import Path
from types import MappingProxyType
from typing import NamedTuple

import yaml
from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parent.parent


class Paths(NamedTuple):
    """保存仓库根目录下的绝对路径。

    Attributes:
        config_dir: 配置目录。
        env_file: 可选的本地环境文件。
        output_dir: 运行产物根目录。
        snapshots_dir: 逐次配置归档。
        archive_dir: 独立训练和评测归档。
        cache_dir: 可重建的仿真缓存。
        dataset_dir: 已解码的示范缓存。
    """

    config_dir: Path
    env_file: Path
    output_dir: Path
    snapshots_dir: Path
    archive_dir: Path
    cache_dir: Path
    dataset_dir: Path


def _read(path: Path) -> dict:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{path.name} 必须是映射")
    return data


def load_paths(root: Path = ROOT) -> Paths:
    """合并路径默认值、机器覆盖与进程参数，统一解析仓库相对路径。"""
    directory = root / "configs"
    data = _read(directory / "paths.yaml")
    local = directory / "paths.local.yaml"
    if local.exists():
        data.update(_read(local))
    unknown = data.keys() - set(Paths._fields)
    if unknown:
        raise ValueError(f"未知路径字段 {sorted(unknown)}")
    values = {}
    for key in Paths._fields:
        raw = os.environ.get(f"VLA_{key.upper()}", data.get(key))
        if raw is None and key in ("archive_dir", "dataset_dir"):
            continue
        if not isinstance(raw, str) or not raw.strip():
            raise ValueError(f"{key} 需要非空路径")
        values[key] = (root / Path(raw).expanduser()).resolve()
    values.setdefault("archive_dir", values["output_dir"] / "runs")
    values.setdefault("dataset_dir", values["cache_dir"] / "dataset")
    return Paths(**values)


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
        if isinstance(value, str) and type(default) in (int, float, dict, list, bool):
            value = yaml.safe_load(value)
        if type(value) is not type(default):
            raise ValueError(f"{name} 类型与默认值不一致")
        data[key] = value
    return MappingProxyType(data)
