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
        cache_dir: 可重建的示范和仿真缓存。
    """

    config_dir: Path
    env_file: Path
    output_dir: Path
    snapshots_dir: Path
    archive_dir: Path
    cache_dir: Path


def _read(path: Path) -> dict:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{path.name} 必须是映射")
    return data


def load_paths() -> Paths:
    """从引导文件解析配置与产物目录。"""
    data = _read(Path(__file__).with_name("paths.yaml"))
    data["archive_dir"] = os.environ.get("VLA_ARCHIVE_DIR", data["archive_dir"])
    return Paths(**{key: (ROOT / value).resolve() for key, value in data.items()})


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
