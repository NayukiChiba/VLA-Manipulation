"""示范准备和训练参数。"""


def register(subs) -> None:
    """注册示范准备和训练命令。"""
    data = subs.add_parser("prepare-data", help="读取四任务示范并锁定训练划分")
    data.add_argument("--check", action="store_true", help="只校验本地示范缓存")
    train = subs.add_parser("train", help="训练共享无语言 ACT")
    train.add_argument("--until", type=int, help="截止到指定绝对更新步")
    train.add_argument("--resume", action="store_true", help="从最后一次完整保存继续")
