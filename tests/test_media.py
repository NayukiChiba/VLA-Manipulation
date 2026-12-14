"""不跨条件寻找改进，零收益时不虚构素材。"""

import pytest

from src.vla_manipulation.domain.controlled import CONDITIONS
from src.vla_manipulation.domain.media import frame_indices, select_examples, shortlist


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
