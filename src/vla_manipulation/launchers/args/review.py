"""单回合比对参数。"""


def register(subs) -> None:
    """注册单回合比对命令。"""
    verify = subs.add_parser("verify", help="比对两个独立评测回合")
    verify.add_argument("first")
    verify.add_argument("second")
