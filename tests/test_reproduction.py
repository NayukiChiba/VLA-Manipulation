"""不启动 GPU，检查分阶段停止、异常中断和冻结签名。"""

from dataclasses import replace
from hashlib import sha256

import pytest

from configs import reproduction_config
from src.vla_manipulation.api import reproduce, study
from src.vla_manipulation.application.use_cases.execution.reproduction import sequence
from src.vla_manipulation.infrastructure.storage.study_store import canonical


def test_stop_and_reject():
    assert sequence("training", lambda name, done: len(done)) == {
        "benchmark": 0,
        "training": 1,
    }
    seen = []

    def fail(stage, done):
        seen.append(stage)
        if stage == "pilot":
            raise ValueError("无效")

    with pytest.raises(ValueError):
        sequence("controlled", fail)
    assert seen == ["benchmark", "training", "curve", "pilot"]


def _set_parallel(monkeypatch, *, enabled, workers=2):
    from src.vla_manipulation.api import _wiring

    options = {"enabled": enabled, "workers": workers}
    monkeypatch.setattr(
        _wiring, "_settings", replace(_wiring._settings, parallel=options)
    )


def test_signature(monkeypatch):
    _set_parallel(monkeypatch, enabled=False)
    protocol = {**study(plan=True), "commit": reproduction_config["benchmark"]}
    assert (
        sha256(canonical(protocol)).hexdigest()
        == reproduction_config["benchmark_signature"]
    )


def test_exclusive(tmp_path):
    from src.vla_manipulation.infrastructure.runtime.runner import exclusive

    path = tmp_path / "lock"
    with exclusive(path):
        with pytest.raises(RuntimeError), exclusive(path):
            pass
    with exclusive(path):
        pass


def test_reject_path(tmp_path):
    from src.vla_manipulation.infrastructure.runtime.runner import checkout

    with pytest.raises(ValueError):
        checkout(tmp_path, "main", tmp_path / "outputs")
    with pytest.raises(ValueError):
        checkout(tmp_path, "a" * 40, tmp_path / "outside")


def test_command_observes_version(tmp_path):
    from src.vla_manipulation.infrastructure.runtime.runner import execute_cli

    folder = tmp_path / ("a" * 40)
    folder.mkdir()
    (folder / "main.py").write_text(
        "from pathlib import Path\nprint('study=x commit='+Path.cwd().name)\n"
    )
    assert execute_cli(folder, "sample") == ["x"]
    (folder / "main.py").write_text("raise SystemExit(1)")
    with pytest.raises(RuntimeError):
        execute_cli(folder, "sample")


def test_print_plan(monkeypatch, capsys):
    import json

    from src.vla_manipulation.launchers.cli import main

    monkeypatch.setattr("sys.argv", ["main.py", "reproduce", "--plan"])
    main()
    data = json.loads(capsys.readouterr().out)
    assert data["benchmark"] == 1200 and data["controlled"] == 900
    assert data["pilot"] == 60 and data["curve"] == 16 and data["training"] == 8000


def test_pass_only_storage(tmp_path, monkeypatch):
    from src.vla_manipulation.infrastructure.runtime import runner

    monkeypatch.setenv("VLA_STORAGE_BACKEND", "fixture")
    monkeypatch.setenv("VLA_EXPERIMENT", "test_run")
    monkeypatch.setenv("VLA_TRAINING_SEED", "89")
    monkeypatch.setenv("VLA_PARALLEL_ENABLED", "true")
    monkeypatch.setenv("VLA_PARALLEL_WORKERS", "3")
    monkeypatch.setenv("SWANLAB_API_KEY", "fixture")
    script = """import os
assert os.environ['VLA_STORAGE_BACKEND'] == 'fixture'
assert {k for k in os.environ if k.startswith('VLA_')} == {'VLA_STORAGE_BACKEND'}
assert 'SWANLAB_API_KEY' not in os.environ
"""
    (tmp_path / "main.py").write_text(script)
    assert (
        runner.execute_cli(tmp_path, "study", revision=reproduction_config["benchmark"])
        == []
    )


def test_portable_plan_matches_checkout(monkeypatch):
    from configs import paths
    from src.vla_manipulation.infrastructure.runtime.runner import current_revision

    _set_parallel(monkeypatch, enabled=False)
    monkeypatch.delenv("VLA_STORAGE_BACKEND", raising=False)
    version = current_revision(paths.root)
    plan = reproduce(plan=True)["versions"]
    assert all(plan[k] == version for k in ("training", "benchmark", "controlled"))
    assert (
        plan["benchmark_signature"]
        == sha256(canonical({**study(plan=True), "commit": version})).hexdigest()
    )
    monkeypatch.setenv("VLA_STORAGE_BACKEND", "fixture")
    assert reproduce(plan=True)["versions"] == dict(reproduction_config)


