"""SwanLab 记录参数。"""


def register(subs) -> None:
    """注册SwanLab 记录命令。"""
    tracking = subs.add_parser("track", help="从已核查的记录生成 SwanLab 指标")
    tracking.add_argument(
        "kind", choices=["language", "training", "benchmark", "controlled"]
    )
    tracking.add_argument("source")
    tracking.add_argument("--online", action="store_true", help="上传至独立项目")
