"""检查预登记设计的分母和状态隔离。"""

from collections import Counter

import pytest

from configs import study_config
from src.vla_manipulation.domain.study import benchmark


def test_population():
    cases = benchmark(study_config)
    assert len(cases) == len({c.key for c in cases}) == 1200
    counts = Counter((c.suite, c.task_id, c.seed) for c in cases)
    assert len(counts) == 120 and set(counts.values()) == {10}
    assert len({(c.suite, c.task_id, c.initial_state) for c in cases}) == 1200
    assert {c.initial_state for c in cases} == set(range(1, 31))
    dev = benchmark(study_config, True)
    assert len(dev) == 4 and all(c.initial_state == 46 and c.task_id == 0 for c in dev)


def test_reject_repeated_seeds():
    with pytest.raises(ValueError, match="预登记"):
        benchmark(dict(study_config, seeds=[42] * 3))
