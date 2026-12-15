"""仓库首页需覆盖每个公开命令，并与实际解析器一致。"""

import re
from argparse import _SubParsersAction
from pathlib import Path

from src.vla_manipulation.launchers.args import parser


def test_command_index():
    readme = (Path(__file__).resolve().parents[1] / "README.md").read_text()
    table = readme.split("## 命令速查")[1].split("\n## ")[0]
    commands = re.findall(r"^\| `([a-z-]+(?: [a-z-]+)?)(?: [^`]+)?` \|", table, re.M)

    def leaves(cli, prefix=""):
        sub = next((a for a in cli._actions if isinstance(a, _SubParsersAction)), None)
        if sub is None:
            yield prefix.strip()
        else:
            for name, nested in sub.choices.items():
                yield from leaves(nested, prefix + name + " ")

    assert sorted(commands) == sorted(leaves(parser()))


def test_command_examples():
    readme = (Path(__file__).resolve().parents[1] / "README.md").read_text()
    cli = parser()
    for line in re.findall(r"^.*?python main(?:\.py)? (.+)$", readme, re.M):
        if "`" not in line:
            cli.parse_args(line.split())
