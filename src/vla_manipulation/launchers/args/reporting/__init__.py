"""指标与可视化。"""

from src.vla_manipulation.launchers.args.reporting import media, tracking


def register(subs) -> None:
    """注册指标与可视化。"""
    tracking.register(subs)
    media.register(subs)
