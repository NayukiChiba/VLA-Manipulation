"""公开路径、权重参数与评测配置。"""

from configs._loader import load_config, load_paths

paths = load_paths()
model_config = load_config("model", paths)
evaluation_config = load_config("evaluation", paths)
study_config = load_config("study", paths)
parallel_config = load_config("parallel", paths)
act_loader_config = load_config("act_loader", paths)
dataset_config = load_config("dataset", paths)
training_config = load_config("training", paths)
language_config = load_config("language", paths)
language_dev_config = load_config("language_dev", paths)
schedule_config = load_config("schedule", paths)
controlled_config = load_config("controlled", paths)
swanlab_config = load_config("swanlab", paths)
reproduction_config = load_config("reproduction", paths)
__all__ = [
    "act_loader_config",
    "reproduction_config",
    "swanlab_config",
    "controlled_config",
    "schedule_config",
    "language_config",
    "language_dev_config",
    "training_config",
    "dataset_config",
    "paths",
    "model_config",
    "evaluation_config",
    "study_config",
    "parallel_config",
]
