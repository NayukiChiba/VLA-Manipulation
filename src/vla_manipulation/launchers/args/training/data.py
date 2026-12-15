"""示范准备与校验参数。"""


def register(subs) -> None:
    """注册示范准备与校验命令。"""
    data = subs.add_parser("data", help="准备与检查示范").add_subparsers(
        dest="step", required=True
    )
    data.add_parser("prepare", help="下载并解码四任务示范")
    data.add_parser("check", help="只读校验轨迹划分和数组")
