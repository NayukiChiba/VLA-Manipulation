"""验证中文图表的字面选择、英文回退与回合原始字段。"""

import pytest


@pytest.fixture
def typography(monkeypatch):
    pytest.importorskip("matplotlib")
    from src.vla_manipulation.infrastructure.reporting import typography

    monkeypatch.setattr(typography.fontManager, "ttflist", [])
    typography.chinese_font.cache_clear()
    yield typography
    typography.chinese_font.cache_clear()


def test_no_supported_font(typography):
    assert typography.chinese_font() is None
    assert typography.condition_label("lighting") == "Dim lighting"
    assert typography.group_label("adaptive", "Adaptive") == "Adaptive"


def test_select_weight_and_preserve_identifiers(typography):
    family = "Noto Sans CJK SC"
    regular = typography.FontEntry(name=family, weight="normal")
    heavy = typography.FontEntry(name=family, weight=600)
    typography.fontManager.ttflist.extend([heavy, regular])
    assert typography.chinese_font() is regular
    assert typography.chinese_font(True) is heavy
    assert typography.condition_label("lighting") == "降低光照"
    assert typography.group_label("adaptive", "Adaptive") == "仅调度"
    assert typography.group_label("smolvla", "SmolVLA") == "SmolVLA"


def test_video_source_text(typography):
    pytest.importorskip("imageio_ffmpeg")
    from src.vla_manipulation.infrastructure.reporting import rollout_media

    typography.fontManager.ttflist.append(typography.FontEntry(name="PingFang SC"))
    row = {
        "config": {
            "case": {
                "suite": "libero_10",
                "group": "language",
                "condition": "paraphrase",
                "task_id": 0,
                "initial_state": 31,
                "seed": 42,
            }
        },
        "success": False,
        "reason": "timeout",
        "language": {"input": "Move the bowl.", "instruction": "pick up the bowl"},
        "task": "pick up the bowl",
    }
    assert "等义改写" in rollout_media._label(row)
    assert rollout_media._caption(row) == "仅指令    /    超时"
    assert rollout_media._instruction(row) == "Move the bowl."
    assert row["config"]["case"]["group"] == "language"
