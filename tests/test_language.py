"""检索高分不能覆盖语义冲突。"""

import pytest

from configs import dataset_config, language_config, language_dev_config
from src.vla_manipulation.domain.policy.language import constraints, select_instruction


def test_parse_training_and_dev():
    for suite, text in dataset_config["instructions"].items():
        expected = constraints(text)
        assert expected
        for other in language_dev_config["positive"][suite]:
            assert constraints(other) == expected, other


def test_conflicts_never_replace():
    choices = list(dataset_config["instructions"].values())
    for text in language_dev_config["negative"]:
        for i in range(len(choices)):
            scores = [float(i == j) for j in range(len(choices))]
            out = select_instruction(text, choices, scores, language_config)
            assert out["instruction"] == text and out["reason"] == "constraints"


def test_thresholds_and_noop():
    choices = list(dataset_config["instructions"].values())
    text = language_dev_config["positive"]["libero_spatial"][0]
    for scores, why in [
        ([0.6, 0.1, 0, 0], "score"),
        ([0.95, 0.94, 0, 0], "margin"),
        ([0.95, 0.7, 0, 0], "matched"),
    ]:
        out = select_instruction(text, choices, scores, language_config)
        assert out["reason"] == why
    assert (
        select_instruction(choices[1], choices, [1, 0, 0, 0], language_config)["reason"]
        == "original"
    )
    with pytest.raises(ValueError):
        select_instruction(text, choices, [float("nan")] * 4, language_config)


def test_only_locked_manifest(tmp_path):
    import json
    from hashlib import sha256

    from src.vla_manipulation.infrastructure.policies.retrieval import training_texts

    path = tmp_path / "manifest.json"
    data = {
        "lengths": {str(x): 3 for x in range(4)},
        "groups": {
            str(k): {"train": [k], "validation": [k + 2], "instruction": text}
            for k, text in enumerate(["b", "a"])
        },
    }
    content = json.dumps(data).encode()
    path.write_bytes(content)
    assert training_texts(path, sha256(content).hexdigest()) == ["a", "b"]
    with pytest.raises(ValueError):
        training_texts(path, "wrong")