@pytest.mark.parametrize("workers", [2, 3])
def test_parallel_plan_keeps_budget_and_rejects_frozen_checkout(monkeypatch, workers):
    monkeypatch.delenv("VLA_STORAGE_BACKEND", raising=False)
    _set_parallel(monkeypatch, enabled=False)
    serial = reproduce(plan=True)
    assert "parallel" not in serial
    protocol = {**study(plan=True), "commit": serial["versions"]["benchmark"]}

    _set_parallel(monkeypatch, enabled=True, workers=workers)
    plan = reproduce(plan=True)
    options = {"enabled": True, "workers": workers}
    assert plan["parallel"] == options
    expected = sha256(canonical({**protocol, "parallel": options})).hexdigest()
    assert plan["versions"]["benchmark_signature"] == expected
    for stage in ("benchmark", "training", "curve", "pilot", "controlled"):
        assert plan[stage] == serial[stage]

    monkeypatch.setenv("VLA_STORAGE_BACKEND", "fixture")
    with pytest.raises(ValueError, match="冻结版本只支持串行"):
        reproduce(plan=True)


@pytest.mark.parametrize(("enabled", "workers"), [(False, 2), (True, 3)])
@pytest.mark.parametrize("backend", [None, ""])
def test_native_process_uses_checkout_not_folder_name(
    tmp_path, monkeypatch, enabled, workers, backend
):
    from src.vla_manipulation.infrastructure.runtime import runner

    if backend is None:
        monkeypatch.delenv("VLA_STORAGE_BACKEND", raising=False)
    else:
        monkeypatch.setenv("VLA_STORAGE_BACKEND", backend)
    monkeypatch.setenv("VLA_ARCHIVE_DIR", str(tmp_path / "saved"))
    monkeypatch.setenv("SWANLAB_API_KEY", "fixture")
    # 子进程使用启动时解析的值，即使后续环境已改变。
    monkeypatch.setattr(
        runner, "parallel_config", {"enabled": enabled, "workers": workers}
    )
    monkeypatch.setenv("VLA_PARALLEL_ENABLED", str(not enabled).lower())
    monkeypatch.setenv("VLA_PARALLEL_WORKERS", "7")
    monkeypatch.setattr(runner, "act_loader_config", {"workers": 4})
    monkeypatch.setenv("VLA_ACT_LOADER_WORKERS", "2")
    version = "c" * 40
    (tmp_path / "main.py").write_text(f"""import os
assert os.environ["VLA_ARCHIVE_DIR"].endswith("saved")
assert os.environ["VLA_PARALLEL_ENABLED"] == "{str(enabled).lower()}"
assert os.environ["VLA_PARALLEL_WORKERS"] == "{workers}"
assert os.environ["VLA_ACT_LOADER_WORKERS"] == "4"
assert "SWANLAB_API_KEY" not in os.environ
print("study=sample commit=" + "c"*40)
""")
    assert runner.execute_cli(tmp_path, "baseline", "run", revision=version) == [
        "sample"
    ]


@pytest.mark.parametrize("pinned", [True, False])
def test_benchmark_launch_and_restart(pinned, tmp_path, monkeypatch):
    from types import SimpleNamespace

    from src.vla_manipulation.infrastructure.runtime import pipeline

    version = reproduction_config["benchmark"] if pinned else "c" * 40
    if pinned:
        monkeypatch.setenv("VLA_STORAGE_BACKEND", "fixture")
    else:
        monkeypatch.delenv("VLA_STORAGE_BACKEND", raising=False)
    monkeypatch.delenv("VLA_RUN_LOCK", raising=False)
    root = tmp_path / "archive"
    monkeypatch.setattr(
        pipeline,
        "paths",
        SimpleNamespace(
            root=tmp_path,
            audits_dir=tmp_path / "audits",
            worktrees_dir=tmp_path / "worktrees",
            run_lock=root / ".lock",
        ),
    )
    monkeypatch.setattr(pipeline, "archive_root", lambda: root)
    monkeypatch.setattr(pipeline, "clean_revision", lambda path: version)
    monkeypatch.setattr(pipeline, "checkout", lambda *args: tmp_path / "pinned")
    protocol = canonical({"cases": [1], "commit": version})
    signature = sha256(protocol).hexdigest()
    monkeypatch.setattr(
        pipeline,
        "reproduction_config",
        dict(reproduction_config, benchmark_signature=signature),
    )
    name = "benchmark_" + signature[:16]
    steps = []
    output = root / ("studies" if pinned else "eval")

    def execute(folder, *args, revision):
        assert revision == version
        steps.append(args)
        path = output / name
        path.mkdir(parents=True)
        (path / "plan.json").write_bytes(protocol)
        (path / "one.zip").touch()
        return [name]

    monkeypatch.setattr(pipeline, "execute_cli", execute)

    def run():
        return pipeline.run_pipeline(
            "benchmark",
            False,
            study=lambda plan: {"cases": [1]},
            design=None,
            audit=lambda path: {"commit": version, "verified": 1, "errors": 0},
        )

    assert run() == run() == {"benchmark": {"study": name, "verified": 1, "errors": 0}}
    assert steps == [("study",) if pinned else ("baseline", "run")]
    (output / name / "plan.json").write_bytes(b"other")
    with pytest.raises(ValueError, match="基准摘要"):
        run()


