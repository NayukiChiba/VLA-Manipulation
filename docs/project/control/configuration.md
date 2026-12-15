# 配置怎么改，怎样确认已生效

假设你把项目从笔记本复制到 AutoDL，想沿用训练配方，把归档写到数据盘。先在 `configs/platform.yaml` 选择 `autodl`，再看 `download --dry-run` 打印的位置。默认磁盘布局合适时，这就是全部改动。若只想读一份别处的归档，可保持 `local`，直接给只读函数传目录，见[换机与复跑](../usage/reproduction.md)。

## 1　看清本次进程读到了什么 {#inspect}

在仓库根目录激活环境，打开 Python。下面只读路径和非敏感配置，既不创建目录，也不访问设备。打印的绝对路径可能含本机用户名，公开粘贴前需脱敏。

```python
from configs import (
    paths,
    evaluation_config,
    model_config,
    parallel_config,
    study_config,
    training_config,
    swanlab_config,
)

print("platform", paths.platform, paths.platform_file)
for name in (
    "root",
    "config_dir",
    "venv_dir",
    "dataset_dir",
    "runs_dir",
    "episodes_dir",
    "archive_dir",
    "run_lock",
    "sdk_dir",
):
    print(name, getattr(paths, name))
print("model", model_config["repo"], model_config["revision"][:8])
print("single", evaluation_config["suite"], evaluation_config["seed"])
print("batch", study_config["seeds"])
print("parallel", parallel_config["enabled"], parallel_config["workers"])
print("training", training_config["steps"], training_config["save_every"])
print("logging", swanlab_config["platform"], swanlab_config["training_mode"])
```

默认最后六行如下。若 `platform.yaml` 选择其他平台，日志平台会跟着变化。三个种子的分配是评测协议的一部分。

```text
model lerobot/smolvla_libero 1611e7bf
single libero_spatial 42
batch [42, 43, 44]
parallel False 2
training 8000 1000
logging Local auto
```

