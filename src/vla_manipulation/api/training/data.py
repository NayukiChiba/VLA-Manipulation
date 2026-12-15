"""组装公开示范的本地缓存。"""

from configs import dataset_config, paths


def prepare_data(check: bool = False) -> dict:
    """下载锁定示范并返回已完成的划分与训练统计摘要。

    Args:
        check: 只检查现有清单和数组，不下载或解码。
    """
    from src.vla_manipulation.infrastructure.training.demonstrations import (
        prepare,
        verify_cache,
    )

    if check:
        return verify_cache(dict(dataset_config), paths.output_dir / "dataset")

    return prepare(dict(dataset_config), paths.output_dir / "dataset")
