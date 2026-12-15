"""复核包和单回合归档参数。"""


def register(subs) -> None:
    """注册复核包和单回合归档命令。"""
    verify = subs.add_parser(
        "verify", help="无参数复算公开实验，给两个编号则比对独立回合"
    )
    verify.add_argument("first", nargs="?")
    verify.add_argument("second", nargs="?")
    download = subs.add_parser(
        "download", help="安装复核附件，或准备 GPU 训练环境和资源"
    )
    mode = download.add_mutually_exclusive_group()
    mode.add_argument("--file", help="从本地 ZIP 安装复核附件")
    mode.add_argument(
        "--training",
        action="store_true",
        help="自动安装单卡依赖，检查渲染并预取训练及评测资产",
    )
    play = subs.add_parser("play", help="播放已核验的仿真回放")
    play.add_argument(
        "--video",
        choices=["baseline_failure", "improved_success", "long_horizon"],
        default="improved_success",
    )
    freeze = subs.add_parser("freeze", help="从完整结果创建匿名复核附件")
    freeze.add_argument("study")
    freeze.add_argument("model")
    freeze.add_argument("sources")
    copy = subs.add_parser("archive", help="在 Colab 与 Drive 项目目录间同步单回合记录")
    copy.add_argument("first")
    copy.add_argument("second")
    copy.add_argument("--restore", action="store_true", help="从 Drive 恢复")