[配置包入口](https://github.com/NayukiChiba/VLA-Manipulation/blob/main/configs/__init__.py) 在首次导入时创建 `paths` 和各个 `*_config`。路径用属性访问，业务配置用键访问。修改 YAML 后重新启动进程或 notebook 内核，已经启动的进程仍持有旧值。不要在运行中修改配置来控制下一阶段，后续子进程会重新加载文件。

## 2　选平台与路径 {#paths}

[加载器](https://github.com/NayukiChiba/VLA-Manipulation/blob/main/configs/_loader.py) 的 `load_paths` 从仓库根目录的 `configs` 读取平台与路径。先按下表从上到下处理，后面的值覆盖前面的同名字段。

| 顺序 | 来源 | 示例及效果 |
| --- | --- | --- |
| 1 | `paths.yaml` 公共默认值 | `runs_dir: "{output_dir}/runs"` 跟随 `output_dir` |
| 2 | `platform.yaml` 选中的 `platforms` 子表 | `colab` 同时改变归档、运行锁和解释器目录。进程变量 `VLA_PLATFORM` 优先于文件 |
| 3 | 已忽略的 `configs/paths.local.yaml` | 特殊机器只写需要改的路径。值为 `null` 时回到该平台默认值 |
| 4 | 进程变量 `VLA_<大写路径字段>` | `VLA_DATASET_DIR` 临时改变示范根目录 |
| 5 | 仅针对解释器目录的 `UV_PROJECT_ENVIRONMENT` | 若已设置，它覆盖 `VLA_VENV_DIR` 和 YAML 的 `venv_dir` |

**路径在读取 `.env` 之前确定。** 把 `VLA_PLATFORM` 或 `VLA_ARCHIVE_DIR` 写进 `.env` 不会改变平台或持久化位置。根目录由配置包自身定位，在不同工作目录调用 Python 也不会改变它。`config_dir` 只改变后续业务 YAML 的查找位置，平台与路径引导文件仍在当前检出的 `configs/`。

::: details 展开本次构建使用的完整路径表

<<< ../../../configs/paths.yaml

:::

### 例一　普通 Linux 把批量结果放在另一块盘

假设仓库和 `experiment-disk` 目录同级。以下内容仅供本机 `configs/paths.local.yaml` 使用。路径以仓库根目录为基准，支持空格、绝对路径和 `~`。不要在共享 YAML 中提交本机路径或密钥。

```yaml
dataset_dir: "../experiment-disk/libero"
archive_dir: "../experiment-disk/runs"
```

这会让 `act data check` 从另一块盘读取解码示范，ACT 把检查点写入该盘的 `runs/training/`。单回合评测和批量执行的临时记录仍在检出内的 `outputs/runs/`。如果还要迁移这些记录，需要一起调整 `runs_dir`。可用下面的单次进程测试路径解析，不必真正创建这些目录。

```bash
VLA_PLATFORM=local VLA_ARCHIVE_DIR="../experiment-disk/runs" python -c "from configs import paths; print(paths.archive_dir, paths.run_lock)"
```

默认 `local` 的锁为改后归档下的 `.reproduce.lock`。AutoDL 的锁在独立项目归档目录内（与 `outputs` 同级），Colab 的锁在临时磁盘。**平台检查仍会执行**，云平台的 `archive_dir` 必须在相应的专属根目录内。更改磁盘挂载位置时优先改 `autodl_disk` 或 `colab_disk` 并重新确认所有派生路径。

### 例二　一次性列出三种配置，不连服务器

```bash
for target in local autodl colab; do
  VLA_PLATFORM="$target" python -c "from configs import paths; print(paths.platform, paths.venv_dir, paths.archive_dir)"
done
```

- 默认 `local` 解析到本仓库的 `.venv` 和 `outputs/runs`，`autodl` 也使用仓库的 `.venv`，批量归档移至数据盘。
- `colab` 的环境在临时磁盘，批量归档指向 Drive。这里能打印出路径只说明解析成功。检查挂载和项目标志见 [Colab 部署](../../deployment/colab.md#storage)。
- `"{runs_dir}/swanlab"` 形式的引用只能放在开头。先解析被引用字段的最终值，再接上后缀。未知字段、空字符串或互相引用导致的循环都会报错。`sdk_dir` 单独指定，在外置归档场景中仍须位于工作目录内。

## 3　按问题找业务配置 {#modules}

所有文件都在 `configs/`。完整值从文件读取，表中列出决定实验行为的字段与调用方。

| 想改变什么 | 文件与字段 | 从哪里检查效果 |
| --- | --- | --- |
| 基座、视觉语言骨干、设备 | `model.yaml` 的 `repo`、`revision`、`vlm_revision`、`device` | [模型快照](./baseline.md#eval)与单回合 `result.json` 的 `model` |
| 单回合起点和控制 | `evaluation.yaml` 的 `suite`、`task_id`、`initial_state`、`seed`、`max_steps`、`control_hz`、`control_mode`、`assets_revision` | `initial.json` 与配置快照。单回合只支持 Spatial，相对控制 |
| 四套件预算 | `study.yaml` 的 `limits`、`tasks`、`seeds`、`per_seed`、`first_state`、`development_state` | `baseline plan` 的 `cases`。批量逐项覆盖同名的单回合设置 |
| ACT 训练预取进程数 | `act_loader.yaml` 的 `workers`，默认 0 | [加载测速](./act.md)与训练目录中的 `loader.json` |
| 单卡同时评测几个回合 | `parallel.yaml` 的 `enabled`、`workers` | [并行试跑](#parallel)与评测批次的 `plan.json` |
| 示范来源与划分 | `dataset.yaml` 的 `repo`、`revision`、`split_seed`、`validation_fraction`、`instructions` | [数据清单](./dataset.md#check)的 `settings`、`groups` 和训练统计 |
| 更新与选模 | `training.yaml` 的 `seed`、`steps`、`batch_size`、`lr`、`backbone_lr`、`save_every`、`validate_every` 等 | [ACT 训练计划与索引](./act.md#run-id) |
| 候选检索和拒绝条件 | `language.yaml` 的模型、`min_score`、`min_margin`、`max_tokens`，`language_dev.yaml` 的 `positive`、`negative` | [指令验证](../experiments/improvement.md)与回合的 `language` |
| 提前重规划 | `schedule.yaml` 的速度与夹爪阈值、连续步数和执行长度 | [调度规则](../experiments/improvement.md)与回合的 `decisions` |
| 改写与光照 | `controlled.yaml` 的 `paraphrases`、`lighting_scale` | [配对评测](../experiments/protocol.md)清单与回合条件 |
| 实验平台与记录模式 | `swanlab.yaml` 的 `platform`、`training_mode`、`mode`、`public`、`project` | [SwanLab](../../deployment/tracking.md)的实验名、模式和回执 |
| 旧实验的执行版本 | `reproduction.yaml`、`experiments/preliminary.yaml` | 仅在[恢复冻结批次](../usage/reproduction.md)时选择，日常 `reproduce` 使用当前提交 |

### 单卡并行评测 {#parallel}

默认串行。要试用两个工作进程，先在[已完成自检的 GPU 主机](../../deployment/local-gpu.md#preflight)上激活环境，在启动前把 `configs/parallel.yaml` 的 `enabled` 改成 `true`。

```yaml
enabled: true
workers: 2
```

```bash
python main.py baseline dev
```

**怎样判断是否值得开启**　同一张卡、同一提交下，分别用串行和双进程跑这 4 个开发回合。两次都从空的开发批次开始，比较终端的 `episodes_per_min`。它等于 `60 × completed / batch_seconds`。计时从评测入口开始，涵盖模型加载、仿真、编码和归档。复用的 `resumed` 不计入新增量，全是复用回合时不输出速度。

每个进程独立加载模型并创建渲染上下文。另开终端用 `nvidia-smi -l 1` 观察整卡显存和利用率，同时留意 CPU 和内存。回合里的 `peak_allocated_bytes` 仅表示该进程的 PyTorch 分配峰值。若双进程确实更快且资源有余量，再尝试增加进程数。若更慢或显存不足，降低进程数或将 `enabled` 改回 `false`。

**哪些步骤可以并行**　`baseline dev`、`baseline run`、`ablate pilot`、`ablate run` 以及当前版 `reproduce` 的评测阶段都按独立回合分配工作。`act curve` 在每个候选内部并行。单回合内的动作、ACT 训练更新、候选顺序和阶段顺序保持不变。

**如何分配回合**　主进程用 `spawn` 启动最多 `workers` 个工作进程，共用一张 GPU。一个回合结束就补发下一项。支持 `--limit` 的命令按全部进程合计限制新增量，例如 `--limit 3` 最多新增 3 个回合。评测中按一次 Ctrl+C 会停止派发，已经开始的回合仍可写完。等待命令退出后再重试，同一批次只启动一条命令。

**如何接续**　运行 `python main.py reproduce --plan` 可离线查看当前配置和基准签名。串行清单保持原格式。开启后清单增加 `parallel: {enabled: true, workers: 2}`，切换开关或更改启用时的进程数会改变签名，生成独立评测批次。恢复原设置和[其余运行条件](../usage/reproduction.md#resume)即可接续原批次。此开关不影响 ACT 训练编号。通过 `VLA_STORAGE_BACKEND` 恢复冻结版 `reproduce` 时必须关闭并行。

`enabled` 必须是布尔值，`workers` 即使在串行模式下也必须是至少为 2 的整数。两项支持下节的实验覆盖、`.env` 和进程变量 `VLA_PARALLEL_ENABLED`、`VLA_PARALLEL_WORKERS`。修改后重启命令，按[配置检查步骤](#inspect)确认生效值。

## 4　只改一次实验的参数 {#overrides}

`load_config` 的读取顺序是 **默认 YAML → 实验文件 → `.env` → 进程环境**。各入口再应用自己支持的命令参数，例如 `baseline eval --device cuda` 在当前调用中覆盖设备。`--limit` 只控制本次新增量，不改计划。`--until` 只指定这次在哪个绝对步停止，不改 `training.steps`。

以下命令只打印配置与清单，不运行环境。单回合的种子被改成 43，但四套件清单首项仍是 42。

```bash
VLA_EVALUATION_SEED=43 python -c "from configs import evaluation_config; from src.vla_manipulation.api import study; print(evaluation_config['seed'], study(plan=True)['cases'][0]['seed'])"
```

要长期保留可复现的变体，在新分支创建 `configs/experiments/short_episode.yaml`。下面只缩短单回合试验的上限，不用于原始成绩。

```yaml
evaluation:
  max_steps: 100
  seed: 43
```

```bash
VLA_EXPERIMENT=short_episode python -c "from configs import evaluation_config as cfg; print(cfg['max_steps'], cfg['seed'])"
VLA_EXPERIMENT=short_episode VLA_EVALUATION_SEED=44 python -c "from configs import evaluation_config as cfg; print(cfg['max_steps'], cfg['seed'])"
```

没有其他覆盖时分别输出 `100 43`、`100 44`。创建文件后才能执行这两行。若要用于正式运行，先提交对应实验定义。不要让试验文件、临时变量或本机 `.env` 中的旧覆盖无意间进入其他批次。

## 5　按报错定位配置 {#errors}

| 现象 | 原因与处理 |
| --- | --- |
| `platform.yaml 只接受 platform 字段` | 平台文件只能放 `platform`，路径放路径表，业务参数放上表的模块 |
| `未知路径字段` 或 `无效路径引用` | 检查字段拼写与引用环。将被引用字段单独设为实际目录，逐层验证 |
| `实验覆盖包含未知 … 字段` | 变体只能覆盖已有模块和字段。文件名用合法标识符，选择时不带扩展名 |
| `类型与默认值不一致` | 环境中的数值、列表等先按 YAML 解析，再与默认值做严格类型比较。浮点字段要用 `1.0`，整数 `1` 不能替代 |
| 修改了变量却没生效 | 先重开进程。路径变量必须在进程环境中。业务变量按 `VLA_模块名_字段名` 大写拼接，未知变量未必报错，应回读最终值 |
| `配置与预登记的基准范围不一致` | `domain/evaluation/study.py` 对套件、种子、初态与预算另有约束。小规模调试使用 `--limit`，不要删改正式清单 |

配置加载测试见 `tests/test_config.py`，平台与路径隔离见 `tests/test_platforms.py`。改动影响清单后，应重新核对计划、数据摘要与[恢复条件](../usage/reproduction.md)，禁止把旧实验目录改名复用。
