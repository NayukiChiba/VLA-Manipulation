"""检查参数优先级与配置错误。"""

import pytest

from configs import paths as project_paths
from configs._loader import Paths, load_config


@pytest.fixture
def parallel_paths(tmp_path, monkeypatch):
    for key in ("VLA_EXPERIMENT", "VLA_PARALLEL_ENABLED", "VLA_PARALLEL_WORKERS"):
        monkeypatch.delenv(key, raising=False)
    paths = project_paths._replace(config_dir=tmp_path, env_file=tmp_path / ".env")
    (tmp_path / "parallel.yaml").write_text("enabled: false\nworkers: 2\n")
    return paths


def test_parallel_precedence(parallel_paths, monkeypatch):
    from configs import parallel_config

    paths = parallel_paths
    assert set(parallel_config) == {"enabled", "workers"}
    with pytest.raises(TypeError):
        parallel_config["enabled"] = True
    assert load_config("parallel", paths) == {"enabled": False, "workers": 2}
    folder = paths.config_dir / "experiments"
    folder.mkdir()
    experiment = folder / "demo.yaml"
    experiment.write_text("parallel: {enabled: true, workers: 3}")
    monkeypatch.setenv("VLA_EXPERIMENT", "demo")
    assert load_config("parallel", paths) == {"enabled": True, "workers": 3}
    paths.env_file.write_text("VLA_PARALLEL_ENABLED=false\nVLA_PARALLEL_WORKERS=4\n")
    assert load_config("parallel", paths) == {"enabled": False, "workers": 4}
    monkeypatch.setenv("VLA_PARALLEL_ENABLED", "true")
    monkeypatch.setenv("VLA_PARALLEL_WORKERS", "5")
    assert load_config("parallel", paths) == {"enabled": True, "workers": 5}
    experiment.write_text("parallel: {worker: 3}")
    with pytest.raises(ValueError, match="未知 parallel 字段"):
        load_config("parallel", paths)


@pytest.mark.parametrize(
    "settings",
    [
        "enabled: true",
        "enabled: false\nworkers: 2\nworker: 3",
        "enabled: 1\nworkers: 2",
        "enabled: 'true'\nworkers: 2",
        "enabled: false\nworkers: 1",
        "enabled: false\nworkers: true",
        "enabled: true\nworkers: 2.0",
        "enabled: true\nworkers: '2'",
    ],
)
def test_reject_invalid_parallel_yaml(parallel_paths, settings):
    (parallel_paths.config_dir / "parallel.yaml").write_text(settings)
    with pytest.raises(ValueError, match="parallel"):
        load_config("parallel", parallel_paths)


def test_reject_parallel_override_types(parallel_paths, monkeypatch):
    folder = parallel_paths.config_dir / "experiments"
    folder.mkdir()
    (folder / "demo.yaml").write_text("parallel: {workers: '3'}")
    monkeypatch.setenv("VLA_EXPERIMENT", "demo")
    with pytest.raises(ValueError, match="VLA_PARALLEL_WORKERS"):
        load_config("parallel", parallel_paths)
    monkeypatch.delenv("VLA_EXPERIMENT")
    monkeypatch.setenv("VLA_PARALLEL_ENABLED", "1")
    with pytest.raises(ValueError, match="VLA_PARALLEL_ENABLED"):
        load_config("parallel", parallel_paths)
    monkeypatch.setenv("VLA_PARALLEL_ENABLED", "false")
    monkeypatch.setenv("VLA_PARALLEL_WORKERS", "0")
    with pytest.raises(ValueError, match="parallel.workers"):
        load_config("parallel", parallel_paths)


