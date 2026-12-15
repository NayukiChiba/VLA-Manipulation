"""数据与模型训练。"""

from src.vla_manipulation.launchers.args.training import act, data


def register(subs) -> None:
    """注册数据与模型训练。"""
    data.register(subs)
    act.register(subs)
