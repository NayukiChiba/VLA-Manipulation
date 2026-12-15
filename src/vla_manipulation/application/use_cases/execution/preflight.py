"""按固定顺序验证训练资产，缺少示范时才请求下载。"""

from collections.abc import Callable, Mapping


def validate_resources(
    model_config: Mapping,
    evaluation_config: Mapping,
    training_config: Mapping,
    *,
    probe: Callable,
    run: Callable,
    describe_model: Callable,
    prepare_data: Callable,
    check_language: Callable,
    prepare_backbone: Callable,
) -> dict:
    """依次核验设备、策略、示范、检索器及视觉编码器。"""
    if evaluation_config["initial_state"] != 0 or model_config["device"] != "cuda":
        raise ValueError("环境自检只使用 CUDA 与预留初态 0")
    device = probe()
    print("设备与离屏渲染通过", device, flush=True)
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
        raise ValueError("开发指令验证失败，请复查 MiniLM 权重与配置")
    return {
        "device": device,
        "run": check["run_id"],
        "reason": check["reason"],
        "smolvla": model["sha256"],
        "dataset": dataset,
        "language": language,
        "backbone": prepare_backbone(training_config["vision_weights"]),
    }
