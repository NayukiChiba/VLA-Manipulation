"""消融评测参数。"""


def register(subs) -> None:
    """注册消融评测命令。"""
    groups = subs.add_parser("ablate", help="比较五组策略").add_subparsers(
        dest="step", required=True
    )
    groups.add_parser("plan", help="离线打印五组配对清单")
    for name, label in (("pilot", "独立开发初态联调"), ("run", "执行正式配对评测")):
        item = groups.add_parser(name, help=label)
        item.add_argument("act_run", help="训练返回的 act_… 编号")
        item.add_argument("--limit", type=int, help="本次新增回合上限")
