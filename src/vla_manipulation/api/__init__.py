"""公开 M1 环境检查和单回合评测入口。"""

from ._wiring import run, verify
from .study import study

__all__ = ["study", "run", "verify"]
