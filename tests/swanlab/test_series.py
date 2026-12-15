"""检查敏感信息隔离和缺失数据拒绝。"""

import json

import pytest

from src.vla_manipulation.domain.reporting.series import (
    evaluation_points,
    experiment_name,
    numeric,
    training_points,
)


def test_experiment_names():
    digest = "1234abcd" + "0" * 56
    with pytest.raises(ValueError, match="SHA-256"):
        experiment_name("Local", "act", "short")
    assert (
        experiment_name("Local", "language", digest)
        == "Local-SmolVLA-Retrieval-1234abcd"
    )
    assert (
        experiment_name("AutoDL", "benchmark", digest)
        == "AutoDL-SmolVLA-BenchmarkSummary-1234abcd"
    )
    assert (
        experiment_name("Colab", "controlled", digest)
        == "Colab-SmolVLAvsACT-AblationSummary-1234abcd"
    )
    for invalid in (
        " ",
        "本地",
        "gpu-1",
        "my pc",
        "/private/path",
        "me@example.org",
        "name\nnext",
    ):
        with pytest.raises(ValueError, match="平台"):
            experiment_name(invalid, "act", digest)


def test_only_numeric():
    assert numeric({"loss": 1, "private": "omit"}, ("loss",), "a") == {"a/loss": 1}
    for x in [True, None, "1", float("nan")]:
        with pytest.raises(ValueError):
            numeric({"loss": x}, ("loss",), "a")


def test_training_points():
    cfg = {"steps": 2, "validate_every": 2}
    history = [dict(step=1, loss=2, norm=1), dict(step=2, loss=1, norm=1)]
    record = dict(
        step=2, history=history, validation=[dict(step=2, l1=0.4, file="omit")]
    )
    assert training_points(record, cfg)[1] == (
        2,
        {"train/loss": 1, "train/norm": 1, "validation/l1": 0.4},
    )
    history.pop(0)
    with pytest.raises(ValueError):
        training_points(record, cfg)


def test_reject_incomplete():
    with pytest.raises(ValueError):
        evaluation_points({"total": 900, "verified": 899}, [42], True)


def test_track_once(tmp_path, monkeypatch):
    from types import SimpleNamespace

    from src.vla_manipulation.api import track
    from src.vla_manipulation.infrastructure.reporting import series as tracking

    calls = []
    monkeypatch.setattr(
        tracking,
        "paths",
        SimpleNamespace(swanlab_dir=tmp_path / "swanlab", env_file=tmp_path / ".env"),
    )
    monkeypatch.setattr(tracking, "series", lambda *args: ("a" * 64, [(1, {"a": 1})]))
    monkeypatch.setattr(
        tracking,
        "sync_series",
        lambda *args: calls.append(args[3]["mode"]) or {"points": 1},
    )
    monkeypatch.setattr(tracking, "swanlab_config", {"mode": "offline"})
    for online in (False, False, True, True):
        assert track("language", tmp_path, online) == {"points": 1}
    assert calls == ["offline", "online"]
    directory = tmp_path / "swanlab" / ("language_" + "a" * 64)
    assert set(tmp_path.iterdir()) == {directory.parent}
    assert json.loads((directory / "series.json").read_bytes()) == [[1, {"a": 1}]]
    for mode in ("offline", "online"):
        assert json.loads((directory / f"{mode}.json").read_bytes()) == {"points": 1}


def test_project_isolation(tmp_path):
    from src.vla_manipulation.infrastructure.reporting.tracking import sync_series

    with pytest.raises(ValueError, match="独立"):
        sync_series(
            "language",
            "a" * 64,
            [],
            dict(mode="online", project="other", platform="Local"),
            tmp_path,
            tmp_path,
        )


def test_loss_components_from_act():
    from src.vla_manipulation.domain.reporting.series import training_metrics

    row = dict(
        step=2000, loss=1.25, norm=0.1, l1_loss=0.25, kld_loss=0.1, private="omit"
    )
    metrics = training_metrics(row, dict(step=2000, l1=0.3))
    assert metrics == {
        "train/loss": 1.25,
        "train/norm": 0.1,
        "train/l1_loss": 0.25,
        "train/kld_loss": 0.1,
        "validation/l1": 0.3,
    }
    with pytest.raises(ValueError, match="有限"):
        training_metrics({**row, "l1_loss": float("nan")})
