"""基线与消融评测。"""

from src.vla_manipulation.launchers.args.evaluation import ablation, audit, baseline


def register(subs) -> None:
    """注册基线与消融评测。"""
    baseline.register(subs)
    audit.register(subs)
    ablation.register(subs)
