"""公开训练、推理、统计与复核入口。"""

from src.vla_manipulation.api.evaluation.audit import audit
from src.vla_manipulation.api.evaluation.controlled import ablate
from src.vla_manipulation.api.evaluation.study import study
from src.vla_manipulation.api.reporting.figures import figures
from src.vla_manipulation.api.reporting.media import media
from src.vla_manipulation.api.reporting.tracking import track
from src.vla_manipulation.api.runtime.preflight import prepare_training
from src.vla_manipulation.api.runtime.reproduction import reproduce
from src.vla_manipulation.api.training.act import train
from src.vla_manipulation.infrastructure.datasets.cache import prepare_data
from src.vla_manipulation.infrastructure.policies.inference import serve
from src.vla_manipulation.infrastructure.policies.language import check_language
from src.vla_manipulation.infrastructure.policies.snapshot import describe_model
from src.vla_manipulation.infrastructure.simulation.baseline import run, verify
from src.vla_manipulation.infrastructure.simulation.schedule import check_schedule
from src.vla_manipulation.infrastructure.simulation.smoke import smoke
from src.vla_manipulation.infrastructure.storage.bundle import export_model

__all__ = [
    "prepare_training",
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
    "study",
    "run",
    "verify",
]
