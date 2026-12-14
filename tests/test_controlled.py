"""检查跨策略和跨条件配对、初态分区及改写隔离。"""

from collections import Counter

import pytest

from configs import controlled_config, dataset_config, language_dev_config, study_config
from src.vla_manipulation.domain.controlled import controlled, instruction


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
