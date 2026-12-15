"""检查跨策略和跨条件配对、初态分区及改写隔离。"""

from collections import Counter

import pytest

from configs import controlled_config, dataset_config, language_dev_config, study_config
from src.vla_manipulation.domain.evaluation.controlled import controlled, instruction


def test_pairing():
    forbidden = [
        *dataset_config["instructions"].values(),
        *language_dev_config["negative"],
    ]
    for texts in language_dev_config["positive"].values():
        forbidden.extend(texts)
    cases = controlled(study_config, controlled_config, forbidden)
    assert len(cases) == len({c.key for c in cases}) == 900
    assert {c.initial_state for c in cases} == set(range(31, 46))
    assert set(Counter((c.group, c.condition, c.seed) for c in cases).values()) == {20}
    assert set(Counter((c.suite, c.initial_state, c.seed) for c in cases).values()) == {
        15
    }
    assert set(
        Counter(
            instruction(c, "x", controlled_config, language_dev_config)
            for c in cases
            if c.condition == "paraphrase"
        ).values()
    ) == {15}
    assert all(c.task_id == 0 for c in cases)
    assert {
        c.initial_state
        for c in controlled(study_config, controlled_config, forbidden, True)
    } == {46}


def test_reject_leakage():
    with pytest.raises(ValueError, match="重合"):
        controlled(
            study_config,
            controlled_config,
            [controlled_config["paraphrases"]["libero_goal"][0]],
        )


def test_default_design_is_offline():
    from src.vla_manipulation.api.evaluation.controlled import design

    cases, protocol = design()
    assert len(cases) == len(protocol["cases"]) == 900
    assert "development_text" not in protocol
    assert len(design(True)[0]) == 60


def test_adaptation_resets_history():
    from configs import schedule_config
    from src.vla_manipulation.application.use_cases.policy.control import adapt

    def infer(obs):
        return [[1, 0, 0, 0, 0, 0, obs]] * 10

    log = []
    first = adapt(infer, schedule_config, log)
    assert len(first(1)) == 10 and len(first(-1)) == 3
    assert len(adapt(infer, schedule_config, [])(-1)) == 10
    assert log[1]["reason"] == "gripper"


def test_curve_cannot_use_formal_cases():
    from src.vla_manipulation.api import ablate

    with pytest.raises(ValueError):
        ablate(curve=True)
    with pytest.raises(ValueError, match="act-run"):
        ablate()
    plan = ablate(development=True, plan=True, curve=True)
    assert len(plan["cases"]) == 4
    assert all(c["initial_state"] == 46 and c["group"] == "act" for c in plan["cases"])
