"""按固定顺序调度评测，重启时只复用经过复核的样本。"""

from collections.abc import Callable, Iterator

from src.vla_manipulation.application.ports.evaluation import (
    Dispatcher,
    EpisodeLookup,
    FailureRecorder,
    Rollout,
)
from src.vla_manipulation.domain.evaluation.study import Case


def serial(cases: Iterator[Case], evaluate: Rollout, failure: FailureRecorder) -> int:
    """逐一执行待评测回合，记录失败并保留原始异常。"""
    completed = 0
    for case in cases:
        try:
            evaluate(case)
        except (Exception, KeyboardInterrupt) as exc:
            failure(case, type(exc).__name__)
            raise
        completed += 1
    return completed


def execute(
    cases: list[Case],
    existing: EpisodeLookup,
    evaluate: Rollout,
    failure: FailureRecorder,
    limit: int | None = None,
    *,
    dispatch: Dispatcher = serial,
) -> dict:
    """在给定预算内执行未完成的样本，异常单列且不吞掉错误。

    Args:
        cases: 已冻结清单。
        existing: 校验已归档回合，缺失返回 False。
        evaluate: 执行并持久化一个新回合。
        failure: 记录无效尝试。
        limit: 本次新执行回合上限。
        dispatch: 串行执行或向空闲工作进程分配回合。
    """
    if limit is not None and limit < 1:
        raise ValueError("limit 必须为正")
    skipped = 0

    def pending() -> Iterator[Case]:
        nonlocal skipped
        issued = 0
        for case in cases:
            if existing(case):
                skipped += 1
                continue
            # 在提交任务时扣减预算，不等异步回合完成。
            if issued == limit:
                break
            issued += 1
            yield case

    completed = dispatch(pending(), evaluate, failure)
    return {"completed": completed, "resumed": skipped, "total": len(cases)}


def assess(
    cases: list[Case],
    protocol: dict,
    prefix: str,
    limit: int | None,
    *,
    revision: Callable[[], str],
    bind: Callable[[dict, str], tuple[str, EpisodeLookup, Rollout, FailureRecorder]],
    dispatch: Dispatcher = serial,
) -> dict:
    """在创建存储和加载策略前核对评测协议。

    Args:
        cases: 固定顺序的样本。
        protocol: 基准、对照或验证清单。
        prefix: 运行目录类别。
        limit: 本次新增回合上限。
        revision: 提供干净检出的版本。
        bind: 为当前清单绑定归档编号、历史记录、执行和异常记录操作。
        dispatch: 在同一批次预算内执行已筛选的回合。
    """
    if (
        protocol["model"]["device"] != "cuda"
        or protocol["evaluation"]["control_hz"] != 20
    ):
        raise ValueError("正式方案仅支持 CUDA 和 20 Hz 控制")
    if limit is not None and limit < 1:
        raise ValueError("limit 必须为正")
    name, existing, evaluate, failure = bind({**protocol, "commit": revision()}, prefix)
    summary = execute(cases, existing, evaluate, failure, limit, dispatch=dispatch)
    return {"study": name, **summary}
