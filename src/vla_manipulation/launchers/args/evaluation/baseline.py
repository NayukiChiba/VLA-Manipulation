"""SmolVLA 基线参数。"""


def register(subs) -> None:
    """注册SmolVLA 基线命令。"""
    baseline = subs.add_parser("baseline", help="评测 SmolVLA 基线，默认运行完整基准")
    baseline.add_argument(
        "step",
        choices=["plan", "dev", "run"],
        nargs="?",
        default="run",
        help="列出计划、评测开发样本或执行完整基准",
    )
    baseline.add_argument("--limit", type=int, help="本次新增回合上限")
