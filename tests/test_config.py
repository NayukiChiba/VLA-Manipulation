"""检查参数优先级与配置错误。"""

import pytest

from configs._loader import Paths, load_config


def test_precedence(tmp_path, monkeypatch):
    paths = Paths(tmp_path, tmp_path / ".env", tmp_path, tmp_path, tmp_path, tmp_path)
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

    assert parser().parse_args(["eval"]).device is None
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
