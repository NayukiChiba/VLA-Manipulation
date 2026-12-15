"""检查依赖方向、公开接口和命令启动时加载的模块。"""

import ast
import re
import subprocess
import sys

from configs import paths

ROOT = paths.root
PACKAGE = ROOT / "src/vla_manipulation"
LAYERS = {
    "domain": {"domain"},
    "application": {"domain", "application"},
    "infrastructure": {"domain", "application", "infrastructure"},
    "api": {"domain", "application", "infrastructure", "api"},
    "launchers": {"api", "launchers"},
}


def modules(source):
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.ImportFrom):
            assert node.level == 0
            yield node.module
        elif isinstance(node, ast.Import):
            for name in node.names:
                yield name.name


def test_layer_boundaries():
    for layer, allowed in LAYERS.items():
        for path in (PACKAGE / layer).rglob("*.py"):
            source = path.read_text(encoding="utf-8")
            assert not re.search(r"autodl|colab|/content/|/root/", source, re.I), path
            for target in modules(source):
                root = target.split(".")[0]
                if root == "src":
                    assert target.startswith("src.vla_manipulation."), (path, target)
                    assert target.split(".")[2] in allowed, (path, target)
                    file = ROOT.joinpath(*target.split("."))
                    assert file.is_dir() or file.with_suffix(".py").is_file(), (
                        path,
                        target,
                    )
                elif layer == "launchers" and root in {"configs", "scripts"}:
                    assert path.name == "download.py"
                    assert target == root
                elif layer in {"application", "domain", "launchers"}:
                    assert root in sys.stdlib_module_names, (path, target)


def test_export_only():
    body = ast.parse((PACKAGE / "api/__init__.py").read_text(encoding="utf-8")).body
    assert all(isinstance(n, ast.ImportFrom) for n in body[1:-1])
    assert isinstance(body[-1], ast.Assign) and body[-1].targets[0].id == "__all__"
    exports = {item.name for node in body[1:-1] for item in node.names}
    assert exports == set(ast.literal_eval(body[-1].value))


def test_plan_needs_no_gpu_or_sdk():
    subprocess.run(
        [
            sys.executable,
            "-c",
            """
import sys
from src.vla_manipulation.api import study, ablate
assert len(study(plan=True)["cases"]) == 1200
assert len(ablate(plan=True)["cases"]) == 900
assert not {"torch","lerobot","mujoco","swanlab"} & sys.modules.keys()
""",
        ],
        cwd=ROOT,
        check=True,
    )


def test_project_paths_come_from_config():
    for root in (PACKAGE, ROOT / "scripts"):
        for path in root.rglob("*.py"):
            source = path.read_text()
            assert "__file__" not in source, path
            for literal in (
                "/root/",
                "/content/",
                "scripts/nvidia-egl.json",
                ".cache/",
            ):
                assert literal not in source, path
