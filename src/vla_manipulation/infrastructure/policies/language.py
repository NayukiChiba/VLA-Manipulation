"""从实测示范清单构造检索器，单独验证开发指令与冲突输入。"""

import subprocess
from hashlib import sha256
from statistics import median

from configs import (
    dataset_config,
    language_config,
    language_dev_config,
    paths,
    training_config,
)
from src.vla_manipulation.infrastructure.policies.retrieval import (
    retriever,
    training_texts,
)
from src.vla_manipulation.infrastructure.storage.study_store import canonical, publish


def make_retriever():
    """加载已锁定的训练指令与编码器。"""
    key = sha256(canonical(dict(dataset_config))).hexdigest()[:16]
    file = paths.cache_dir / "dataset" / key / "manifest.json"
    return retriever(
        training_texts(file, training_config["dataset_sha256"]), language_config
    )


def check_language() -> dict:
    """记录开发文本逐条结果与检索开销，不启动仿真。"""
    retrieve = make_retriever()
    examples = [
        (s, dataset_config["instructions"][suite])
        for suite, strings in language_dev_config["positive"].items()
        for s in strings
    ]
    negatives = language_dev_config["negative"]
    positive = [{**retrieve(s), "expected": expected} for s, expected in examples]
    negative = [retrieve(s) for s in negatives]
    commit = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=paths.config_dir.parent, text=True
    ).strip()
    result = {
        "commit": commit,
        "settings": dict(language_config),
        "manifest": training_config["dataset_sha256"],
        "positives": len(positive),
        "correct": sum(r["instruction"] == r["expected"] for r in positive),
        "negatives": len(negative),
        "false_replacements": sum(r["instruction"] != r["input"] for r in negative),
        "median_ms": median(r["retrieval_ms"] for r in positive + negative),
    }
    data = canonical({**result, "records": positive + negative})
    key = sha256(data).hexdigest()
    publish(paths.output_dir / "runs/diagnostics/instructions" / f"{key}.json", data)
    return {**result, "sha256": key}
