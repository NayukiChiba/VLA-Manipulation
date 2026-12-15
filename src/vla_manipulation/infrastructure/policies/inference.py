"""将导出包与三种仿真策略绑定，供同进程回放和标准流推理。"""

from collections import deque
from pathlib import Path
from typing import TextIO

from configs import (
    evaluation_config,
    language_config,
    model_config,
    paths,
    schedule_config,
    training_config,
)
from src.vla_manipulation.application.use_cases.policy.control import adapt
from src.vla_manipulation.application.use_cases.policy.service import stream
from src.vla_manipulation.domain.policy.observation import CAMERAS, RGB_SHAPE
from src.vla_manipulation.infrastructure.policies.retrieval import (
    retriever,
    training_texts,
)
from src.vla_manipulation.infrastructure.policies.snapshot import describe_model
from src.vla_manipulation.infrastructure.storage.bundle import verify_bundle


def load_agent(folder: Path, group: str):
    """加载已核对的策略，分离无语言和使用指令的调用。"""
    from src.vla_manipulation.infrastructure.simulation.libero import reseed

    info = verify_bundle(folder)
    if group == "act":
        from src.vla_manipulation.infrastructure.policies.act import load_act

        factory = load_act(folder / info["act"]["file"], training_config, info["stats"])
    elif group in {"smolvla", "combined"}:
        from src.vla_manipulation.infrastructure.policies.smolvla import load_policy

        factory, _ = load_policy(model_config, "cuda")
        if info["smolvla"] != describe_model():
            raise ValueError("基座与导出快照不匹配")
        if group == "combined":
            corpus = training_texts(
                folder / "manifest.json", training_config["dataset_sha256"]
            )
            retrieve = retriever(corpus, language_config)
    else:
        raise ValueError("未知策略")

    def begin(text):
        reseed(evaluation_config["seed"])
        if group == "act":
            return factory()
        if group == "smolvla":
            return factory(text)
        decision = retrieve(text)
        return adapt(factory(decision["instruction"]), schedule_config, deque(maxlen=1))

    return begin


def serve(folder: Path, group: str, source: TextIO, sink: TextIO) -> None:
    """提供只通过标准输入输出传递仿真观测和动作的单客户端服务。

    Args:
        folder: 独立模型包。
        group: act、smolvla 或 combined。
        source: 请求流。
        sink: 响应流。
    """
    import numpy as np

    from src.vla_manipulation.infrastructure.simulation.libero import prepare

    prepare("cuda", evaluation_config["seed"], paths.output_dir / "libero")
    agent = load_agent(folder, group)

    def begin(text):
        infer = agent(text)

        def predict(external, wrist, state):
            return infer(
                {
                    CAMERAS[0]: np.frombuffer(external, dtype=np.uint8)
                    .reshape(RGB_SHAPE)
                    .copy(),
                    CAMERAS[1]: np.frombuffer(wrist, dtype=np.uint8)
                    .reshape(RGB_SHAPE)
                    .copy(),
                    "observation.state": np.asarray(state, dtype=np.float32),
                }
            )

        return predict

    stream(source, sink, begin, group != "act")
