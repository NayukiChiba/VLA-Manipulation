"""使用模拟的驱动回执验证引导逻辑，不在开发机安装仿真环境。"""

import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest

from src.vla_manipulation.launchers import bootstrap


@pytest.fixture
def installs(monkeypatch, tmp_path):
    calls = []
    monkeypatch.setattr(bootstrap.platform, "system", lambda: "Darwin")
    monkeypatch.setattr(bootstrap.shutil, "which", lambda cmd: cmd)
    from configs._loader import load_paths

    monkeypatch.setenv("UV_PROJECT_ENVIRONMENT", str(tmp_path / "dev machine"))
    monkeypatch.setattr(bootstrap, "project_paths", load_paths)

    def mock_run(cmd, **kwargs):
        calls.append((cmd, kwargs))

    monkeypatch.setattr(subprocess, "run", mock_run)
    return calls


def test_development_without_gpu(installs, capsys, tmp_path):
    bootstrap.install_training()
    assert len(installs) == 3
    assert all(
        cmd[:3] == ["uv", "sync", "--locked"] and "--inexact" in cmd
        for cmd, _ in installs
    )
    assert "--no-dev" not in installs[1][0]
    assert installs[2][0][-2:] == ["--extra", "simulation"]
    targets = [kw["env"]["UV_PROJECT_ENVIRONMENT"] for _, kw in installs]
    assert targets == [str(tmp_path / "dev machine")] * 3
    assert "GPU 训练不可用" in capsys.readouterr().out


@pytest.mark.parametrize("gpu", [True, False])
def test_fallback(installs, monkeypatch, capsys, gpu):
    if gpu:
        monkeypatch.setattr(bootstrap, "check_host", lambda: None)

    def simulate(root, target, extra, **options):
        installs.append(extra)
        if options["development"] or extra in {"simulation", "physics"}:
            raise subprocess.CalledProcessError(1, "uv")

    monkeypatch.setattr(bootstrap, "_sync", simulate)
    bootstrap.install_training()
    assert installs == [
        None,
        None,
        "simulation",
        "analysis",
        "data",
        "physics",
        "policies",
    ]
    result = capsys.readouterr().out
    assert "未完成 开发工具" in result and "未完成 物理引擎" in result
    assert "已安装 策略" in result and "SwanLab 与离线核验" in result
    with pytest.raises(RuntimeError, match="仿真依赖未就绪" if gpu else "GPU"):
        bootstrap.install_training(require_gpu=True)


def test_core_is_required(installs, monkeypatch):
    def fail(*args, **kwargs):
        raise subprocess.CalledProcessError(1, "uv")

    monkeypatch.setattr(bootstrap, "_sync", fail)
    with pytest.raises(RuntimeError, match="核心依赖"):
        bootstrap.install_training()


@pytest.mark.parametrize("driver", ["", "570.124", "580.1\n580.1", "unknown"])
def test_driver_required(monkeypatch, driver):
    monkeypatch.setattr(bootstrap.platform, "system", lambda: "Linux")
    monkeypatch.setattr(bootstrap.platform, "machine", lambda: "x86_64")
    monkeypatch.setattr(bootstrap.shutil, "which", lambda cmd: cmd)
    monkeypatch.delenv("CUDA_VISIBLE_DEVICES", raising=False)
    monkeypatch.setattr(
        subprocess, "run", lambda *a, **k: SimpleNamespace(returncode=0, stdout=driver)
    )
    with pytest.raises(RuntimeError):
        bootstrap.check_host()


@pytest.mark.parametrize("mode", ["dry_run", "deps_only", "require_gpu", "auto"])
def test_locked_environment(monkeypatch, tmp_path, installs, mode):
    monkeypatch.setattr(bootstrap, "check_host", lambda: None)
    bootstrap.install_training(**({mode: True} if mode != "auto" else {}))
    assert all(("--dry-run" in cmd) == (mode == "dry_run") for cmd, _ in installs[:3])
    if mode in {"dry_run", "deps_only"}:
        assert len(installs) == 3
    else:
        assert len(installs) == 4
        assert installs[-1][0][-2:] == [
            "-m",
            "src.vla_manipulation.launchers.bootstrap",
        ]
        assert (tmp_path / "dev machine") in Path(installs[-1][0][0]).parents
    assert all(c[1]["check"] for c in installs)


