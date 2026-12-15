"""检查参数优先级与配置错误。"""

import pytest

from configs._loader import Paths, load_config


def test_precedence(tmp_path, monkeypatch):
    paths = Paths(
        tmp_path, tmp_path / ".env", tmp_path, tmp_path, tmp_path, tmp_path, tmp_path
    )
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
    from pathlib import Path

    import yaml

    root = Path(__file__).resolve().parents[1] / "configs"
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
    shutil.copy(Path(__file__).resolve().parents[1] / "configs/paths.yaml", directory)
    local = directory / "paths.local.yaml"
    local.write_text("output_dir: output here\ncache_dir: nearby\n")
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
