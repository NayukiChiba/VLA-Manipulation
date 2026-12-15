"""仓库首页需覆盖每个公开命令，并与实际解析器一致。"""

import re
from argparse import _SubParsersAction
from pathlib import Path

from src.vla_manipulation.launchers.args import parser


def test_command_index():
    readme = (Path(__file__).resolve().parents[1] / "README.md").read_text()
    examples = re.findall(r"\bmain\.py ([^`\n]+)", readme)
    cli = parser()
    commands = set()
    for example in examples:
        if example.endswith("--help"):
            continue
        args = cli.parse_args(example.split())
        step = getattr(args, "step", "")
        commands.add(f"{args.command} {step}".strip())

    def leaves(cli, prefix=""):
        sub = next((a for a in cli._actions if isinstance(a, _SubParsersAction)), None)
        if sub is None:
            yield prefix.strip()
        else:
            for name, nested in sub.choices.items():
                yield from leaves(nested, prefix + name + " ")

    assert commands == set(leaves(cli))
