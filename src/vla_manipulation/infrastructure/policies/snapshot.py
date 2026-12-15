"""提取可复核的模型信息。"""

from pathlib import Path

from configs import model_config
from src.vla_manipulation.infrastructure.policies.model_card import inspect_snapshot


def describe_model() -> dict:
    """只读检查已下载的锁定模型，不运行推理。"""
    from huggingface_hub import hf_hub_download

    cfg = dict(model_config)
    root = Path(
        hf_hub_download(
            cfg["repo"], "config.json", revision=cfg["revision"], local_files_only=True
        )
    ).parent
    return {"model": cfg, **inspect_snapshot(root)}
