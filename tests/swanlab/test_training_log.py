"""验证训练上传的范围、续接和失败收尾，不访问云端。"""

import os
from types import SimpleNamespace

import pytest

from configs import training_config
from src.vla_manipulation.application.use_cases.training.optimization import (
    train_segment,
)
from src.vla_manipulation.infrastructure.reporting import training


@pytest.fixture
def sdk(monkeypatch, tmp_path):
    import swanlab

    events = []

    def init(**kw):
        events.append(("init", kw))
        return SimpleNamespace(
            id="test-id", log=lambda values, step: events.append((step, values))
        )

    monkeypatch.setattr(swanlab, "init", init)
    monkeypatch.setattr(swanlab, "finish", lambda **kw: events.append(("finish", kw)))
    monkeypatch.setattr(training, "paths", SimpleNamespace(env_file=tmp_path / ".env"))
    monkeypatch.setattr(
        training,
        "swanlab_config",
        {"training_mode": "auto", "project": "VLA-Manipulation", "public": True},
    )
    for name in ("SWANLAB_API_KEY", "WHU_SWANLAB_WORKSPACE"):
        monkeypatch.delenv(name, raising=False)
    return events


def test_online_resume(sdk, tmp_path):
    folder = tmp_path / "act_run"
    (tmp_path / ".env").write_text(
        "SWANLAB_API_KEY=fixture-key\nWHU_SWANLAB_WORKSPACE=fixture-workspace\n"
    )
    cfg = dict(training_config, steps=4, save_every=2, validate_every=4)
    for start in (0, 2):
        checked = {}
        with training.training_log(folder, "a" * 64, cfg, start) as log:
            assert os.environ["SWANLAB_API_KEY"] == "fixture-key"
            train_segment(
                cfg,
                start,
                start + 2,
                update=lambda s: None,
                save=lambda s: None,
                validate=lambda s: checked.update({s: dict(step=s, l1=0.2)}),
                report=lambda s: log(
                    dict(step=s, loss=1 / s, norm=1, private="never"), checked.get(s)
                ),
            )
        assert "SWANLAB_API_KEY" not in os.environ
    assert [s for s, _ in sdk] == ["init", 1, 2, "finish", "init", 3, 4, "finish"]
    first, second = sdk[0][1], sdk[4][1]
    assert first["mode"] == "online" and first["resume"] == "never"
    assert second["id"] == "test-id" and second["resume"] == "must"
    assert "fixture-key" not in str(first["config"])
    assert sdk[-2][1] == {"train/loss": 0.25, "train/norm": 1, "validation/l1": 0.2}


def test_no_login_and_error(sdk, tmp_path):
    with pytest.raises(ValueError, match="步号"):
        with training.training_log(tmp_path, "a" * 64, training_config, 0) as log:
            log(dict(step=1, norm=1, loss=2), dict(step=2, l1=1))
    assert sdk[0][1]["mode"] == "offline"
    assert sdk[-1] == ("finish", {"state": "crashed", "error": "记录中断"})
    assert not (tmp_path / "swanlab/online.id").exists()


def test_only_pass_training_credentials(monkeypatch, tmp_path):
    from src.vla_manipulation.infrastructure.runtime.runner import execute_cli

    monkeypatch.delenv("VLA_STORAGE_BACKEND", raising=False)
    for key in ["SWANLAB_API_KEY", "WHU_SWANLAB_WORKSPACE", "WHU_OTHER"]:
        monkeypatch.setenv(key, "fixture")
    (tmp_path / "main.py").write_text(
        "import sys,os\n"
        "assert 'WHU_OTHER' not in os.environ\n"
        "for k in ('SWANLAB_API_KEY','WHU_SWANLAB_WORKSPACE'):\n"
        "    assert (k in os.environ)==(sys.argv[1]=='act')\n"
    )
    for command in [("act", "train"), ("act", "resume"), ("baseline", "run")]:
        execute_cli(tmp_path, *command, revision="a" * 40)
