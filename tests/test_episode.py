"""在无仿真依赖时验证回合边界与错误传播。"""

import pytest

from src.vla_manipulation.application.use_cases.evaluation.episode import run_episode
from src.vla_manipulation.domain.policy.episode import bounded_action, end_reason


@pytest.mark.parametrize(
    "invalid", [[0] * 6, [0] * 8, [float("nan")] * 7, [float("inf")] * 7]
)
def test_invalid_action(invalid):
    with pytest.raises(ValueError, match="action"):
        bounded_action(invalid)


def test_end_priority():
    assert end_reason(True, True, True) == "success"
    assert end_reason(False, True, False) == "terminated"
    assert end_reason(False, False, True) == "timeout"


@pytest.mark.parametrize(
    ("success_at", "steps", "reason"),
    [(2, 2, "success"), (5, 5, "success"), (None, 5, "timeout")],
)
def test_replan_or_stop(success_at, steps, reason):
    observations = []
    records = []

    def predict(obs):
        observations.append(obs)
        return [[-2, 0, 0, 0, 0, 0, 1.01]] * 3

    def advance(action):
        assert action == [-1, 0, 0, 0, 0, 0, 1]
        i = len(records) + 1
        return {"i": i}, i == success_at, False, False

    result = run_episode(
        {"i": 0},
        5,
        predict=predict,
        advance=advance,
        record=lambda obs, row: records.append(row),
    )
    assert len(records) == result["steps"] == result["clipped_steps"] == steps
    assert observations == [{"i": i} for i in range(0, steps, 3)]
    assert result["chunks"] == len(observations)
    assert records[-1]["reason"] == result["reason"] == reason


def test_error_does_not_count_as_timeout():
    def broken(action):
        raise RuntimeError("render")

    with pytest.raises(RuntimeError, match="render"):
        run_episode(
            {}, 1, predict=lambda obs: [[0] * 7], advance=broken, record=pytest.fail
        )
    with pytest.raises(ValueError, match="空动作块"):
        run_episode(
            {}, 1, predict=lambda obs: [], advance=pytest.fail, record=pytest.fail
        )
