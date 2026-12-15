"""仅在接口边界绑定配置、运行后端和归档读写。"""

from functools import partial
from hashlib import sha256
from pathlib import Path
from uuid import uuid4

from configs import (
    act_loader_config,
    controlled_config,
    dataset_config,
    evaluation_config,
    language_config,
    language_dev_config,
    model_config,
    parallel_config,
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
from src.vla_manipulation.application.use_cases.evaluation.study import assess, serial
from src.vla_manipulation.application.use_cases.execution.preflight import (
    validate_resources,
)
from src.vla_manipulation.application.use_cases.training.session import train_session
from src.vla_manipulation.infrastructure.datasets.prepare import prepare_data
from src.vla_manipulation.infrastructure.policies.language import (
    check_language,
    make_retriever,
)
from src.vla_manipulation.infrastructure.policies.snapshot import describe_model
from src.vla_manipulation.infrastructure.reporting.figures import render_figures
from src.vla_manipulation.infrastructure.reporting.media import render_media
from src.vla_manipulation.infrastructure.reporting.series import record_series
from src.vla_manipulation.infrastructure.runtime.parallel import parallel
from src.vla_manipulation.infrastructure.runtime.pipeline import run_pipeline
from src.vla_manipulation.infrastructure.runtime.preflight import (
    prepare_backbone,
    probe,
)
from src.vla_manipulation.infrastructure.runtime.runner import clean_revision
from src.vla_manipulation.infrastructure.simulation.baseline import run
from src.vla_manipulation.infrastructure.simulation.rollout import (
    RolloutSession,
    create_rollout,
)
from src.vla_manipulation.infrastructure.storage.checkpoints import checkpoint
from src.vla_manipulation.infrastructure.storage.reader import DirectoryReader
from src.vla_manipulation.infrastructure.storage.studies import StudyArchive
from src.vla_manipulation.infrastructure.storage.study_store import (
    archive_root,
    canonical,
    publish,
)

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
    parallel=parallel_config,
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
    dispatch = serial
    if "parallel" in protocol:
        workers = protocol["parallel"]["workers"]
        dispatch = partial(parallel, workers=workers)
        print(f"parallel workers={workers} limit={limit or 'all'}", flush=True)
    return assess(
        cases,
        protocol,
        prefix,
        limit,
        revision=lambda: clean_revision(paths.root),
        bind=_bind_rollout,
        dispatch=dispatch,
    )


def _bind_rollout(protocol: dict, prefix: str):
    archive = StudyArchive.open(protocol, prefix, paths.runs_dir)
    build = partial(
        create_rollout,
        protocol,
        archive,
        make_retriever,
        paths.libero_dir,
        dict(controlled_config),
        dict(language_dev_config),
        dict(schedule_config),
        dict(training_config),
    )
    return archive.name, archive.existing, RolloutSession(build), archive.failure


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


def benchmark_act() -> dict:
    """在独立目录用相同训练样本比较各组加载进程数，不写入训练断点。"""
    commit = clean_revision(paths.root)
    data = prepare_data(check=True)
    if data["sha256"] != training_config["dataset_sha256"]:
        raise ValueError("训练数据清单摘要不匹配")
    from src.vla_manipulation.infrastructure.training.benchmark import benchmark

    loader = dict(act_loader_config)
    cfg = dict(training_config)
    folder = archive_root() / "benchmarks" / ("act_" + uuid4().hex[:16])
    plan = {"commit": commit, "training": cfg, "dataset": data, "loader": loader}
    publish(folder / "plan.json", canonical(plan))
    print(f"benchmark={folder.name} commit={commit}", flush=True)
    result = benchmark(
        cfg,
        paths.dataset_dir / data["cache"],
        folder,
        loader["candidates"],
        loader["warmup"],
        loader["steps"],
    )
    return {"benchmark": folder.name, **result}


def train(resume: bool = False, until: int | None = None) -> dict:
    """运行到指定步或训练终点，同配置恢复时必须显式指定。

    Args:
        resume: 恢复最后一个完成的检查点。
        until: 本段末尾的绝对步号，默认使用完整预算。
    """

    def execute(protocol, restore, stop):
        from src.vla_manipulation.infrastructure.training.act_training import fit

        key = "act_" + sha256(canonical(protocol)).hexdigest()[:16]
        return fit(
            protocol,
            paths.dataset_dir / protocol["dataset"]["cache"],
            archive_root() / "training" / key,
            restore,
            stop,
            workers=act_loader_config["workers"],
        )

    return train_session(
        dict(training_config),
        resume,
        until,
        dataset=lambda: prepare_data(check=True),
        revision=lambda: clean_revision(paths.root),
        fit=execute,
    )


def prepare_training() -> dict:
    """核对设备、开发回合、数据、语言与视觉骨干权重。

    Returns:
        可用于实机验收的运行编号、版本、资源摘要和开发文本测试结果。
    """

    return validate_resources(
        model_config,
        evaluation_config,
        training_config,
        probe=probe,
        run=run,
        describe_model=describe_model,
        prepare_data=prepare_data,
        check_language=check_language,
        prepare_backbone=prepare_backbone,
    )


def reproduce(through: str = "controlled", plan: bool = False) -> dict:
    """展示或逐段执行完整实验。

    Args:
        through: 最后执行的阶段，之前的阶段先验证原有记录。
        plan: 只复算清单及输出版本，不访问归档和设备。
    """

    return run_pipeline(through, plan, study=study, design=design, audit=audit)


def figures(root: Path, study: str) -> dict:
    """读取已核查的基准与对照数据，绘制统计图和训练曲线。"""
    return render_figures(
        root, study, read_study=read_study, baseline_plan=lambda: baseline(_settings)[1]
    )


def media(source: Path, development: bool = False) -> dict:
    """按开发或正式清单生成视频和关键帧。"""
    return render_media(source, development, read_study=read_study)


def track(kind: str, source: Path, online: bool = False) -> dict:
    """将已验证的实验指标保存到独立的记录目录。"""
    return record_series(kind, source, online, audit=audit)
