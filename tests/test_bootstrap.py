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
        "m1",
        "--no-dev",
    ]
    assert calls[1][0][0] == str(tmp_path / "bin/python")
    assert calls[1][0][-2:] == ["download", "--training"]
    assert all(c[1]["check"] for c in calls)
