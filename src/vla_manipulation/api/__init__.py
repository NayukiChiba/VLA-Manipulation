"""公开 M1 环境检查和单回合评测入口。"""

from ._wiring import run, verify
from .audit import audit
from .colab import archive
from .data import prepare_data
from .study import study
from .training import train

__all__ = ["train", "audit", "prepare_data", "archive", "study", "run", "verify"]
