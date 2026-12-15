"""按初态分别核对策略差异和文本差异。"""

import importlib
import json
import sys
from types import SimpleNamespace

import pytest

from src.vla_manipulation.domain.evaluation.controlled import CONDITIONS
from src.vla_manipulation.domain.reporting.media import (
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
            "video_sha256": c + "_" + g,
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


def test_long_replay_avoids_duplicate_source():
    """原句和改写播放同段画面时，优先展示另一条成功的长程轨迹。"""
    block = rows()
    for condition in ("standard", "paraphrase"):
        row = block[condition, "combined"]
        row.update(success=True, video_sha256="same")
    block["standard", "smolvla"]["success"] = True
    selected = select_examples(shortlist({0: block}), list(block.values()))
    assert selected["improvement"] == ["paraphrase_smolvla", "paraphrase_combined"]
    assert selected["long"] == "standard_smolvla"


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


@pytest.mark.parametrize("failed", [True, False])
def test_wording_diagnostics_isolated(tmp_path, monkeypatch, failed):
    from src.vla_manipulation.api import _wiring as api

    renderer = importlib.import_module(
        "src.vla_manipulation.infrastructure.reporting.media"
    )
    block = rows()
    for row in block.values():
        row.update(steps=42, reason="timeout", video_sha256="sha")
    for cell, sample in wording_block(31, True, not failed).items():
        block[cell].update(sample)
    samples = list(block.values())
    monkeypatch.setattr(api, "read_study", lambda _: ({"signature": "sig"}, samples))
    monkeypatch.setattr(
        renderer, "pair_rows", lambda _: {("libero_10", 0, 42, 31): block}
    )
    monkeypatch.setattr(
        renderer, "paths", SimpleNamespace(media_dir=tmp_path / "figures/media")
    )

    def render(root, items, path):
        path.write_bytes(b"fixture")
        return {"file": path.name, "sources": [r["key"] for r in items]}

    monkeypatch.setitem(
        sys.modules,
        "src.vla_manipulation.infrastructure.reporting.rollout_media",
        SimpleNamespace(
            stills=render, movie=lambda root, row, path: render(root, [row], path)
        ),
    )
    api.media(tmp_path / "controlled_fixture")
    folder = tmp_path / "figures/media/controlled_fixture"
    diagnostic = folder / "diagnostics"
    report = json.loads((diagnostic / "wording.json").read_bytes())
    assert report["signature"] == "sig"
    assert [r["sources"] for r in report["figures"]] == (
        [["standard_31"], ["paraphrase_31"]] if failed else []
    )
    assert len(list(diagnostic.glob("*.png"))) == (2 if failed else 0)
    assert not (folder / "figures/standard.png").exists()
    assert "diagnostics" not in (folder / "media.json").read_text()
