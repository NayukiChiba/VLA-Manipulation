# 配置管理

## 按模块组织配置

把可调参数放在仓库根目录的 `configs/`。按模块职责和使用入口拆分 YAML，文件名采用 `snake_case`，并能说明所属模块。训练、API、评估等职责分别维护。由同一模块读取、一起修改的字段可以放在同一个文件中，字段较多时再按用途嵌套分段。

```text
configs/
├── __init__.py       # 显式加载并导出模块配置
├── _loader.py        # 通用 YAML 加载与路径解析
├── paths.yaml        # 配置目录、dotenv 和输入输出路径
├── training.yaml      # 训练超参数
└── evaluation.yaml    # 任务套件、种子与回合数
```

| 位置 | 维护内容 |
| --- | --- |
| `paths.yaml` | 配置、dotenv、数据、缓存、输出与快照路径 |
| `model.yaml`、`dataset.yaml` | 基座、版本、控制约定、数据划分与混比 |
| `training.yaml`、`evaluation.yaml` | 优化参数、预算、任务、测试条件、种子和回合数 |
| `language.yaml`、`schedule.yaml`、`swanlab.yaml` | 指令模板、动作执行与非敏感实验记录选项 |
| `experiments/` | 复用模块字段，仅列出实验组差异 |
| `snapshots/<run_id>/` | 生效配置、版本与种子归档，默认不参与加载 |

## 加载和公开导出

- YAML 是字段和非敏感默认值的唯一维护位置。加载器直接读取文件中的字段，让新增字段随 YAML 生效。模块在使用配置时校验自身的业务约束。
- `configs/__init__.py` 只负责调用加载器并显式导出各配置对象。先加载并公开导出 `paths`，再加载各模块的 YAML。载入、覆盖和路径解析由通用加载器负责。
- 调用方直接导入所属模块的只读配置。需要路径的调用方直接使用 `from configs import paths`，例如用 `paths.output_dir` 取得输出目录。

## 路径与环境变量

- `paths.yaml` 集中管理配置目录、dotenv 文件以及运行时的输入输出路径。加载器通过配置包的位置找到这份引导文件，将其中的路径解析为 `Path`。相对路径以仓库根目录为基准，也可以在 YAML 中填写绝对路径。机器覆盖写入 `configs/paths.local.yaml`。路径按默认 YAML、本地 YAML、进程环境变量的顺序覆盖。
- 模块配置的覆盖顺序为 YAML 默认值、选定的实验 YAML、`.env`、进程环境变量。显式启动参数在调用层应用，优先级最高。环境变量使用 `VLA_` 前缀，保留上游工具要求的原名，字段映射记录在使用文档中。
- 按实验设定的参数放在 `configs/experiments/`，沿用所属模块的字段并覆盖所需值。完整的模型、数据、训练与评测参数快照按运行编号归档到 `configs/snapshots/<run_id>/`，由 `paths.snapshots_dir` 定位，训练入口不会自动加载。运行时实际生效的模型、数据、训练与评测参数记录在 SwanLab 中。
- 项目名和非个人工作空间等非敏感标识可直接写入对应模块的 YAML。个人账号、个人工作空间、密钥和令牌从环境变量、被 Git 忽略的 `.env` 或部署环境的密钥管理读取。`.env.example` 只列空值或无敏感信息的示例。

## 变更方式

| 变更 | 修改位置 |
| --- | --- |
| 调整参数默认值或给现有模块增加字段 | 编辑所属模块的 YAML |
| 调整配置目录、dotenv 或输入输出路径 | 编辑 `configs/paths.yaml` |
| 增加独立模块的配置 | 新建该模块的 YAML，并在 `configs/__init__.py` 添加加载和导出声明 |

配置在导入时读取。修改后，运行新进程或重启 notebook kernel 获取新配置。若项目提供热重载，应先校验新配置再替换当前快照，一次处理过程使用同一份配置。

## 配置示例

以下片段用于说明加载和导出方式，数值仅为示例。正式预算见[实验协议](../docs/project/protocol.md)。

`configs/training.yaml`

```yaml
seed: 42
batch_size: 32
```

`configs/evaluation.yaml`

```yaml
suite: libero_spatial
seed: 42
episodes: 1
```

`configs/paths.yaml`

```yaml
config_dir: configs
env_file: .env
data_dir: datasets
output_dir: outputs
snapshots_dir: configs/snapshots
```

在 `configs/__init__.py` 中声明公开配置。

```python
from configs._loader import load_config, load_paths

paths = load_paths("paths.yaml")
training_config = load_config("training.yaml", paths=paths)
evaluation_config = load_config("evaluation.yaml", paths=paths)

__all__ = ["evaluation_config", "paths", "training_config"]
```

调用方导入所需对象。

```python
from configs import evaluation_config, paths, training_config

batch_size = training_config.batch_size
episodes = evaluation_config.episodes
output_dir = paths.output_dir
```

保存快照及上传 SwanLab 前移除凭据和个人路径。禁止用同名新实验覆盖已冻结的数据。
