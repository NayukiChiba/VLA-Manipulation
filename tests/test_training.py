"""用短轨迹检查 ACT 窗口与按更新步恢复。"""

import pytest

from configs import training_config
from src.vla_manipulation.domain.learning.training import (
    indices,
    sample_batch,
    validate_budget,
    window,
)


def test_chunk_is_clipped_to_one_demo():
    assert window(0, 80, 50) == (50, 0)
    assert window(1, 2, 50) == (2, 49)
    with pytest.raises(ValueError):
        window(2, 2, 50)


def test_sample_resume():
    plan = {
        "groups": {"a": {"train": [0], "validation": [1]}},
        "lengths": {"0": 10, "1": 2},
    }
    train = indices(plan, "train")
    assert not set(train) & set(indices(plan, "validation"))
    batches = [sample_batch(train, 42, s, 16) for s in range(1, 6)]
    assert batches[3:] == [sample_batch(train, 42, s, 16) for s in (4, 5)]
    assert batches[2] != batches[3]


def test_budget():
    validate_budget(training_config)
    with pytest.raises(ValueError):
        validate_budget(dict(training_config, save_every=153))


def test_resume_matches_single_segment():
    from src.vla_manipulation.application.use_cases.training.optimization import (
        train_segment,
    )

    cfg = dict(training_config, steps=8, save_every=2, validate_every=4)

    def run(start, stop, log):
        train_segment(
            cfg,
            start,
            stop,
            update=lambda s: log.append(("u", s)),
            validate=lambda s: log.append(("v", s)),
            save=lambda s: log.append(("s", s)),
        )

    a, b = [], []
    run(0, 8, a)
    run(0, 2, b)
    run(2, 8, b)
    assert a == b and b[-2:] == [("v", 8), ("s", 8)]
    with pytest.raises(ValueError):
        run(2, 1, b)


def test_choose_earliest_best():
    from src.vla_manipulation.application.use_cases.training.optimization import (
        choose_checkpoint,
    )

    assert (
        choose_checkpoint(
            [{"l1": 1, "step": 6}, {"l1": 1, "step": 4}, {"l1": 2, "step": 2}]
        )["step"]
        == 4
    )


def test_invalid_stop_before_io():
    from src.vla_manipulation.api import train

    for step in (0, 10, 8001):
        with pytest.raises(ValueError):
            train(until=step)


def test_training_session_preserves_dataset_and_resume():
    from configs import training_config
    from src.vla_manipulation.application.use_cases.training.session import (
        train_session,
    )

    cfg = dict(training_config)
    info = {"sha256": cfg["dataset_sha256"]}

    def run():
        return train_session(
            cfg,
            True,
            1000,
            dataset=lambda: info,
            revision=lambda: "sha",
            fit=lambda *args: args,
        )

    assert run() == ({"training": cfg, "dataset": info, "commit": "sha"}, True, 1000)
    info["sha256"] = "different"
    with pytest.raises(ValueError, match="摘要"):
        run()