def test_download_flags_and_lightweight_help():
    import sys

    from src.vla_manipulation.launchers.args import parser

    assert parser().parse_args(["download"]).command == "download"
    with pytest.raises(SystemExit):
        parser().parse_args(["download", "--training", "--file", "bundle.zip"])
    for flag in ["--dry-run", "--deps-only"]:
        with pytest.raises(SystemExit):
            parser().parse_args(["download", "--training", flag])
    p = subprocess.run(
        [sys.executable, "-S", "main.py", "download", "--help"],
        capture_output=True,
        text=True,
        check=True,
    )
    assert "download" in p.stdout


@pytest.mark.parametrize("existing", [True, False])
def test_prepare_training(monkeypatch, existing):
    from configs import training_config
    from src.vla_manipulation.api import _wiring as preflight

    calls = []

    def data(check=False):
        calls.append(check)
        if not existing and len(calls) == 1:
            raise FileNotFoundError()
        return {"sha256": training_config["dataset_sha256"]}

    monkeypatch.setattr(preflight, "probe", lambda: {"gpu": "mock"})
    monkeypatch.setattr(
        preflight, "run", lambda cmd, device: {"run_id": "demo", "reason": "timeout"}
    )
    monkeypatch.setattr(preflight, "describe_model", lambda: {"sha256": {}})
    monkeypatch.setattr(preflight, "prepare_data", data)
    monkeypatch.setattr(
        preflight,
        "check_language",
        lambda: {"correct": 12, "positives": 12, "false_replacements": 0},
    )
    monkeypatch.setattr(preflight, "prepare_backbone", lambda weights: "digest")
    result = preflight.prepare_training()
    assert calls == ([True] if existing else [True, False, True])
    assert result["reason"] == "timeout"
    monkeypatch.setattr(preflight, "prepare_data", lambda check: {"sha256": "invalid"})
    with pytest.raises(ValueError, match="清单"):
        preflight.prepare_training()


@pytest.mark.parametrize(
    "module", [None, "scripts.colab.__main__", "scripts.autodl.__main__"]
)
def test_download_without_yaml(monkeypatch, module):
    import builtins
    import sys

    original_import = builtins.__import__

    def missing(name, *args, **kwargs):
        if name == "configs":
            raise ModuleNotFoundError(name="yaml")
        return original_import(name, *args, **kwargs)

    calls = []

    def capture(exe, args):
        calls.append((exe, args))
        raise SystemExit

    monkeypatch.setattr(builtins, "__import__", missing)
    monkeypatch.setattr(sys, "argv", ["main.py", "download", "--dry-run"])
    monkeypatch.setattr(
        sys.modules["__main__"],
        "__spec__",
        SimpleNamespace(name=module) if module else None,
    )
    monkeypatch.setattr(bootstrap.shutil, "which", lambda name: name)
    monkeypatch.setattr(bootstrap.os, "execvp", capture)
    with pytest.raises(SystemExit):
        bootstrap.project_paths()
    entry = ["-m", module] if module else ["main.py"]
    actual = calls[0][1]
    assert actual[actual.index("python") + 1 :] == [*entry, "download", "--dry-run"]


def test_only_gpu_setup_initializes_platform(installs, monkeypatch):
    monkeypatch.setattr(bootstrap, "check_host", lambda: None)
    events = []

    def configure(*, initialize):
        events.append((initialize, len(installs)))

    for mode in ["dry_run", "deps_only"]:
        bootstrap.install_training(**{mode: True}, configure_platform=configure)
        assert not events
        installs.clear()
    bootstrap.install_training(configure_platform=configure)
    assert events == [(True, 3)]
    assert len(installs) == 4
