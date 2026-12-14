"""公开 M1 环境检查和单回合评测入口。"""

from ._wiring import run, verify
from .colab import archive
from .study import study

__all__ = ["archive", "study", "run", "verify"]
