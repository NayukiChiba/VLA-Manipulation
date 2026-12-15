"""训练用例所需的优化后端与持久化接口。"""

from typing import Protocol


class TrainingBackend(Protocol):
    """按冻结协议在指定更新步停止，返回归档信息。"""

    def __call__(self, protocol: dict, resume: bool, stop: int, /) -> dict: ...


class TrainingStep(Protocol):
    """用已绑定的状态完成一次更新、验证或保存。"""

    def __call__(self, step: int, /) -> None: ...
