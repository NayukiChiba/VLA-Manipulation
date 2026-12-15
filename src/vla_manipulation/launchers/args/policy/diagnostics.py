"""指令与调度检查参数。"""


def register(subs) -> None:
    """注册指令与调度检查命令。"""
    subs.add_parser("check-language", help="核验开发改写和冲突回退")
    check = subs.add_parser("check-schedule", help="使用开发记录诊断动作调度")
    check.add_argument("directory", help="开发清单目录")
