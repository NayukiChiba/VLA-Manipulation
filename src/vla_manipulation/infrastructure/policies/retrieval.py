"""使用公开 MiniLM 句向量，排除 padding 后平均池化。"""

import json
from hashlib import sha256
from pathlib import Path
from time import perf_counter

from src.vla_manipulation.domain.learning.dataset import check_partition
from src.vla_manipulation.domain.policy.language import select_instruction


def training_texts(file: Path, digest: str) -> list[str]:
    """只从通过摘要检查且有训练轨迹的示范中取得原句。"""
    data = file.read_bytes()
    if sha256(data).hexdigest() != digest:
        raise ValueError("候选库与示范清单不匹配")
    manifest = json.loads(data)
    check_partition(manifest["groups"], manifest["lengths"])
    texts = [g["instruction"] for g in manifest["groups"].values() if g["train"]]
    if len(texts) != len(set(texts)) or len(texts) < 2:
        raise ValueError("候选指令不足或不唯一")
    return sorted(texts)


def retriever(candidates: list[str], cfg: dict):
    """预计算候选向量，返回仅接收自然语言字符串的检索器。

    Args:
        candidates: 训练集指令。
        cfg: 模型修订、长度和阈值。
    """
    import torch
    from huggingface_hub import snapshot_download
    from transformers import AutoModel, AutoTokenizer

    path = snapshot_download(
        cfg["repo"],
        revision=cfg["revision"],
        allow_patterns=[
            "config.json",
            "tokenizer*.json",
            "model.safetensors",
            "special_tokens_map.json",
            "vocab.txt",
        ],
    )
    tokenizer = AutoTokenizer.from_pretrained(path, local_files_only=True)
    model = AutoModel.from_pretrained(path, local_files_only=True).cpu().eval()

    @torch.inference_mode()
    def embed(strings):
        tokens = tokenizer(
            strings,
            padding=True,
            truncation=True,
            max_length=cfg["max_tokens"],
            return_tensors="pt",
        )
        hidden = model(**tokens).last_hidden_state
        mask = tokens["attention_mask"].unsqueeze(-1)
        pooled = (hidden * mask).sum(1) / mask.sum(1).clamp_min(1)
        return torch.nn.functional.normalize(pooled, dim=-1)

    bank = embed(candidates)

    def retrieve(text: str):
        started = perf_counter()
        scores = (bank @ embed([text])[0]).tolist()
        result = select_instruction(text, candidates, scores, cfg)
        result["retrieval_ms"] = (perf_counter() - started) * 1000
        return result

    return retrieve
