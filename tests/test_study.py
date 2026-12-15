"""检查预登记设计的分母和状态隔离。"""

from collections import Counter

import pytest

from configs import study_config
from src.vla_manipulation.domain.evaluation.study import benchmark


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


def test_resume_and_limit():
    from src.vla_manipulation.application.use_cases.evaluation.study import execute

    cases = benchmark(study_config, True)
    done = [cases[0]]
    errors = []
    assert execute(
        cases, done.__contains__, done.append, lambda *args: errors.append(args), 1
    ) == {"completed": 1, "resumed": 1, "total": 4}
    assert done == cases[:2] and not errors
    with pytest.raises(ZeroDivisionError):
        execute(
            cases, done.__contains__, lambda c: 1 / 0, lambda *args: errors.append(args)
        )
    assert errors == [(cases[2], "ZeroDivisionError")]


def test_plan_without_simulator():
    from src.vla_manipulation.api import study

    assert len(study(plan=True)["cases"]) == 1200


def test_reject_invalid_matrix_before_io():
    import pytest

    from src.vla_manipulation.application.use_cases.evaluation.study import assess

    plan = {"model": {"device": "cuda"}, "evaluation": {"control_hz": 20}}

    def fail(*args):
        pytest.fail("不应打开归档")

    for protocol, limit in ((plan, 0), ({**plan, "model": {"device": "cpu"}}, 1)):
        with pytest.raises(ValueError):
            assess([], protocol, "benchmark", limit, revision=fail, bind=fail)
    seen = []

    def bind(data, prefix):
        seen.append(data["commit"])
        return prefix, lambda case: True, fail, fail

    summary = assess([1], plan, "benchmark", 1, revision=lambda: "fixed", bind=bind)
    assert summary["resumed"] == 1 and seen == ["fixed"] and "commit" not in plan
