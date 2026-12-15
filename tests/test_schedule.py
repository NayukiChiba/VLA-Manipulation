"""覆盖低速连续性、跨块历史、夹爪死区及末块边界。"""

import pytest

from configs import schedule_config
from src.vla_manipulation.domain.policy.schedule import schedule


def _a(speed=0.5, grip=1.0):
    return [speed, 0.0, 0.0, 0.0, 0.0, 0.0, grip]


def test_stable_and_short_chunks():
    assert schedule([_a()] * 50, 0, schedule_config)["steps"] == 10
    assert schedule([_a()] * 2, -1, schedule_config)["steps"] == 2
    with pytest.raises(ValueError):
        schedule([], 0, schedule_config)


def test_slow_requires_consecutive_predictions():
    chunk = [_a(0.01)] * 2 + [_a(0.12)] + [_a(0.01)] * 6
    decision = schedule(chunk, 0, schedule_config)
    assert decision["steps"] == 6 and decision["reason"] == "slow"


def test_gripper_ignores_jitter_and_discarded_suffix():
    chunk = [_a(grip=0.1), _a(grip=-0.1), _a(grip=-1), _a(grip=1)]
    first = schedule(chunk, 1, schedule_config)
    assert first["reason"] == "gripper" and first["last_sign"] == -1
    assert first["steps"] == 3
    second = schedule([_a()] * 10, first["last_sign"], schedule_config)
    assert second["event"] == 1 and second["steps"] == 3
    assert schedule([_a()] * 10, 0, schedule_config)["reason"] == "fixed"


def test_schedule_only_accepts_dev(tmp_path):
    from src.vla_manipulation.api import check_schedule

    (tmp_path / "plan.json").write_bytes(b"{}")
    with pytest.raises(ValueError, match="开发"):
        check_schedule(tmp_path)
