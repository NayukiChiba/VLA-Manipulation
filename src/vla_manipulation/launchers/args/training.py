"""示范准备和 ACT 训练、恢复、验证与导出。"""


def register(subs) -> None:
    """每个阶段单独提供帮助和需要的运行编号。"""
    data = subs.add_parser("data", help="准备与检查示范").add_subparsers(
        dest="step", required=True
    )
    data.add_parser("prepare", help="下载并解码四任务示范")
    data.add_parser("check", help="只读校验轨迹划分和数组")
    act = subs.add_parser("act", help="训练和验证无语言 ACT").add_subparsers(
        dest="step", required=True
    )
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
