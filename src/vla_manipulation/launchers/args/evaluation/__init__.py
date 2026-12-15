"""基线与消融评测。"""

from src.vla_manipulation.launchers.args.evaluation import ablation, baseline


def register(subs) -> None:
    """注册基线与消融评测。"""
    baseline.register(subs)
    ablation.register(subs)
