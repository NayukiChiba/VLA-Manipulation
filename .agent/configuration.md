# 配置管理

## 目录与加载顺序

[路径清单](../configs/paths.yaml)集中声明可配置的文件和目录。只有 `configs/_loader.py` 定位仓库根目录。业务模块从 `configs` 导入 `paths`，不根据工作目录、脚本深度或机器环境猜测项目位置。

1. 仓库根目录由配置包定位，`paths.root` 始终是当前检出。引导文件为根目录下的 `configs/paths.yaml`，机器覆盖为不提交的 `configs/paths.local.yaml`。
2. `configs/platform.yaml` 只设置 `platform`，可选 `local`、`autodl`、`colab`，进程变量 `VLA_PLATFORM` 优先。路径依次按默认路径、`paths.yaml` 中该平台的默认值、本地覆盖、进程环境变量 `VLA_<大写字段名>` 生效。虚拟环境优先尊重 uv 的 `UV_PROJECT_ENVIRONMENT`。路径在读取 dotenv 之前确定。
3. 相对路径从 `paths.root` 解析，可写绝对路径和 `~`。引号内的 `"{runs_dir}/swanlab"` 引用最终生效的上级目录。引用只允许在开头，循环、未知字段与空串会报错。本地写 `null` 恢复该字段的默认值。
4. `paths.config_dir` 决定从哪里加载业务 YAML，修改它不会改变 Git 工作区。依次应用模块默认值、`VLA_EXPERIMENT` 选择的实验文件、`.env`、进程环境变量和调用方显式参数。进程中使用 `VLA_模块名_字段名` 的大写形式，如 `VLA_EVALUATION_SEED`。配置在导入时读取，修改后重启进程或内核。

## 字段归属

| 文件 | 职责 |
| --- | --- |
| `platform.yaml` | 选择运行平台，默认 local。同步决定 SwanLab 自动平台标签 |
| `paths.yaml` | 根入口、环境、输出、示范、运行锁、模型位置和平台路径 |
| `model.yaml`、`dataset.yaml` | 基座和视觉语言骨干修订、示范来源、轨迹划分和指令 |
| `evaluation.yaml` | 单回合任务、初态、控制方式和频率 |
| `parallel.yaml` | 单卡批量评测。`enabled` 默认为 `false`，`workers` 默认为 2，始终要求整数且至少为 2 |
| `study.yaml`、`controlled.yaml` | 批量套件、种子、回合预算、改写和光照 |
| `training.yaml` | ACT 更新、验证、检查点和数据摘要 |
| `act_loader.yaml` | ACT 训练数据预取和测速。`workers` 默认为 0，`candidates`、`warmup`、`steps` 只影响测速 |
| `language.yaml`、`language_dev.yaml`、`schedule.yaml` | 检索、开发文本和动作调度阈值 |
| `swanlab.yaml` | 实验平台名、项目和记录模式 |
| `reproduction.yaml`、`experiments/preliminary.yaml` | 正式与预实验的冻结版本、清单签名 |

现有模块增加字段时修改对应 YAML。新模块在 `configs/__init__.py` 注册加载与导出，并同步实验覆盖白名单。新增路径同步更新 `Paths` 和路径测试。公开快照不包含账号、密钥、个人目录或完整环境变量。

批量评测、ACT 训练和当前版 `reproduce` 允许 `configs/platform.yaml`、`configs/parallel.yaml` 和 `configs/act_loader.yaml` 有未暂存的修改，可同时调整。其他改动必须先提交。

- `parallel_config` 只控制[单卡并行评测](../docs/project/control/configuration.md#parallel)。仅启用时写入评测清单并参与批次签名，保持串行清单和 ACT 训练编号规则不变。冻结版 `reproduce` 不接受并行评测。
- `act_loader_config` 单独控制 [ACT 数据预取](../docs/project/control/act.md#benchmark)。多个 CPU 进程可提前读取示范，抽样和模型更新仍由同一个训练进程按步执行。开始训练时记录 `loader.json`，恢复时沿用原值。不得把预取进程数或测速步数混入训练超参数、采样顺序和训练签名。

## 访问示例

`paths` 使用属性访问，业务配置使用只读映射。调用方不重复解析 YAML。

```python
from configs import evaluation_config, paths, study_config, training_config

platform = paths.platform
batch_size = training_config["batch_size"]
control_hz = evaluation_config["control_hz"]
seeds = study_config["seeds"]
output_dir = paths.output_dir
archive_dir = paths.archive_dir
```

`dataset_dir` 保存 ACT 训练输入。`runs_dir` 保存诊断与运行日志，`episodes_dir` 保存单回合。`archive_dir` 保存批量清单、回合包和训练检查点。归档内的文件名属于读写协议，保持版本兼容。SwanLab 不承担训练状态备份。详见[迁移与恢复](../docs/project/usage/reproduction.md)与[实验记录](../docs/deployment/tracking.md)。
