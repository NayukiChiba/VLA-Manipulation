"""用合成记录检查复跑校验，测试无需模型或渲染器。"""

import json
from hashlib import sha256

import pytest

from src.vla_manipulation.infrastructure.compare import compare


def _sample(directory, value=1, seed=42):
    directory.mkdir()
    video = b"test fixture"
    (directory / "episode.mp4").write_bytes(video)
    row = {"step": 1, "action": [value] * 7, "success": False, "reason": "timeout"}
    (directory / "steps.jsonl").write_text(json.dumps(row) + "\n")
    result = {
        "command": "eval",
        "run_id": directory.name,
        "commit": "abc",
        "model": {},
        "runtime": {},
        "evaluation": {"seed": seed},
        "task": "test",
        "state": [0] * 8,
        "initial_sha256": "sample",
        "steps": 1,
        "reason": "timeout",
        "success": False,
        "frames": 2,
        "video_sha256": sha256(video).hexdigest(),
    }
    (directory / "result.json").write_text(json.dumps(result))
    return directory


@pytest.mark.parametrize(("value", "difference"), [(1, None), (0, 1)])
def test_compare(tmp_path, value, difference):
    a = _sample(tmp_path / "first")
    b = _sample(tmp_path / "second", value)
    assert compare(a, b)["first_different_step"] == difference
    with pytest.raises(ValueError, match="同一回合"):
        compare(a, a)


def test_reject_incompatible_conditions(tmp_path):
    with pytest.raises(ValueError, match="evaluation"):
        compare(_sample(tmp_path / "a"), _sample(tmp_path / "b", seed=43))


@pytest.mark.parametrize("file", ["episode.mp4", "steps.jsonl"])
def test_reject_truncated_record(tmp_path, file):
    a, b = _sample(tmp_path / "a"), _sample(tmp_path / "b")
    (b / file).write_bytes(b"")
    with pytest.raises(ValueError):
        compare(a, b)
