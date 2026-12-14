"""用短轨迹检查 ACT 窗口与按更新步恢复。"""

import pytest

from configs import training_config
from src.vla_manipulation.domain.training import (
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
