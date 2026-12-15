"""使用模拟的驱动回执验证引导逻辑，不在开发机安装仿真环境。"""

import subprocess
from types import SimpleNamespace

import pytest

from src.vla_manipulation.launchers import bootstrap


def test_skip_install_on_mac(monkeypatch):
    monkeypatch.setattr(bootstrap.platform, "system", lambda: "Darwin")
    with pytest.raises(RuntimeError, match="Linux"):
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


def test_locked_environment(monkeypatch, tmp_path):
    monkeypatch.setenv("UV_PROJECT_ENVIRONMENT", str(tmp_path))
    monkeypatch.setattr(bootstrap, "check_host", lambda: None)
    calls = []
    monkeypatch.setattr(
        subprocess, "run", lambda cmd, **kwargs: calls.append((cmd, kwargs))
    )
    bootstrap.install_training()
    assert calls[0][0] == [
        "uv",
        "sync",
        "--locked",
        "--python",
        "3.12",
        "--extra",
        "simulation",
        "--no-dev",
    ]
    assert calls[1][0][0] == str(tmp_path / "bin/python")
    assert calls[1][0][-2:] == ["download", "--training"]
    assert all(c[1]["check"] for c in calls)


def test_download_flags_and_lightweight_help():
    import sys

    from src.vla_manipulation.launchers.args import parser

    assert parser().parse_args(["download"]).command == "download"
    with pytest.raises(SystemExit):
        parser().parse_args(["download", "--training", "--file", "bundle.zip"])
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
    from src.vla_manipulation.api.runtime import preflight

    calls = []

    def data(check=False):
        calls.append(check)
        if not existing and len(calls) == 1:
            raise FileNotFoundError()
        return {"sha256": training_config["dataset_sha256"]}

    monkeypatch.setattr(preflight, "storage_config", {"backend": "autodl"})
    monkeypatch.setattr(preflight, "probe", lambda: {"gpu": "mock"})
    monkeypatch.setattr(preflight, "drive_root", lambda: None)
    monkeypatch.setattr(preflight, "autodl_root", lambda disk, initialize: None)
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
    monkeypatch.setattr(preflight, "cache_backbone", lambda weights: "digest")
    result = preflight.prepare_training()
    assert calls == ([True] if existing else [True, False, True])
    assert result["reason"] == "timeout"
    monkeypatch.setattr(preflight, "prepare_data", lambda check: {"sha256": "invalid"})
    with pytest.raises(ValueError, match="清单"):
        preflight.prepare_training()
