"""为训练对照和原始基线生成相同的逐回合协议。"""

from collections.abc import Mapping
from dataclasses import asdict, dataclass

from src.vla_manipulation.domain.evaluation.controlled import controlled
from src.vla_manipulation.domain.evaluation.study import benchmark


@dataclass(frozen=True)
class ExperimentSettings:
    """组装一次运行的参数，计划、执行和复算共用。"""

    study: Mapping
    controlled: Mapping
    dataset: Mapping
    evaluation: Mapping
    model: Mapping
    language: Mapping
    language_dev: Mapping
    schedule: Mapping
    training: Mapping
    parallel: Mapping

    def execution(self) -> dict:
        """串行保留原始签名，并行进程数参与清单摘要和续跑编号。"""
        if not self.parallel["enabled"]:
            return {}
        return {"parallel": dict(self.parallel)}


def baseline(settings: ExperimentSettings, development: bool = False):
    """在加载模型前生成完整基准或独立开发样本。"""
    cases = benchmark(settings.study, development)
    protocol = {
        **settings.execution(),
        "model": dict(settings.model),
        "evaluation": dict(settings.evaluation),
        "cases": [asdict(c) for c in cases],
    }
    return cases, protocol


def design(settings: ExperimentSettings, development: bool = False):
    """生成独立于实际模型加载的条件清单与审查配置。"""
    forbidden = (
        list(settings.dataset["instructions"].values())
        + settings.language_dev["negative"]
    )
    for texts in settings.language_dev["positive"].values():
        forbidden.extend(texts)
    cases = controlled(settings.study, settings.controlled, forbidden, development)
    protocol = {
        **settings.execution(),
        "cases": [asdict(c) for c in cases],
        "model": dict(settings.model),
        "evaluation": dict(settings.evaluation),
        "language": dict(settings.language),
        "schedule": dict(settings.schedule),
        "controlled": dict(settings.controlled),
        "training": dict(settings.training),
        "dataset": dict(settings.dataset),
    }
    if development:
        protocol["development_text"] = dict(settings.language_dev)
    return cases, protocol
