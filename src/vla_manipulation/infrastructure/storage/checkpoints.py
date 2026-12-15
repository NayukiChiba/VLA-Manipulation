"""读取可验证的训练记录和推理候选。"""

import json
from hashlib import sha256

from configs import (
    training_config,
)
from src.vla_manipulation.application.use_cases.training.optimization import (
    choose_checkpoint,
)
from src.vla_manipulation.infrastructure.storage.study_store import archive_root


def checkpoint(run: str, step: int | None = None) -> tuple[dict, dict]:
    """核验训练与验证选择，指定步号只供开发曲线。"""
    if not run or not run.startswith("act_") or not run.isidentifier():
        raise ValueError("请提供已完成的 ACT 训练编号")
    folder = archive_root() / "training" / run
    data = (folder / "plan.json").read_bytes()
    plan = json.loads(data)
    signature = sha256(data).hexdigest()
    summary = json.loads((folder / "result.json").read_bytes())
    if (
        run != "act_" + signature[:16]
        or summary["signature"] != signature
        or plan["training"] != dict(training_config)
        or summary["step"] != training_config["steps"]
        or summary["selected"] != choose_checkpoint(summary["validation"])
    ):
        raise ValueError("ACT 训练清单或选模记录不匹配")
    chosen = summary["selected"]
    if step is not None:
        entries = [entry for entry in summary["validation"] if entry["step"] == step]
        if len(entries) != 1:
            raise ValueError("指定步号没有开发权重")
        chosen = entries[0]
    expected = f"act_{chosen['step']:05d}_{chosen['sha256'][:12]}.safetensors"
    if (
        chosen["file"] != expected
        or not expected.removesuffix(".safetensors").isidentifier()
    ):
        raise ValueError("权重文件名与摘要不一致")
    return {
        "run": run,
        "commit": plan["commit"],
        "signature": signature,
        **chosen,
    }, summary["stats"]


def check_act(run: str) -> dict:
    """核对训练完成条件、验证选模和已选权重的内容摘要。"""
    ref, _ = checkpoint(run)
    path = archive_root() / "training" / run / ref["file"]
    with path.open("rb") as stream:
        from hashlib import file_digest

        if file_digest(stream, "sha256").hexdigest() != ref["sha256"]:
            raise ValueError("选定训练权重损坏")
    return ref
