"""批量评测依赖的外部操作。"""

from collections.abc import Iterator
from typing import Protocol

from src.vla_manipulation.domain.evaluation.study import Case


class EpisodeLookup(Protocol):
    """检查指定回合是否已有完整记录。"""

    def __call__(self, case: Case, /) -> bool: ...


class Rollout(Protocol):
    """完成一个回合并保存证据。"""

    def __call__(self, case: Case, /) -> None: ...


class FailureRecorder(Protocol):
    """将执行错误与正常超时分开记录。"""

    def __call__(self, case: Case, error: str, /) -> None: ...


class Dispatcher(Protocol):
    """消费主进程筛出的回合，返回已成功归档的数量。"""

    def __call__(
        self, cases: Iterator[Case], evaluate: Rollout, failure: FailureRecorder, /
    ) -> int: ...


class StudyReader(Protocol):
    """按需获取实验清单及回合，避免同时打开所有视频。"""

    name: str

    def plan(self) -> bytes: ...
    def keys(self) -> set[str]: ...
    def episode(self, key: str, digest: str) -> dict: ...
    def error_count(self) -> int: ...
