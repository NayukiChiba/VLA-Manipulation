"""基线、进度核对与受控比较。"""


def register(subs) -> None:
    """正式与开发样本分别注册，禁止将无编号的预览当作正式运行。"""
    baseline = subs.add_parser("baseline", help="评测 SmolVLA 基线，默认运行完整基准")
    baseline.add_argument(
        "step",
        choices=["plan", "dev", "run"],
        nargs="?",
        default="run",
        help="列出计划、评测开发样本或执行完整基准",
    )
    baseline.add_argument("--limit", type=int, help="本次新增回合上限")
    audit = subs.add_parser("audit", help="独立核查基准或受控评测目录")
    audit.add_argument("directory", help="含 plan.json 的目录")
    audit.add_argument(
        "--progress", action="store_true", help="仅检查进度，允许缺少样本"
    )
    groups = subs.add_parser("ablate", help="比较五组策略").add_subparsers(
        dest="step", required=True
    )
    groups.add_parser("plan", help="离线打印五组配对清单")
    for name, label in (("pilot", "独立开发初态联调"), ("run", "执行正式配对评测")):
        item = groups.add_parser(name, help=label)
        item.add_argument("act_run", help="训练返回的 act_… 编号")
        item.add_argument("--limit", type=int, help="本次新增回合上限")
