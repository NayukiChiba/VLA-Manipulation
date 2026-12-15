"""按固定顺序调度评测，重启时只复用经过复核的样本。"""

from collections.abc import Callable

from src.vla_manipulation.application.ports.evaluation import (
    EpisodeLookup,
    FailureRecorder,
    Rollout,
)
from src.vla_manipulation.domain.evaluation.study import Case


def execute(
    cases: list[Case],
    existing: EpisodeLookup,
    evaluate: Rollout,
    failure: FailureRecorder,
    limit: int | None = None,
) -> dict:
    """在给定预算内执行未完成的样本，异常单列且不吞掉错误。

    Args:
        cases: 已冻结清单。
        existing: 校验已归档回合，缺失返回 False。
        evaluate: 执行并持久化一个新回合。
        failure: 记录无效尝试。
        limit: 本次新执行回合上限。
    """
    if limit is not None and limit < 1:
        raise ValueError("limit 必须为正")
    completed = skipped = 0
    for case in cases:
        if existing(case):
            skipped += 1
            continue
        if completed == limit:
            break
        try:
            evaluate(case)
        except (Exception, KeyboardInterrupt) as exc:
            failure(case, type(exc).__name__)
            raise
        completed += 1
    return {"completed": completed, "resumed": skipped, "total": len(cases)}


def assess(
    cases: list[Case],
    protocol: dict,
    prefix: str,
    limit: int | None,
    *,
    revision: Callable[[], str],
    bind: Callable[[dict, str], tuple[str, EpisodeLookup, Rollout, FailureRecorder]],
) -> dict:
    """在创建存储和加载策略前核对评测协议。

    Args:
        cases: 固定顺序的样本。
        protocol: 基准、对照或验证清单。
        prefix: 运行目录类别。
        limit: 本次新增回合上限。
        revision: 提供干净检出的版本。
        bind: 为当前清单绑定归档编号、历史记录、执行和异常记录操作。
    """
    if (
        protocol["model"]["device"] != "cuda"
        or protocol["evaluation"]["control_hz"] != 20
    ):
        raise ValueError("正式方案仅支持 CUDA 和 20 Hz 控制")
    if limit is not None and limit < 1:
        raise ValueError("limit 必须为正")
    name, existing, evaluate, failure = bind({**protocol, "commit": revision()}, prefix)
    return {"study": name, **execute(cases, existing, evaluate, failure, limit)}
