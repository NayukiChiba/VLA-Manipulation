"""在完整示范上分层抽样，保持任务与轨迹的对应关系。"""

from hashlib import sha256


def split_demos(
    tasks: dict[int, str], episodes: dict[int, int], settings: dict
) -> dict:
    """精确匹配示范库指令，按种子和轨迹号哈希固定划分。

    Args:
        tasks: 数据集任务编号到指令原文的映射。
        episodes: 示范轨迹编号到唯一任务编号的映射。
        settings: 指令集合、划分种子与验证比例。

    Returns:
        每个套件的任务编号、原文及互斥训练和验证轨迹编号。
    """
    fraction = settings["validation_fraction"]
    if not 0 < fraction < 1:
        raise ValueError("验证比例应在零和一之间")
    used = set()
    groups = {}
    for suite, text in settings["instructions"].items():
        match = [k for k, v in tasks.items() if v == text]
        if len(match) != 1 or match[0] in used:
            raise ValueError(f"指令缺失、歧义或重复 {suite}")
        task = match[0]
        used.add(task)
        ids = [ep for ep, t in episodes.items() if t == task]
        if len(ids) < 2:
            raise ValueError(f"示范不足以划分 {suite}")
        seed = settings["split_seed"]
        ids.sort(key=lambda ep: sha256(f"{seed}/{ep}".encode()).digest())
        n = min(len(ids) - 1, max(1, round(len(ids) * fraction)))
        groups[suite] = {
            "instruction": text,
            "task_index": task,
            "train": sorted(ids[n:]),
            "validation": sorted(ids[:n]),
        }
    return groups


def check_partition(groups: dict, lengths: dict) -> None:
    """确认清单中每个轨迹只出现一次且存在非空帧范围。

    Args:
        groups: 按套件和训练、验证组织的轨迹号。
        lengths: JSON 格式轨迹编号到帧数的映射。
    """
    ids = []
    for group in groups.values():
        for split in ("train", "validation"):
            if not group[split]:
                raise ValueError("清单中存在空划分")
            ids.extend(group[split])
    if (
        not ids
        or len(ids) != len(set(ids))
        or {str(i) for i in ids} != set(lengths)
        or any(type(n) is not int or n <= 0 for n in lengths.values())
    ):
        raise ValueError("轨迹重复、缺失或长度无效")
