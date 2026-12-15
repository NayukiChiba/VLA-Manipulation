"""SmolVLA 的模型、单回合和批量评测参数。"""


def register(subs) -> None:
    """注册独立的 SmolVLA 基线子命令。"""
    group = subs.add_parser("baseline", help="SmolVLA 基线").add_subparsers(
        dest="step", required=True
    )
    group.add_parser("describe", help="核对本地权重与处理器")
    for name, label in (("setup", "检查双视角首帧"), ("eval", "执行一个预留回合")):
        item = group.add_parser(name, help=label)
        item.add_argument("--device", choices=["cuda", "cpu"], help="覆盖设备设置")
    verify = group.add_parser("verify", help="比对两次独立评测")
    verify.add_argument("first")
    verify.add_argument("second")
    group.add_parser("plan", help="查看四套件基准清单")
    for name, label in (
        ("dev", "运行四个独立开发样本"),
        ("run", "执行完整基准或接续未完成的回合"),
    ):
        item = group.add_parser(name, help=label)
        item.add_argument("--limit", type=int, help="本次新增回合上限")
