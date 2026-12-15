"""安装与完整复跑参数。"""


def register_download(subs) -> None:
    """注册依赖安装和训练资源准备选项。"""
    download = subs.add_parser("download", help="安装依赖，在 GPU 上准备模型和示范")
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


def register_reproduce(subs) -> None:
    """注册全流程与分段复跑选项。"""
    flow = subs.add_parser("reproduce", help="依次执行基准、训练、验证与消融，自动续跑")
    flow.add_argument(
        "--through",
        choices=["benchmark", "training", "curve", "pilot", "controlled"],
        default="controlled",
    )
    mode = flow.add_mutually_exclusive_group()
    mode.add_argument("--plan", action="store_true", help="只核对版本和实验预算")
    mode.add_argument(
        "--setup", action="store_true", help="安装依赖并通过 GPU 资源自检后开始复现"
    )
