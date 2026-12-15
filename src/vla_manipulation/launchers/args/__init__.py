"""注册评测、训练与验证子命令。"""

from argparse import ArgumentParser

from src.vla_manipulation.launchers.args import (
    evaluation,
    policy,
    reporting,
    review,
    runtime,
    training,
)


def parser() -> ArgumentParser:
    """返回项目统一命令行解析器。"""
    cli = ArgumentParser(description="SmolVLA × LIBERO 训练与评测")
    subs = cli.add_subparsers(dest="command", required=True)
    runtime.register(subs)
    evaluation.register(subs)
    training.register(subs)
    policy.register(subs)
    reporting.register(subs)
    review.register(subs)
    return cli
