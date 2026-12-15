"""按实验顺序注册环境准备、训练与评测命令。"""

from argparse import ArgumentParser

from src.vla_manipulation.launchers.args import runtime
from src.vla_manipulation.launchers.args.evaluation import ablation, baseline
from src.vla_manipulation.launchers.args.training import act, data


def parser() -> ArgumentParser:
    """返回项目统一命令行解析器。"""
    cli = ArgumentParser(description="SmolVLA × LIBERO 训练与评测")
    subs = cli.add_subparsers(dest="command", required=True)
    runtime.register_download(subs)
    baseline.register(subs)
    data.register(subs)
    act.register(subs)
    ablation.register(subs)
    runtime.register_reproduce(subs)
    return cli