def test_controlled_plan_rejects_worker_count_drift(tmp_path, monkeypatch):
    from src.vla_manipulation.infrastructure.runtime import pipeline

    monkeypatch.delenv("VLA_STORAGE_BACKEND", raising=False)
    _set_parallel(monkeypatch, enabled=True, workers=2)
    monkeypatch.setattr(
        pipeline, "paths", pipeline.paths._replace(run_lock=tmp_path / ".lock")
    )
    monkeypatch.setattr(pipeline, "archive_root", lambda: tmp_path)
    monkeypatch.setattr(pipeline, "clean_revision", lambda repo: "c" * 40)
    # 从训练完毕处接续，模拟子进程交回并发数不同的配对清单。
    act = {"run": "act_fixture"}
    monkeypatch.setattr(
        pipeline, "sequence", lambda stage, perform: perform(stage, {"training": act})
    )
    folder = tmp_path / "eval" / "controlled_fixture"
    folder.mkdir(parents=True)
    (folder / "plan.json").write_bytes(
        canonical({"act": act, "parallel": {"enabled": True, "workers": 3}})
    )
    monkeypatch.setattr(pipeline, "execute_cli", lambda *args, **kwargs: [folder.name])
    with pytest.raises(ValueError, match="并行设置与基准不一致"):
        reproduce(through="controlled")


@pytest.mark.parametrize("pinned", [False, True])
def test_missing_act_data_uses_checkout_command(pinned, tmp_path, monkeypatch):
    from unittest.mock import Mock, call

    from src.vla_manipulation.infrastructure.runtime import pipeline

    folder = tmp_path if pinned else pipeline.paths.root
    version = reproduction_config["training"] if pinned else "a" * 40
    command = ("prepare-data",) if pinned else ("act", "data", "prepare")
    execute = Mock()
    # 准备完重新校验，摘要不符必须在启动训练前停止。
    verify = Mock(side_effect=[FileNotFoundError(), {"sha256": "wrong"}])
    monkeypatch.setattr(pipeline, "_dataset", lambda folder: None)
    monkeypatch.setattr(pipeline, "prepare_data", verify)
    monkeypatch.setattr(pipeline, "execute_cli", execute)

    with pytest.raises(ValueError, match="示范数据摘要不符"):
        pipeline._training(folder, tmp_path, version)
    execute.assert_called_once_with(folder, *command, revision=version)
    assert verify.call_args_list == [call(check=True), call(check=True)]


def test_only_unstaged_platform_and_parallel_choices_are_allowed(tmp_path):
    import subprocess

    from src.vla_manipulation.infrastructure.runtime.runner import clean_revision

    def git(*args):
        subprocess.run(["git", *args], cwd=tmp_path, check=True)

    git("init", "-q")
    folder = tmp_path / "configs"
    folder.mkdir()
    platform = folder / "platform.yaml"
    platform.write_text("platform: local")
    parallel = folder / "parallel.yaml"
    parallel.write_text("enabled: false\nworkers: 2")
    loader = folder / "act_loader.yaml"
    loader.write_text("workers: 0")
    git("add", ".")
    git(
        "-c",
        "user.name=test",
        "-c",
        "user.email=test@example.org",
        "-c",
        "commit.gpgsign=false",
        "commit",
        "-qm",
        "test",
    )
    head = clean_revision(tmp_path)
    parallel.write_text("enabled: true\nworkers: 2")
    assert clean_revision(tmp_path) == head
    platform.write_text("platform: colab")
    assert clean_revision(tmp_path) == head
    loader.write_text("workers: 4")
    assert clean_revision(tmp_path) == head
    (folder / "training.yaml").touch()
    with pytest.raises(ValueError, match="干净检出"):
        clean_revision(tmp_path)
    (folder / "training.yaml").unlink()
    git("add", "configs/parallel.yaml")
    with pytest.raises(ValueError, match="干净检出"):
        clean_revision(tmp_path)
    git("restore", "--staged", "configs/parallel.yaml")
    parallel.unlink()
    with pytest.raises(ValueError, match="干净检出"):
        clean_revision(tmp_path)
    git("restore", "configs/parallel.yaml")
    assert clean_revision(tmp_path) == head
    git("add", ".")
    with pytest.raises(ValueError, match="干净检出"):
        clean_revision(tmp_path)


def test_interrupt_drains_in_flight_output_before_unlock(tmp_path, monkeypatch):
    from src.vla_manipulation.infrastructure.runtime import runner

    messages = []

    def interrupt_once(line, *args, **kwargs):
        messages.append(line.strip())
        if line == "started\n":
            raise KeyboardInterrupt

    monkeypatch.setattr(runner, "print", interrupt_once, raising=False)
    (tmp_path / "main.py").write_text("print('started')\nprint('archived')\n")
    with pytest.raises(KeyboardInterrupt):
        runner.execute_cli(tmp_path, "baseline", "run")
    assert messages[-2:] == ["started", "archived"]
