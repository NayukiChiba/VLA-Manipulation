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


def test_quickstart_matches_readme():
    """两处共用同一组可直接复制的检出、复现和无卡验证命令。"""
    pages = ("README.md", "docs/project/usage/quickstart.md")
    examples = [
        re.findall(
            r"^```bash\n(.*?)\n```", (paths.root / page).read_text(), re.M | re.S
        )
        for page in pages
    ]
    assert examples[0] == examples[1]
    assert "uv run --no-project main.py reproduce --setup" in examples[0]
    assert "uv run --locked pytest -q tests/test_reference.py" in examples[0]


@pytest.mark.parametrize("page", ["README.md", "docs/project/usage/commands.md"])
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


def test_project_index_covers_each_section():
    """首页分类、项目目录与磁盘上的专题页面应一一对应。"""
    root = paths.root / "docs/project"
    index = (root / "index.md").read_text()
    home = (root.parent / "index.md").read_text()
    for folder in root.iterdir():
        if not folder.is_dir():
            continue
        files = {path.name for path in folder.glob("*.md")}
        if not files:
            continue
        assert f"link: /project/#{folder.name}" in home
        section = index.split("{#" + folder.name + "}", 1)[1].split("\n## ", 1)[0]
        links = re.findall(r"\]\(\./" + folder.name + r"/([\w-]+\.md)\)", section)
        assert set(links) == files
