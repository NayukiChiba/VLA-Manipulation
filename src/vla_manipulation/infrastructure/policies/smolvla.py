"""从同一权重快照装配策略、标准化器和两路相机映射。"""

from functools import partial

import torch
from huggingface_hub import snapshot_download

from src.vla_manipulation.domain.policy.observation import ACTION_DIM, CAMERAS


def load_predictor(settings: dict, device: str, task: str):
    """返回已清空历史的动作块预测函数和动作配置。

    Args:
        settings: 模型和处理器修订。
        device: 已验证的计算设备。
        task: 环境原始语言指令。
    """
    create, details = load_policy(settings, device)
    return create(task), details


def load_policy(settings: dict, device: str):
    """加载一份可顺序复用的权重，返回新回合工厂及动作约定。

    Args:
        settings: 固定的处理器与权重修订。
        device: 目标推理设备。
    """
    from lerobot.configs import PreTrainedConfig
    from lerobot.policies.factory import make_pre_post_processors
    from lerobot.policies.smolvla import SmolVLAPolicy

    path = snapshot_download(
        settings["repo"],
        revision=settings["revision"],
        allow_patterns=["*.json", "*.safetensors"],
        ignore_patterns=["*/*"],
    )
    cfg = PreTrainedConfig.from_pretrained(path, cli_overrides=[f"--device={device}"])
    cfg.vlm_model_name = snapshot_download(
        cfg.vlm_model_name,
        revision=settings["vlm_revision"],
        allow_patterns=["*.json", "*.txt", "*.safetensors"],
        ignore_patterns=["*/*"],
    )
    policy = SmolVLAPolicy.from_pretrained(path, config=cfg, strict=True).eval()
    if device == "cpu":
        policy.float()
    pre, post = make_pre_post_processors(
        cfg,
        pretrained_path=path,
        preprocessor_overrides={
            "device_processor": {"device": device},
            "tokenizer_processor": {"tokenizer_name": str(cfg.vlm_model_name)},
        },
    )

    @torch.inference_mode()
    def predict(obs, *, task):
        batch = {
            key: torch.from_numpy(obs[key]).permute(2, 0, 1).float() / 255
            for key in CAMERAS
        }
        batch["observation.state"] = torch.from_numpy(obs["observation.state"])
        batch["task"] = task
        inputs = pre(batch)
        actions = policy.predict_action_chunk(inputs)
        if (
            actions.shape != (1, cfg.chunk_size, ACTION_DIM)
            or not 0 < cfg.n_action_steps <= cfg.chunk_size
        ):
            raise ValueError(f"动作块与模型配置不匹配 {actions.shape}")
        return post(actions[:, : cfg.n_action_steps]).float().cpu()[0].tolist()

    def begin(task: str):
        policy.reset()
        pre.reset()
        post.reset()
        return partial(predict, task=task)

    return begin, {"chunk_size": cfg.chunk_size, "n_action_steps": cfg.n_action_steps}
