"""ACT 示范、训练与选模参数。"""

from src.vla_manipulation.launchers.args.training import data


def register(subs) -> None:
    """注册 ACT 示范、训练与选模命令。"""
    act = subs.add_parser("act", help="准备示范、训练和验证无语言 ACT").add_subparsers(
        dest="step", required=True
    )
    data.register(act)
    act.add_parser("benchmark", help="比较 ACT 数据加载进程数，独立计时，不保存权重")
    for name, label in (("train", "开始训练"), ("resume", "从最近检查点恢复")):
        item = act.add_parser(name, help=label)
        item.add_argument("--until", type=int, help="绝对更新步，必须对齐保存周期")
    for name, label in (
        ("check", "核验选模与权重摘要"),
        ("curve", "回放四个候选策略"),
        ("save", "保存独立推理模型"),
    ):
        item = act.add_parser(name, help=label)
        item.add_argument("act_run", help="训练返回的 act_… 编号")
        if name == "save":
            item.add_argument("directory", help="推理模型输出目录")
