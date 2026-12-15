"""统计图和回放参数。"""


def register(subs) -> None:
    """注册统计图和回放命令。"""
    render = subs.add_parser(
        "media", help="生成图片和带时间戳的回放，正式清单另存基座原句与改写对照"
    )
    render.add_argument("directory")
    render.add_argument("--development", action="store_true", help="只检查开发回放")
    charts = subs.add_parser("figures", help="复核完整实验，生成图表和逐种子清单")
    charts.add_argument("root", help="包含 studies 和 training 的归档输出目录")
    charts.add_argument("study", help="受控实验编号")
