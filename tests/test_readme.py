"""仓库首页需覆盖每个公开命令，并与实际解析器一致。"""

import re
from argparse import _SubParsersAction
from pathlib import Path

from src.vla_manipulation.launchers.args import parser


def test_command_index():
    readme = (Path(__file__).resolve().parents[1] / "README.md").read_text()
    table = readme.split("## 命令速查")[1].split("\n## ")[0]
    commands = re.findall(r"^\| `([a-z-]+)(?: [^`]+)?` \|", table, re.M)
    sub = next(a for a in parser()._actions if isinstance(a, _SubParsersAction))
    assert sorted(commands) == sorted(sub.choices)


def test_command_examples():
    readme = (Path(__file__).resolve().parents[1] / "README.md").read_text()
    cli = parser()
    for line in re.findall(r"^.*?python main\.py (.+)$", readme, re.M):
        if "`" not in line:
            cli.parse_args(line.split())
