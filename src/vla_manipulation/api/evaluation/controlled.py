"""冻结受控策略的运行条件，将训练权重与验证选模记录绑定。"""

from dataclasses import asdict

from configs import (
    controlled_config,
    dataset_config,
    evaluation_config,
    language_config,
    language_dev_config,
    model_config,
    schedule_config,
    study_config,
    training_config,
)
from src.vla_manipulation.domain.evaluation.controlled import controlled
from src.vla_manipulation.infrastructure.storage.checkpoints import checkpoint


def design(development: bool = False):
    """生成独立于实际模型加载的条件清单与审查配置。"""
    forbidden = (
        list(dataset_config["instructions"].values()) + language_dev_config["negative"]
    )
    for texts in language_dev_config["positive"].values():
        forbidden.extend(texts)
    cases = controlled(study_config, controlled_config, forbidden, development)
    protocol = {
        "cases": [asdict(c) for c in cases],
        "model": dict(model_config),
        "evaluation": dict(evaluation_config),
        "language": dict(language_config),
        "schedule": dict(schedule_config),
        "controlled": dict(controlled_config),
        "training": dict(training_config),
        "dataset": dict(dataset_config),
    }
    if development:
        protocol["development_text"] = dict(language_dev_config)
    return cases, protocol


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
    from src.vla_manipulation.api.evaluation.study import run_matrix

    if curve and (not development or limit is not None):
        raise ValueError("检查点曲线仅支持完整开发评测")
    cases, protocol = design(development)
    if curve:
        cases = [c for c in cases if c.group == "act" and c.condition == "standard"]
        protocol["cases"] = [asdict(c) for c in cases]
    if plan:
        return protocol
    if not run:
        raise ValueError("运行前必须指定 --act-run")
    if curve:
        results = []
        period = training_config["validate_every"]
        for step in range(period, training_config["steps"] + 1, period):
            ref, stats = checkpoint(run, step)
            results.append(
                run_matrix(
                    cases,
                    {**protocol, "act": ref, "stats": stats},
                    f"curve_{step}",
                    None,
                )
            )
        return {"checkpoints": results}
    ref, stats = checkpoint(run)
    return run_matrix(
        cases,
        {**protocol, "act": ref, "stats": stats},
        "pilot" if development else "controlled",
        limit,
    )
