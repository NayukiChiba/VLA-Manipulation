"""ACT 训练示范的准备与校验参数。"""


def register(act) -> None:
    """在 ACT 下注册示范准备与校验命令。"""
    data = act.add_parser("data", help="准备与检查训练示范").add_subparsers(
        dest="data_step", required=True
    )
    data.add_parser("prepare", help="下载并解码四任务示范")
    data.add_parser("check", help="只读校验轨迹划分和数组")
