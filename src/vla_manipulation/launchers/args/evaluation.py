"""基准评测、进度核对和消融参数。"""


def register(subs) -> None:
    """注册基准评测、进度核对和消融命令。"""
    batch = subs.add_parser("study", help="按冻结清单评测，按样本校验续跑")
    batch.add_argument("--development", action="store_true", help="仅执行开发样本")
    batch.add_argument("--limit", type=int, help="本次新增回合上限")
    batch.add_argument("--plan", action="store_true", help="只打印清单")
    audit = subs.add_parser("audit", help="按冻结基准清单独立复核结果")
    audit.add_argument("directory", help="包含 plan.json 的基准目录")
    audit.add_argument(
        "--progress", action="store_true", help="只核对完成情况，允许部分样本"
    )
    ablate = subs.add_parser("ablate", help="按登记条件执行五组配对比较")
    ablate.add_argument("--act-run", help="已完成的共享策略训练编号")
    ablate.add_argument("--development", action="store_true", help="仅使用独立开发初态")
    ablate.add_argument("--plan", action="store_true", help="仅显示清单")
    ablate.add_argument("--limit", type=int, help="本次新增回合上限")
    ablate.add_argument(
        "--curve", action="store_true", help="生成检查点开发成功率曲线的数据"
    )
