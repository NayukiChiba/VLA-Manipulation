"""仓库首页和命令速查表需覆盖每个公开命令，并与实际解析器一致。"""

import re
from argparse import _SubParsersAction

import pytest

from configs import paths
from src.vla_manipulation.launchers.args import parser


def _subcommands(cli):
    return next((a for a in cli._actions if isinstance(a, _SubParsersAction)), None)


def _leaves(cli, prefix=()):
    sub = _subcommands(cli)
    if sub is None:
        yield prefix
        return
    for name, nested in sub.choices.items():
        yield from _leaves(nested, (*prefix, name))


@pytest.mark.parametrize("page", ["README.md", "docs/project/commands.md"])
def test_command_index(page):
    content = (paths.root / page).read_text()
    if page == "README.md":
        examples = re.findall(r"\bmain\.py ([^`\n]+)", content)
    else:
        # 编号说明表之后，各命令表的首列是省略根入口的完整调用。
        tables = content.split("{#download}", 1)[1]
        examples = re.findall(r"^\| `([^`]+)` \|", tables, re.MULTILINE)
    cli = parser()
    commands = set()
    for example in examples:
        if example.endswith("--help"):
            continue
        args = cli.parse_args(example.split())
        nested = cli
        command = []
        while sub := _subcommands(nested):
            name = getattr(args, sub.dest)
            command.append(name)
            nested = sub.choices[name]
        commands.add(tuple(command))

    assert commands == set(_leaves(cli))
