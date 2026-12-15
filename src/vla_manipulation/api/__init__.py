"""公开训练、推理、统计与复核入口。"""

from src.vla_manipulation.api._wiring import (
    ablate,
    audit,
    benchmark_act,
    figures,
    media,
    prepare_training,
    reproduce,
    study,
    track,
    train,
)
from src.vla_manipulation.infrastructure.datasets.prepare import prepare_data
from src.vla_manipulation.infrastructure.policies.inference import serve
from src.vla_manipulation.infrastructure.policies.language import check_language
from src.vla_manipulation.infrastructure.policies.snapshot import describe_model
from src.vla_manipulation.infrastructure.simulation.baseline import run, verify
from src.vla_manipulation.infrastructure.simulation.schedule import check_schedule
from src.vla_manipulation.infrastructure.simulation.smoke import smoke
from src.vla_manipulation.infrastructure.storage.bundle import export_model
from src.vla_manipulation.infrastructure.storage.checkpoints import check_act

__all__ = [
    "benchmark_act",
    "check_act",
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
