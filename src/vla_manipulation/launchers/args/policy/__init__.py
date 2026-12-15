"""策略诊断和推理服务。"""

from src.vla_manipulation.launchers.args.policy import diagnostics, inference


def register(subs) -> None:
    """注册策略诊断和推理服务。"""
    diagnostics.register(subs)
    inference.register(subs)
