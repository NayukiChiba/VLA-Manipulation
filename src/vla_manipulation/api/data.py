"""组装公开示范的本地缓存。"""

from configs import dataset_config, paths


def prepare_data() -> dict:
    """下载锁定示范并返回已完成的划分与训练统计摘要。"""
    from ..infrastructure.demonstrations import prepare

    return prepare(dict(dataset_config), paths.output_dir / "dataset")
