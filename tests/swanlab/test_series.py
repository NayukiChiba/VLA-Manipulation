"""检查敏感信息隔离和缺失数据拒绝。"""

import pytest

from src.vla_manipulation.domain.series import (
    evaluation_points,
    numeric,
    training_points,
)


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
