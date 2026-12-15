"""不跨条件寻找改进，零收益时不虚构素材。"""

import pytest

from src.vla_manipulation.domain.controlled import CONDITIONS
from src.vla_manipulation.domain.media import (
    frame_indices,
    select_examples,
    shortlist,
    wording_comparison,
)


def rows():
    return {
        (c, g): {
            "language": {"input": c},
            "key": c + "_" + g,
            "config": {"case": {"suite": "libero_10", "group": g, "condition": c}},
            "success": False,
        }
        for c in CONDITIONS
        for g in ("smolvla", "combined", "adaptive", "language")
    }


def test_frames():
    assert frame_indices(100) == [0, 33, 67, 100]
    with pytest.raises(ValueError):
        frame_indices(2)


def test_pair_choice():
    block = rows()

    def examples():
        return select_examples(shortlist({0: block}), list(block.values()))

    assert examples()["improvement"] is None
    block["paraphrase", "language"]["success"] = True
    block["standard", "combined"]["success"] = True
    block["lighting", "smolvla"]["success"] = True
    x = examples()
    assert x["improvement"] == ["paraphrase_smolvla", "paraphrase_language"]
    assert x["regression"] == ["lighting_smolvla", "lighting_combined"]
    assert x["long"] == "standard_combined"
    block["standard", "smolvla"]["language"]["input"] = "different"
    with pytest.raises(ValueError):
        examples()


def test_preview_not_publishable(tmp_path):
    from src.vla_manipulation.api import media

    with pytest.raises(ValueError, match="正式素材"):
        media(tmp_path / "dev_sample")
    (tmp_path / "plan.json").write_bytes(b"{}")
    with pytest.raises(ValueError, match="开发素材"):
        media(tmp_path, development=True)


def wording_block(state, standard, paraphrase):
    return {
        (c, "smolvla"): {
            "key": f"{c}_{state}",
            "language": {"input": c},
            "steps": 42,
            "success": ok,
            "reason": "success" if ok else "timeout",
            "video_sha256": c * 2,
        }
        for c, ok in (("standard", standard), ("paraphrase", paraphrase))
    }


def test_wording_comparison():
    pairs = {
        ("libero_object", 0, 42, n): wording_block(n, a, b)
        for n, a, b in [
            (35, True, False),
            (34, True, False),
            (33, False, True),
            (32, False, False),
            (31, True, True),
        ]
    }
    result = wording_comparison(pairs)
    assert result["counts"] == {"loss": 2, "gain": 1, "both_fail": 1, "both_success": 1}
    assert result["example"] == ["standard_34", "paraphrase_34"]
    assert result["pairs"][0]["initial_state"] == 31
    assert result["pairs"][-1]["paraphrase"]["reason"] == "timeout"
    assert result["pairs"][-1]["standard"]["video_sha256"] == "standard" * 2


def test_wording_missing_or_successful():
    block = wording_block(31, True, True)
    pairs = {("libero_object", 0, 42, 31): block}
    assert wording_comparison(pairs)["example"] is None
    block["paraphrase", "smolvla"]["language"]["input"] = "standard"
    with pytest.raises(ValueError):
        wording_comparison(pairs)
    del block["paraphrase", "smolvla"]
    with pytest.raises(ValueError):
        wording_comparison(pairs)
    with pytest.raises(ValueError):
        wording_comparison({})
