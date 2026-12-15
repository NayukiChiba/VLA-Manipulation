"""组装评测方案、归档实现和按需加载的推理器。"""

from dataclasses import asdict

from configs import (
    controlled_config,
    evaluation_config,
    language_dev_config,
    model_config,
    paths,
    schedule_config,
    study_config,
    training_config,
)
from src.vla_manipulation.application.use_cases.evaluation.study import execute
from src.vla_manipulation.domain.evaluation.study import benchmark
from src.vla_manipulation.infrastructure.policies.language import make_retriever
from src.vla_manipulation.infrastructure.runtime.runner import clean_revision
from src.vla_manipulation.infrastructure.simulation.rollout import create_rollout
from src.vla_manipulation.infrastructure.storage.studies import StudyArchive


def study(
    development: bool = False, limit: int | None = None, plan: bool = False
) -> dict:
    """列出离线清单或使用选定归档后端运行。

    Args:
        development: 仅评估独立开发样本。
        limit: 单次进程新回合预算。
        plan: 仅返回预登记内容，不加载仿真依赖。
    """
    cases = benchmark(study_config, development)
    protocol = {
        "model": dict(model_config),
        "evaluation": dict(evaluation_config),
        "cases": [asdict(c) for c in cases],
    }
    if plan:
        return protocol
    return run_matrix(cases, protocol, "dev" if development else "benchmark", limit)


def run_matrix(cases: list, protocol: dict, prefix: str, limit: int | None) -> dict:
    """按冻结协议执行基准、配对实验或检查点开发回放。"""
    if model_config["device"] != "cuda" or evaluation_config["control_hz"] != 20:
        raise ValueError("正式方案仅支持 CUDA 和 20 Hz 控制")
    repo = paths.config_dir.parent

    protocol["commit"] = clean_revision(repo)
    archive = StudyArchive.open(protocol, prefix, paths.output_dir / "runs")
    evaluate = create_rollout(
        protocol,
        archive,
        make_retriever,
        paths.cache_dir / "libero",
        controlled_config,
        language_dev_config,
        schedule_config,
        training_config,
    )
    return {
        "study": archive.name,
        **execute(cases, archive.existing, evaluate, archive.failure, limit),
    }
