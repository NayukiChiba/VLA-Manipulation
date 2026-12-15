"""单回合比对和归档参数。"""


def register(subs) -> None:
    """注册单回合比对和归档命令。"""
    verify = subs.add_parser("verify", help="比对两个独立评测回合")
    verify.add_argument("first")
    verify.add_argument("second")
    copy = subs.add_parser("archive", help="在 Colab 与 Drive 项目目录间同步单回合记录")
    copy.add_argument("first")
    copy.add_argument("second")
    copy.add_argument("--restore", action="store_true", help="从 Drive 恢复")
