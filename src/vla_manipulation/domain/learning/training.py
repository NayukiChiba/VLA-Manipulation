"""ACT 动作窗口、固定验证采样和预算约束。"""

from random import Random


def validate_budget(cfg: dict) -> None:
    """检查动作长度和检查点间隔可形成完整的训练计划。"""
    if (
        not 0 < cfg["n_action_steps"] <= cfg["chunk_size"]
        or min(
            cfg[k]
            for k in (
                "steps",
                "batch_size",
                "save_every",
                "validate_every",
                "validation_samples",
                "lr",
                "backbone_lr",
                "clip_norm",
            )
        )
        <= 0
        or cfg["validate_every"] % cfg["save_every"]
        or cfg["steps"] % cfg["validate_every"]
        or cfg["validation_samples"] % cfg["batch_size"]
    ):
        raise ValueError("训练预算、动作长度或验证间隔不一致")


def window(start: int, length: int, chunk: int) -> tuple[int, int]:
    """返回当前示范内动作终点（开区间）和需要屏蔽的尾部长度。"""
    if not 0 <= start < length or chunk < 1:
        raise ValueError("动作窗口越界")
    end = min(start + chunk, length)
    return end, chunk - (end - start)


def indices(manifest: dict, split: str) -> list[tuple[int, int]]:
    """列出指定划分内可用的轨迹号和轨迹内帧号。"""
    if split not in {"train", "validation"}:
        raise ValueError("未知数据划分")
    return [
        (eid, i)
        for name in sorted(manifest["groups"])
        for eid in manifest["groups"][name][split]
        for i in range(manifest["lengths"][str(eid)])
    ]


def sample_batch(population: list, seed: int, step: int, size: int) -> list:
    """按绝对更新步派生采样流，恢复后无需从第一批重新迭代。"""
    if step < 1 or not population or size < 1:
        raise ValueError("无效训练批次")
    return Random(f"{seed}/{step}").choices(population, k=size)
