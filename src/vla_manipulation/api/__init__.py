"""公开训练、推理、统计与复核入口。"""

from ._wiring import run, verify
from .audit import audit
from .bundle import export_model
from .colab import archive
from .controlled import ablate
from .data import prepare_data
from .figures import figures
from .language import check_language
from .media import media
from .model import describe_model
from .preflight import prepare_training
from .reproduction import reproduce
from .review import download_release, freeze, play, review
from .schedule import check_schedule
from .service import serve
from .smoke import smoke
from .study import study
from .tracking import track
from .training import train

__all__ = [
    "download_release",
    "prepare_training",
    "freeze",
    "play",
    "review",
    "figures",
    "media",
    "reproduce",
    "track",
    "smoke",
    "serve",
    "export_model",
    "describe_model",
    "ablate",
    "check_schedule",
    "check_language",
    "train",
    "audit",
    "prepare_data",
    "archive",
    "study",
    "run",
    "verify",
]
