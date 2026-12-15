"""环境检查、单回合与完整复跑参数。"""

from argparse import SUPPRESS


def register(subs) -> None:
    """注册环境检查、单回合与完整复跑命令。"""
    flow = subs.add_parser("reproduce", help="顺序执行并复核冻结实验")
    flow.add_argument(
        "--through",
        choices=["benchmark", "training", "curve", "pilot", "controlled"],
        default="controlled",
    )
    flow.add_argument("--plan", action="store_true", help="只核对版本和实验预算")

    download = subs.add_parser("download", help="准备单卡训练环境、模型与示范")
    # 已有自动化脚本仍可显式传入该参数。
    download.add_argument("--training", action="store_true", help=SUPPRESS)
