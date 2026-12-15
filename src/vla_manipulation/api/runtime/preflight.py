"""在正式计时前独立准备资产并检查各类模型。"""

from configs import (
    evaluation_config,
    model_config,
    paths,
    storage_config,
    training_config,
)
from src.vla_manipulation.api.evaluation.episode import run
from src.vla_manipulation.api.policies.language import check_language
from src.vla_manipulation.api.policies.model import describe_model
from src.vla_manipulation.api.training.data import prepare_data
from src.vla_manipulation.infrastructure.runtime.preflight import cache_backbone, probe
from src.vla_manipulation.infrastructure.storage.study_store import (
    autodl_root,
    drive_root,
)


def prepare_training() -> dict:
    """核对设备、独立归档、开发回合、数据、语言与视觉骨干缓存。

    Returns:
        可用于实机验收的运行编号、版本、资源摘要和开发文本测试结果。
    """
    if evaluation_config["initial_state"] != 0 or model_config["device"] != "cuda":
        raise ValueError("环境自检只使用 CUDA 与预留初态 0")
    device = probe()
    print("设备与离屏渲染通过", device, flush=True)
    if storage_config["backend"] == "autodl":
        autodl_root(paths.autodl_disk, initialize=True)
    drive_root()
    print("检查 LIBERO、SmolVLA 及视频回读", flush=True)
    check = run("eval", "cuda")
    model = describe_model()
    print("核对四任务示范", flush=True)
    try:
        dataset = prepare_data(check=True)
    except FileNotFoundError:
        prepare_data()
        dataset = prepare_data(check=True)
    if dataset["sha256"] != training_config["dataset_sha256"]:
        raise ValueError("示范清单与训练协议不符")
    language = check_language()
    if language["correct"] != language["positives"] or language["false_replacements"]:
        raise ValueError("开发指令验证失败，请复查 MiniLM 缓存与配置")
    return {
        "device": device,
        "run": check["run_id"],
        "reason": check["reason"],
        "smolvla": model["sha256"],
        "dataset": dataset,
        "language": language,
        "backbone": cache_backbone(training_config["vision_weights"]),
    }
