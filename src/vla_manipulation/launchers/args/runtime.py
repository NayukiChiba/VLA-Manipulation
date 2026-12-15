"""环境检查、单回合与完整复跑参数。"""


def register(subs) -> None:
    """注册环境检查、单回合与完整复跑命令。"""
    flow = subs.add_parser("reproduce", help="顺序执行并复核冻结实验")
    flow.add_argument(
        "--through",
        choices=["benchmark", "training", "curve", "pilot", "controlled"],
        default="controlled",
    )
    flow.add_argument("--plan", action="store_true", help="只核对版本和实验预算")

    subs.add_parser("prepare", help="在已安装的 GPU 环境准备模型、示范并自检")
    download = subs.add_parser("download", help="按主机能力安装开发、分析和仿真环境")
    options = download.add_mutually_exclusive_group()
    options.add_argument(
        "--dry-run", action="store_true", help="预览锁定依赖和主机条件，不安装"
    )
    options.add_argument(
        "--deps-only", action="store_true", help="只安装依赖，不下载模型或运行仿真"
    )
    options.add_argument(
        "--training", action="store_true", help="要求 GPU 资源检查通过"
    )
