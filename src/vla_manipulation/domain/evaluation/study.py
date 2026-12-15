"""计划内的测试样本按真实初始状态分配，独立于执行进度。"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Case:
    """唯一确定一个条件下的任务、初态与随机数种子。"""

    suite: str
    task_id: int
    seed: int
    initial_state: int
    max_steps: int
    group: str = "smolvla"
    condition: str = "standard"

    @property
    def key(self) -> str:
        """生成回合文件名，不依赖正在运行的进程。"""
        return f"{self.group}_{self.condition}_{self.suite}_t{self.task_id}_s{self.seed}_i{self.initial_state}"


def benchmark(config: dict, development: bool = False) -> list[Case]:
    """生成完整基准或独立的四套件开发样本。

    Args:
        config: 预登记的状态、种子和时间上限。
        development: 每套件只使用任务零的保留初态。
    """
    if (
        config["seeds"] != [42, 43, 44]
        or config["first_state"] != 1
        or config["tasks"] != 10
        or config["per_seed"] != 10
        or config["development_state"] not in range(46, 50)
        or config["limits"]
        != {
            "libero_spatial": 280,
            "libero_object": 280,
            "libero_goal": 300,
            "libero_10": 520,
        }
    ):
        raise ValueError("配置与预登记的基准范围不一致")
    return [
        Case(
            suite,
            task,
            seed,
            config["development_state"]
            if development
            else config["first_state"] + index * config["per_seed"] + k,
            limit,
        )
        for suite, limit in config["limits"].items()
        for task in range(1 if development else config["tasks"])
        for index, seed in enumerate(
            config["seeds"][:1] if development else config["seeds"]
        )
        for k in range(1 if development else config["per_seed"])
    ]
