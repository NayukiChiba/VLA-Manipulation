"""模型检查与推理参数。"""


def register(subs) -> None:
    """注册模型检查与推理命令。"""
    subs.add_parser("describe-model", help="从本地缓存核验基座权重和处理器")
    server = subs.add_parser("serve", help="从标准输入读取单客户端仿真请求")
    server.add_argument("directory")
    server.add_argument(
        "--group", choices=["act", "smolvla", "combined"], default="combined"
    )
    verify_model = subs.add_parser("verify-model", help="在开发初态验证导出策略与视频")
    verify_model.add_argument("directory")
    verify_model.add_argument(
        "--group", choices=["act", "smolvla", "combined"], default="combined"
    )
