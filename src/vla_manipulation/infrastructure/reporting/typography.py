"""为统计图和回放选择同一套中文字体，缺少字体时使用英文标注。"""

from functools import cache

from matplotlib.font_manager import FontEntry, fontManager, weight_dict

_FAMILIES = (
    "Noto Sans CJK SC",
    "Source Han Sans SC",
    "PingFang SC",
    "Microsoft YaHei",
    "Hiragino Sans GB",
    "WenQuanYi Zen Hei",
    "SimHei",
    "Arial Unicode MS",
    "Noto Sans CJK JP",
)
_GROUPS = {"language": "仅指令", "adaptive": "仅调度", "combined": "组合"}
_CONDITIONS = {"standard": "标准指令", "paraphrase": "等义改写", "lighting": "降低光照"}


@cache
def chinese_font(bold: bool = False) -> FontEntry | None:
    """按字族优先级选取常规或粗体字面，保留字体集合中的索引。"""
    for family in _FAMILIES:
        entries = [
            entry
            for entry in fontManager.ttflist
            if entry.name == family and entry.style == "normal"
        ]
        if entries:
            return min(
                entries,
                key=lambda entry: abs(
                    int(weight_dict.get(entry.weight, entry.weight))
                    - (600 if bold else 400)
                ),
            )
    return None


def label(chinese: str, english: str) -> str:
    """根据当前渲染环境选择可显示的标签。"""
    return chinese if chinese_font() is not None else english


def group_label(key: str, original: str) -> str:
    """仅翻译改进策略，ACT 和 SmolVLA 沿用模型名。"""
    return label(_GROUPS.get(key, original), original)


def condition_label(key: str) -> str:
    """返回条件显示名，保留底层清单使用的英文键。"""
    english = {
        "standard": "Standard",
        "paraphrase": "Paraphrase",
        "lighting": "Dim lighting",
    }
    return label(_CONDITIONS[key], english[key])
