"""核对按示范抽样的可复算性和输入拒绝条件。"""

import pytest

from src.vla_manipulation.domain.learning.dataset import split_demos

SETTINGS = {
    "validation_fraction": 0.2,
    "instructions": {"a": "pick", "b": "place"},
    "split_seed": 42,
}


def test_split_is_disjoint_and_stable():
    tasks = {3: "place", 5: "pick", 99: "other"}
    eps = {i: 5 if i < 10 else 3 for i in range(20)} | {20: 99}
    data = split_demos(tasks, eps, SETTINGS)
    assert data == split_demos(tasks, dict(reversed(list(eps.items()))), SETTINGS)
    assert data["a"]["task_index"] == 5
    assert {ep for v in data.values() for ep in v["train"] + v["validation"]} == set(
        range(20)
    )
    for group in data.values():
        assert len(group["validation"]) == 2
        assert len(group["train"]) == 8
        assert not set(group["train"]).intersection(group["validation"])


@pytest.mark.parametrize(
    "tasks", [{1: "pick", 2: "pick"}, {1: "choose"}, {1: "pick", 2: "place"}]
)
def test_bad_inputs(tasks):
    with pytest.raises(ValueError):
        split_demos(tasks, {0: 1, 1: 1}, SETTINGS)


def test_disallow_leakage_and_missing_arrays():
    from src.vla_manipulation.domain.learning.dataset import check_partition

    lengths = {"1": 5, "2": 12}
    check_partition({"task": {"train": [1], "validation": [2]}}, lengths)
    for validation in ([1], [3], []):
        with pytest.raises(ValueError):
            check_partition({"task": {"train": [1], "validation": validation}}, lengths)
