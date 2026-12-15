"""公开摘要应足够重算，且不包含运行元数据。"""

from dataclasses import asdict

import pytest

from src.vla_manipulation.domain.evaluation.study import Case
from src.vla_manipulation.domain.reporting.review import public_row, recalculate


def test_public_recalculation():
    cases = [Case("suite", 0, s, 1, 10) for s in (42, 43, 44)]
    rows = [
        public_row(
            {
                "key": c.key,
                "signature": "abc",
                "config": {"case": asdict(c), "runtime": "omit"},
                "steps": 10,
                "success": False,
                "reason": "timeout",
                "chunks": 1,
                "inference_ms": [20],
                "loop_seconds": 2,
                "video_sha256": "hash",
                "session": "omit",
            },
            False,
        )
        for c in cases
    ]
    assert "omit" not in str(rows)

    def calc():
        return recalculate(rows, cases, "abc", [42, 43, 44], False)

    assert calc()["all"]["aggregate"]["effective_hz"]["mean"] == 5
    rows[1]["steps"] = 9
    with pytest.raises(ValueError, match="终止"):
        calc()
    rows[1] = rows[0]
    with pytest.raises(ValueError, match="重复"):
        calc()
