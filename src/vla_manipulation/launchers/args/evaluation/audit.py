"""评测记录核验参数。"""


def register(subs) -> None:
    """注册评测记录核验命令。"""
    audit = subs.add_parser("audit", help="独立核查基准或受控评测目录")
    audit.add_argument("directory", help="含 plan.json 的目录")
    audit.add_argument(
        "--progress", action="store_true", help="仅检查进度，允许缺少样本"
    )
