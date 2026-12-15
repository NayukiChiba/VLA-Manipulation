"""策略诊断、导出和推理参数。"""


def register(subs) -> None:
    """注册策略诊断、导出和推理命令。"""
    subs.add_parser("check-language", help="核验开发改写和冲突回退")
    check = subs.add_parser("check-schedule", help="使用开发记录诊断动作调度")
    check.add_argument("directory", help="开发清单目录")
    subs.add_parser("describe-model", help="从本地缓存核验基座权重和处理器")
    export = subs.add_parser("export-model", help="按验证选择导出独立推理包")
    export.add_argument("act_run")
    export.add_argument("directory")
    server = subs.add_parser("serve", help="从标准输入读取单客户端仿真请求")
    server.add_argument("directory")
    server.add_argument(
        "--group", choices=["act", "smolvla", "combined"], default="combined"
    )
    verify_model = subs.add_parser("verify-model", help="在开发初态验证交付策略与视频")
    verify_model.add_argument("directory")
    verify_model.add_argument(
        "--group", choices=["act", "smolvla", "combined"], default="combined"
    )
