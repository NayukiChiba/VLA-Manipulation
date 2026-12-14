"""公开路径、权重参数与评测配置。"""

from ._loader import load_config, load_paths

paths = load_paths()
model_config = load_config("model", paths)
evaluation_config = load_config("evaluation", paths)
study_config = load_config("study", paths)
dataset_config = load_config("dataset", paths)
training_config = load_config("training", paths)
__all__ = [
    "training_config",
    "dataset_config",
    "paths",
    "model_config",
    "evaluation_config",
    "study_config",
]