def test_precedence(tmp_path, monkeypatch):
    paths = project_paths._replace(config_dir=tmp_path, env_file=tmp_path / ".env")
    (tmp_path / "evaluation.yaml").write_text("seed: 42\n")
    (tmp_path / "experiments").mkdir()
    experiment = tmp_path / "experiments/demo.yaml"
    experiment.write_text("evaluation: {seed: 43}")
    monkeypatch.setenv("VLA_EXPERIMENT", "demo")
    monkeypatch.delenv("VLA_EVALUATION_SEED", raising=False)
    assert load_config("evaluation", paths)["seed"] == 43
    paths.env_file.write_text("VLA_EVALUATION_SEED=44")
    assert load_config("evaluation", paths)["seed"] == 44
    monkeypatch.setenv("VLA_EVALUATION_SEED", "45")
    config = load_config("evaluation", paths)
    assert config["seed"] == 45
    with pytest.raises(TypeError):
        config["seed"] = 1
    experiment.write_text("evaluation: {seeds: 3}")
    with pytest.raises(ValueError, match="未知"):
        load_config("evaluation", paths)


def test_no_device_fallback():
    from src.vla_manipulation.api import run
    from src.vla_manipulation.launchers.args import parser

    assert parser().parse_args(["baseline", "eval"]).device is None
    with pytest.raises(ValueError, match="自动切换"):
        run("eval", "auto")


def test_baseline_defaults():

    import yaml

    root = project_paths.root / "configs"
    model = yaml.safe_load((root / "model.yaml").read_text())
    evaluation = yaml.safe_load((root / "evaluation.yaml").read_text())
    assert model["device"] == "cuda"
    assert len(model["revision"]) == len(model["vlm_revision"]) == 40
    assert evaluation["task_id"] == evaluation["initial_state"] == 0
    assert evaluation["seed"] == 42
    assert evaluation["control_mode"] == "relative"


def test_paths_follow_workspace_and_local_override(tmp_path, monkeypatch):
    import shutil
    from pathlib import Path

    from configs._loader import load_paths

    root = tmp_path / "new checkout"
    directory = root / "configs"
    directory.mkdir(parents=True)
    for key in Paths._fields:
        monkeypatch.delenv("VLA_" + key.upper(), raising=False)
    shutil.copy(project_paths.root / "configs/paths.yaml", directory)
    (directory / "platform.yaml").write_text("platform: local")
    local = directory / "paths.local.yaml"
    local.write_text("output_dir: output here\ndataset_dir: nearby/dataset\n")
    assert load_paths(root).archive_dir == root / "output here/runs"
    assert load_paths(root).dataset_dir == root / "nearby/dataset"
    local.write_text("archive_dir: custom\ndataset_dir: /mnt/training data\n")
    assert load_paths(root).archive_dir == root / "custom"
    assert load_paths(root).dataset_dir == Path("/mnt/training data").resolve()
    monkeypatch.setenv("VLA_ARCHIVE_DIR", str(tmp_path / "override"))
    assert load_paths(root).archive_dir == tmp_path / "override"
    local.write_text("archvie_dir: bad")
    with pytest.raises(ValueError, match="未知路径"):
        load_paths(root)


def test_path_links_follow_overrides(tmp_path, monkeypatch):
    from configs._loader import load_paths

    monkeypatch.setenv("VLA_PLATFORM", "local")
    monkeypatch.setenv("VLA_CONFIG_DIR", str(tmp_path / "other settings"))
    monkeypatch.setenv("VLA_OUTPUT_DIR", str(tmp_path / "run files"))
    monkeypatch.setenv("VLA_AUTODL_DISK", str(tmp_path / "disk"))
    loaded = load_paths()
    assert loaded.root == project_paths.root
    assert loaded.snapshots_dir == tmp_path / "other settings/snapshots"
    assert loaded.episodes_dir == tmp_path / "run files/runs/episodes"
    assert loaded.swanlab_dir == tmp_path / "run files/runs/swanlab"
    assert loaded.autodl_hf.is_relative_to(tmp_path / "disk")
    monkeypatch.setenv("VLA_RUNS_DIR", "{archive_dir}")
    with pytest.raises(ValueError, match="无效路径引用"):
        load_paths()


