"""公开训练、推理、统计与复核入口。"""

from src.vla_manipulation.api._wiring import run, verify
from src.vla_manipulation.api.audit import audit
from src.vla_manipulation.api.bundle import export_model
from src.vla_manipulation.api.colab import archive
from src.vla_manipulation.api.controlled import ablate
from src.vla_manipulation.api.data import prepare_data
from src.vla_manipulation.api.figures import figures
from src.vla_manipulation.api.language import check_language
from src.vla_manipulation.api.media import media
from src.vla_manipulation.api.model import describe_model
from src.vla_manipulation.api.preflight import prepare_training
from src.vla_manipulation.api.reproduction import reproduce
from src.vla_manipulation.api.review import download_release, freeze, play, review
from src.vla_manipulation.api.schedule import check_schedule
from src.vla_manipulation.api.service import serve
from src.vla_manipulation.api.smoke import smoke
from src.vla_manipulation.api.study import study
from src.vla_manipulation.api.tracking import track
from src.vla_manipulation.api.training import train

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
