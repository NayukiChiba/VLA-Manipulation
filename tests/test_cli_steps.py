"""这些命令只绑定测试替身，不能访问真实模型或训练目录。"""

import sys

import pytest

from src.vla_manipulation import api
from src.vla_manipulation.launchers.cli import main


@pytest.mark.parametrize(
    ("command", "operation", "expected"),
    [
        ("baseline run", "study", {"development": False, "limit": None}),
        (
            "baseline dev --limit 2",
            "study",
            {"development": True, "limit": 2},
        ),
        ("baseline plan", "study", {"plan": True}),
        ("act data prepare", "prepare_data", {"check": False}),
        ("act data check", "prepare_data", {"check": True}),
        ("act benchmark", "benchmark_act", {}),
        ("act train", "train", {"resume": False, "until": None}),
        ("act resume --until 2000", "train", {"resume": True, "until": 2000}),
        ("act check act_test", "check_act", {}),
        ("act curve act_test", "ablate", {"development": True, "curve": True}),
        ("ablate pilot act_test", "ablate", {"development": True, "limit": None}),
        ("ablate run act_test", "ablate", {"development": False, "limit": None}),
        ("ablate plan", "ablate", {"plan": True}),
    ],
)
def test_steps(command, operation, expected, monkeypatch):
    from src.vla_manipulation.launchers import cli

    bindings = []
    monkeypatch.setattr(cli, "configure_runtime", lambda: bindings.append(True))
    seen = []
    monkeypatch.setattr(api, operation, lambda *a, **kw: seen.append((a, kw)))
    monkeypatch.setattr(sys, "argv", ["main.py", *command.split()])
    main()
    args = ("act_test",) if "act_test" in command else ()
    assert seen == [(args, expected)]
    assert bindings == ([] if command.endswith(" plan") else [True])


def test_verify_selected_weight(monkeypatch, tmp_path):
    from hashlib import sha256

    from src.vla_manipulation.infrastructure.storage import checkpoints

    run = "act_test"
    path = tmp_path / "training" / run / "model.safetensors"
    path.parent.mkdir(parents=True)
    path.write_bytes(b"data")
    chosen = {"file": path.name, "sha256": sha256(path.read_bytes()).hexdigest()}
    monkeypatch.setattr(checkpoints, "checkpoint", lambda name: (chosen, {}))
    monkeypatch.setattr(checkpoints, "archive_root", lambda: tmp_path)
    assert api.check_act(run) == chosen
    path.write_bytes(b"modified")
    with pytest.raises(ValueError, match="损坏"):
        api.check_act(run)


def test_expensive_steps_require_explicit_command(monkeypatch):
    for command in ("act", "act data", "baseline", "ablate"):
        monkeypatch.setattr(sys, "argv", ["main.py", *command.split()])
        with pytest.raises(SystemExit) as exc:
            main()
        assert exc.value.code == 2


@pytest.mark.parametrize(
    "name",
    [
        "audit",
        "figures",
        "media",
        "track",
        "check-language",
        "check-schedule",
        "verify-model",
        "serve",
        "prepare",
        "data",
    ],
)
def test_removed_commands(name, capsys):
    from src.vla_manipulation.launchers.args import parser

    cli = parser()
    assert name not in cli.format_help()
    with pytest.raises(SystemExit) as exc:
        cli.parse_args([name])
    assert exc.value.code == 2
    assert "invalid choice" in capsys.readouterr().err


def test_training_commands_only():
    from src.vla_manipulation.launchers.args import parser

    assert "{download,baseline,act,ablate,reproduce}" in parser().format_usage()


@pytest.mark.parametrize(
    ("command", "operation", "result", "rate"),
    [
        ("baseline dev", "study", {"completed": 3, "resumed": 1}, "6.00"),
        ("ablate run act_test", "ablate", {"completed": 0, "resumed": 900}, None),
        (
            "act curve act_test",
            "ablate",
            {"checkpoints": [{"completed": 1}, {"completed": 3}]},
            "8.00",
        ),
    ],
)
def test_evaluation_wall_clock(command, operation, result, rate, monkeypatch, capsys):
    from src.vla_manipulation.launchers import cli

    monkeypatch.setattr(cli, "configure_runtime", lambda: None)
    monkeypatch.setattr(api, operation, lambda *a, **kw: result)
    monkeypatch.setattr(sys, "argv", ["main.py", *command.split()])
    monkeypatch.setattr(cli, "perf_counter", iter([2, 32]).__next__)
    main()
    output = capsys.readouterr().out
    if rate:
        assert f"batch_seconds=30.00 episodes_per_min={rate}" in output
    else:
        assert "episodes_per_min" not in output