def test_platform_defaults_and_priority(tmp_path, monkeypatch):
    import shutil

    from configs._loader import load_paths

    for key in (*Paths._fields, "swanlab_platform", "experiment"):
        monkeypatch.delenv("VLA_" + key.upper(), raising=False)
    monkeypatch.delenv("UV_PROJECT_ENVIRONMENT", raising=False)
    directory = tmp_path / "configs"
    directory.mkdir()
    for name in ("paths.yaml", "platform.yaml", "swanlab.yaml"):
        shutil.copy(project_paths.root / "configs" / name, directory)
    platform_file = directory / "platform.yaml"
    platform_file.write_text("platform: local")
    assert load_paths(tmp_path).platform == "local"
    local = directory / "paths.local.yaml"
    platform_file.write_text("platform: autodl")
    local.write_text("autodl_disk: machine disk")
    machine = load_paths(tmp_path)
    assert (
        machine.archive_dir
        == tmp_path / "machine disk/VLA-Manipulation-archive/outputs"
    )
    assert machine.run_lock.parent == machine.autodl_archive
    assert load_config("swanlab", machine)["platform"] == "AutoDL"
    platform_file.write_text("platform: colab")
    monkeypatch.setenv("VLA_PLATFORM", "local")
    assert load_paths(tmp_path).platform == "local"
    monkeypatch.delenv("VLA_PLATFORM")
    session = load_paths(tmp_path)
    assert session.archive_dir == session.colab_archive / "outputs"
    assert session.venv_dir == session.colab_venv
    assert session.run_lock == session.colab_lock
    assert load_config("swanlab", session)["platform"] == "Colab"
    monkeypatch.setenv("VLA_PLATFORM", "other")
    with pytest.raises(ValueError, match="platform"):
        load_paths(tmp_path)


def test_act_loader_controls(parallel_paths, monkeypatch):
    path = parallel_paths.config_dir / "act_loader.yaml"
    path.write_text("workers: 0\ncandidates: [0, 1, 2]\nwarmup: 20\nsteps: 100")
    monkeypatch.delenv("VLA_ACT_LOADER_WORKERS", raising=False)
    assert load_config("act_loader", parallel_paths)["workers"] == 0
    monkeypatch.setenv("VLA_ACT_LOADER_WORKERS", "4")
    assert load_config("act_loader", parallel_paths)["workers"] == 4
    for field, value in (
        ("WORKERS", "-1"),
        ("CANDIDATES", "[2, 2]"),
        ("CANDIDATES", "[0, true]"),
        ("WARMUP", "0"),
        ("STEPS", "-1"),
    ):
        with monkeypatch.context() as m:
            m.setenv("VLA_ACT_LOADER_" + field, value)
            with pytest.raises(ValueError):
                load_config("act_loader", parallel_paths)


def test_paired_archive_preserves_reference_and_training(monkeypatch, tmp_path):
    """离线复算匹配两个执行版本，不覆盖新训练或单卡并行设置。"""
    paths = project_paths._replace(env_file=tmp_path / ".env")
    for key in ("BENCHMARK", "BENCHMARK_SIGNATURE", "TRAINING", "CONTROLLED"):
        monkeypatch.delenv(f"VLA_REPRODUCTION_{key}", raising=False)
    monkeypatch.delenv("VLA_EXPERIMENT", raising=False)
    base = load_config("reproduction", paths)
    training = load_config("training", paths)
    parallel = load_config("parallel", paths)
    monkeypatch.setenv("VLA_EXPERIMENT", "paired_archive")
    ref = load_config("reproduction", paths)
    assert ref["benchmark"] == base["benchmark"]
    assert ref["benchmark_signature"] == base["benchmark_signature"]
    assert ref["training"] == ref["controlled"] != ref["benchmark"]
    assert load_config("training", paths) == training
    assert load_config("parallel", paths) == parallel
