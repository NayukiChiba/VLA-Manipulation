"""准备与校验 ACT 的训练示范。"""

from configs import dataset_config, paths


def prepare_data(check: bool = False) -> dict:
    """下载锁定示范并返回已完成的划分与训练统计摘要。

    Args:
        check: 只检查现有清单和数组，不下载或解码。
    """
    from src.vla_manipulation.infrastructure.datasets.demonstrations import (
        prepare,
        verify_dataset,
    )

    if check:
        return verify_dataset(dict(dataset_config), paths.dataset_dir)

    return prepare(dict(dataset_config), paths.dataset_dir)
