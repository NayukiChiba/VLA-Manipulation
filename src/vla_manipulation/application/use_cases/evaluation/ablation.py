"""按预登记计划比较策略或采样验证曲线。"""

from collections.abc import Callable
from dataclasses import asdict

from src.vla_manipulation.application.use_cases.evaluation.plans import (
    ExperimentSettings,
    design,
)


def evaluate_groups(
    settings: ExperimentSettings,
    checkpoint: Callable,
    run_matrix: Callable,
    run: str | None = None,
    development: bool = False,
    limit: int | None = None,
    plan: bool = False,
    curve: bool = False,
) -> dict:
    """执行受控比较；检查点曲线只使用独立开发初态。

    Args:
        settings: 已冻结参数。
        checkpoint: 按训练编号解析权重。
        run_matrix: 执行回合清单。
        run: 已完成的训练标识。
        development: 每套件使用初态 46。
        limit: 本次新回合上限。
        plan: 只打印不依赖训练结果的预登记清单。
        curve: 执行四个 ACT 验证权重的开发控制测试。
    """

    if curve and (not development or limit is not None):
        raise ValueError("检查点曲线仅支持完整开发评测")
    cases, protocol = design(settings, development)
    if curve:
        cases = [c for c in cases if c.group == "act" and c.condition == "standard"]
        protocol["cases"] = [asdict(c) for c in cases]
    if plan:
        return protocol
    if not run:
        raise ValueError("运行前必须指定 --act-run")
    if curve:
        results = []
        period = settings.training["validate_every"]
        for step in range(period, settings.training["steps"] + 1, period):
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
