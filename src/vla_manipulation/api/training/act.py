"""从已锁定的示范缓存启动共享 ACT 训练。"""

from hashlib import sha256

from configs import paths, training_config
from src.vla_manipulation.application.use_cases.training.session import train_session
from src.vla_manipulation.infrastructure.datasets.cache import prepare_data
from src.vla_manipulation.infrastructure.runtime.runner import clean_revision
from src.vla_manipulation.infrastructure.storage.study_store import (
    archive_root,
    canonical,
)


def train(resume: bool = False, until: int | None = None) -> dict:
    """运行到指定步或训练终点，同配置恢复时必须显式指定。

    Args:
        resume: 恢复最后一个完成的检查点。
        until: 本段末尾的绝对步号，默认使用完整预算。
    """

    def execute(protocol, restore, stop):
        from src.vla_manipulation.infrastructure.training.act_training import fit

        key = "act_" + sha256(canonical(protocol)).hexdigest()[:16]
        return fit(
            protocol,
            paths.output_dir / "dataset" / protocol["dataset"]["cache"],
            archive_root() / "training" / key,
            restore,
            stop,
        )

    return train_session(
        dict(training_config),
        resume,
        until,
        dataset=lambda: prepare_data(check=True),
        revision=lambda: clean_revision(paths.config_dir.parent),
        fit=execute,
    )
