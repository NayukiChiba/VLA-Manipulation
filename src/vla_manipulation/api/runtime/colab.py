"""提供 Colab 单回合证据归档与回读入口。"""

from configs import paths
from src.vla_manipulation.infrastructure.storage.colab import mirror
from src.vla_manipulation.infrastructure.storage.study_store import drive_root


def archive(first: str, second: str, restore: bool = False) -> dict:
    """将已完成的独立评测同步到 Drive，或反向恢复。

    Args:
        first: 首次评测编号。
        second: 复跑编号。
        restore: 从已挂载的项目目录读取到本地。
    """
    local = paths.config_dir.parent
    cloud = drive_root()
    return (
        mirror(first, second, cloud, local)
        if restore
        else mirror(first, second, local, cloud)
    )
