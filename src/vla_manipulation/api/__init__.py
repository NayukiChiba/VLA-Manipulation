"""公开训练、推理、统计与复核入口。"""

from src.vla_manipulation.api.evaluation.audit import audit
from src.vla_manipulation.api.evaluation.controlled import ablate
from src.vla_manipulation.api.evaluation.episode import run, verify
from src.vla_manipulation.api.evaluation.study import study
from src.vla_manipulation.api.policies.language import check_language
from src.vla_manipulation.api.policies.model import describe_model
from src.vla_manipulation.api.policies.schedule import check_schedule
from src.vla_manipulation.api.policies.service import serve
from src.vla_manipulation.api.policies.smoke import smoke
from src.vla_manipulation.api.reporting.figures import figures
from src.vla_manipulation.api.reporting.media import media
from src.vla_manipulation.api.reporting.review import (
    download_release,
    freeze,
    play,
    review,
)
from src.vla_manipulation.api.reporting.tracking import track
from src.vla_manipulation.api.runtime.colab import archive
from src.vla_manipulation.api.runtime.preflight import prepare_training
from src.vla_manipulation.api.runtime.reproduction import reproduce
from src.vla_manipulation.api.training.act import train
from src.vla_manipulation.api.training.bundle import export_model
from src.vla_manipulation.api.training.data import prepare_data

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
