"""从基座实际快照复核张量分组、处理器和文件指纹。"""

import json
from collections import Counter
from hashlib import file_digest
from math import prod
from pathlib import Path


def category(key: str) -> str:
    """只接受本项目所锁定 SmolVLA 的参数布局。"""
    for prefix in ("vision_model", "connector", "text_model"):
        if key.startswith(f"model.vlm_with_expert.vlm.model.{prefix}."):
            return prefix
    if key.startswith("model.vlm_with_expert.vlm.lm_head."):
        return "lm_head"
    if key.startswith("model.vlm_with_expert.lm_expert."):
        return "expert"
    if key.startswith("model.state_proj."):
        return "state"
    if key.startswith("model.action_"):
        return "action"
    raise ValueError(f"未知权重分组 {key}")


def inspect_snapshot(root: Path) -> dict:
    """统计磁盘张量元素数，避免把共享权重重复保存的元素当作独立参数。"""
    from safetensors import safe_open

    def read(name):
        return json.loads((root / name).read_bytes())

    cfg = read("config.json")
    pre = read("policy_preprocessor.json")["steps"]
    post = read("policy_postprocessor.json")["steps"]
    token = next(
        v["config"] for v in pre if v["registry_name"] == "tokenizer_processor"
    )
    files = [
        "model.safetensors",
        "config.json",
        "policy_preprocessor.json",
        "policy_postprocessor.json",
    ]
    digests = {}
    stats = {}
    for pipeline, key, length in ((pre, "observation.state", 8), (post, "action", 7)):
        step = next(v for v in pipeline if "state_file" in v)
        name = step["state_file"]
        if (
            Path(name).name != name
            or step["config"]["norm_map"] != cfg["normalization_mapping"]
        ):
            raise ValueError("处理器不匹配")
        files.append(name)
        with safe_open(root / name, framework="numpy") as data:
            for stat in ("mean", "std"):
                field = f"{key}.{stat}"
                values = data.get_tensor(field).reshape(-1)
                if len(values) != length or (stat == "std" and min(values) <= 0):
                    raise ValueError(f"统计量不匹配 {field}")
                stats[field] = values.tolist()
    counts = Counter()
    with safe_open(root / files[0], framework="numpy") as data:
        for key in data.keys():
            counts[category(key)] += prod(data.get_slice(key).get_shape())
    for name in files:
        with (root / name).open("rb") as f:
            digests[name] = file_digest(f, "sha256").hexdigest()
    return {
        "sha256": digests,
        "serialized_elements": dict(counts),
        "stats": stats,
        "tokenizer": token,
        "policy": {
            k: cfg[k]
            for k in (
                "normalization_mapping",
                "num_steps",
                "num_vlm_layers",
                "chunk_size",
                "n_action_steps",
            )
        },
    }
