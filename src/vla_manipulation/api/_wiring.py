"""仅在接口边界绑定配置、运行后端和归档读写。"""

from pathlib import Path

from configs import (
    controlled_config,
    dataset_config,
    evaluation_config,
    language_config,
    language_dev_config,
    model_config,
    paths,
    schedule_config,
    study_config,
    training_config,
)
from src.vla_manipulation.application.use_cases.evaluation.ablation import (
    evaluate_groups,
)
from src.vla_manipulation.application.use_cases.evaluation.audit import inspect_study
from src.vla_manipulation.application.use_cases.evaluation.plans import (
    ExperimentSettings,
    baseline,
)
from src.vla_manipulation.application.use_cases.evaluation.plans import (
    design as build_design,
)
from src.vla_manipulation.application.use_cases.evaluation.study import execute
from src.vla_manipulation.infrastructure.policies.language import make_retriever
from src.vla_manipulation.infrastructure.runtime.runner import clean_revision
from src.vla_manipulation.infrastructure.simulation.rollout import create_rollout
from src.vla_manipulation.infrastructure.storage.checkpoints import checkpoint
from src.vla_manipulation.infrastructure.storage.reader import DirectoryReader
from src.vla_manipulation.infrastructure.storage.studies import StudyArchive

_settings = ExperimentSettings(
    study=study_config,
    controlled=controlled_config,
    dataset=dataset_config,
    evaluation=evaluation_config,
    model=model_config,
    language=language_config,
    language_dev=language_dev_config,
    schedule=schedule_config,
    training=training_config,
)


def design(development: bool = False):
    """为程序化评测和离线核验装配同一受控协议。"""
    return build_design(_settings, development)


def study(
    development: bool = False, limit: int | None = None, plan: bool = False
) -> dict:
    """列出离线清单或使用选定归档后端运行。

    Args:
        development: 仅评估独立开发样本。
        limit: 单次进程新回合预算。
        plan: 仅返回预登记内容，不加载仿真依赖。
    """
    cases, protocol = baseline(_settings, development)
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


def ablate(
    run: str | None = None,
    development: bool = False,
    limit: int | None = None,
    plan: bool = False,
    curve: bool = False,
) -> dict:
    """执行受控比较；检查点曲线只使用独立开发初态。

    Args:
        run: 已完成的训练标识。
        development: 每套件使用初态 46。
        limit: 本次新回合上限。
        plan: 只打印不依赖训练结果的预登记清单。
        curve: 执行四个 ACT 验证权重的开发控制测试。
    """
    return evaluate_groups(
        _settings, checkpoint, run_matrix, run, development, limit, plan, curve
    )


def audit(directory: Path, progress: bool = False) -> dict:
    """逐包核对预登记条件和控制上限，复算全样本统计。

    Args:
        directory: 已下载或挂载的基准、开发或受控实验目录。
        progress: 只给出完成数量，允许有未执行样本。
    """
    return read_study(directory, progress)[0]


def read_study(directory: Path, progress: bool = False) -> tuple[dict, list]:
    """一次只读核验，同时提供与汇总严格对应的回合行。"""
    return inspect_study(_settings, DirectoryReader(directory), progress)
