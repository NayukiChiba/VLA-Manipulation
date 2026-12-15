# SwanLab 实验记录

[项目看板](https://swanlab.cn/@NayukiChiba/VLA-Manipulation)中三个正式实验均已通过 CLI 回读，状态为 `FINISHED`。核对运行配置、设备与日志后，按[实测表](../project/experiments/protocol.md#measured)比较。

| 实验 | 横轴和读法 |
| --- | --- |
| [AutoDL-SmolVLA-Benchmark-b6ca1929](https://swanlab.cn/@NayukiChiba/VLA-Manipulation/runs/wok73vax) | 1,200 个回合。累计成功率随任务顺序变化，最终为 82.75% |
| [AutoDL-ACT-Train-0cd7513d](https://swanlab.cn/@NayukiChiba/VLA-Manipulation/runs/afa0ec54) | 8,000 个更新步。用训练损失检查优化过程，用验证集 L1 选择候选权重 |
| [AutoDL-SmolVLAvsACT-Ablation-a60cf65e](https://swanlab.cn/@NayukiChiba/VLA-Manipulation/runs/s89u1cq7) | 900 个回合。进度混合了五种策略和三种工况，比较时须按策略、工况、种子分组 |

在线实验用于查曲线和执行环境。离线复算读取原始归档。公开复核包提供逐回合记录和选定的视频，完整训练断点另行备份。

## 先判断这条命令会留下什么

| 你刚做的操作 | 首先检查 | 会自动出现在云端吗 |
| --- | --- | --- |
| `baseline setup` 或 `baseline eval` | `episodes_dir/<run_id>/result.json` 和单回合文件 | 当前入口只写本地。下方历史预实验的回放已单独记录 |
| `baseline run` 或 `ablate run` | `archive_dir/eval/<批次>/` 的回合包与 `errors/` | 当前批量入口只写归档。看板的实时进度来自已有批次的独立同步，重新执行命令不会自动创建同名进度曲线 |
| `act train` 或 `act resume` | 终端 `SwanLab online/offline run=… start=…`，训练目录下的 `step_*.json` | 当前源码逐步调用 SDK，在线模式可见。离线模式保留本机日志 |
| `reproduce` | 先确认终端正在执行哪个子进程 | 进入当前版本 ACT 阶段后才由训练进程直接记损失，前面的基准阶段没有更新步 |
| Python `track` | `swanlab_dir/<类型>_<完整摘要>/series.json` 和模式回执 | 由 `mode` 与 `online` 决定。只复算已结束的相应序列 |

若想把**正在训练的曲线**接到自己的工作区，先做[凭据预检](#credentials)。如果只有旧归档，直接看[补传](#从归档复算)。

## 按名称找实验

实验名由 `Platform-Model-Stage-Hash` 四段组成。以 `AutoDL-ACT-Train-3a017db9` 为例，在 AutoDL 上训练 ACT，训练计划的 SHA-256 以 `3a017db9` 开头。设备型号、驱动和渲染器在环境或配置中查看。链接按 SwanLab 运行编号定位，改名不影响续训。

| 阶段 | 内容 | 末尾 8 位的来源 |
| --- | --- | --- |
| `Preflight`、`PreflightEGL`、`PreflightMesa` | 单回合推理和渲染验证 | 回放视频 |
| `Retrieval` | 指令检索验证 | 开发记录 |
| `Benchmark`、`Ablation` | SmolVLA 基准或 SmolVLA 与 ACT 对照的逐回合进度 | 评测计划 |
| `Train`、`TrainReplay` | ACT 训练或完整训练历史复算 | 训练计划或最后一次保存的训练记录 |
| `BenchmarkSummary`、`AblationSummary` | 完整评测按种子统计 | 核验后的统计结果 |

`configs/swanlab.yaml` 的 `platform: auto` 会跟随 `configs/platform.yaml`，分别记作 `Local`、`AutoDL` 或 `Colab`。异机补传时，在本机的 `.env` 中将 `VLA_SWANLAB_PLATFORM` 临时设为原始执行平台，如 `AutoDL`，补传后移除。平台名仅用英文字母和数字。

## 区分预实验与正式数据

初态 0 专门用于检查环境和推理。以下实验中可切换到日志、环境、配置和 `replay/episode` 视频查看原始记录。各次计时含加载和预热影响，不参与全量指标。

| 独立记录 | 环境与结果 |
| --- | --- |
| [Colab-SmolVLA-PreflightMesa-9e4630b4](https://swanlab.cn/@NayukiChiba/VLA-Manipulation/runs/2zfyyayb) | Mesa，两次第 80 步成功 |
| [Colab-SmolVLA-PreflightEGL-2c51eac7](https://swanlab.cn/@NayukiChiba/VLA-Manipulation/runs/81khr3un) | 两次第 77 步成功，仓库附带这两次回放 |
| [AutoDL-SmolVLA-Preflight-66c906f1](https://swanlab.cn/@NayukiChiba/VLA-Manipulation/runs/cw12zsxn) | 第 79 步成功 |

评测进度实验按清单顺序展示 `progress/episodes`、`progress/running_success_rate` 与单回合时延。归档补传的日志时间是上传时间，原始回合耗时来自日志行末的秒数。历史环境按执行时采集的版本恢复，未记录的资源利用率无法追溯。

## 评测和训练看哪些指标

| 阶段 | 指标 | 横轴 |
| --- | --- | --- |
| 冻结 SmolVLA 闭环评测 | `episode/success` 为单回合成功标记，`progress/running_success_rate` 为当前累计成功率。另看推理时延、步数与控制频率 | 已核验回合顺序 |
| ACT 更新 | `train/loss` 为总损失，`train/l1_loss` 为有效动作的绝对误差，`train/kld_loss` 为未加权 KL 项，`train/norm` 为裁剪前梯度范数 | 绝对更新步 |
| 固定留出集 | `validation/l1` 用于选模。按相同的 512 个留出时间点核对误差 | 每 2,000 步 |
| 检查点仿真 | 每个检查点在 4 个独立开发场景中实际完成任务的比例，见训练图 | 2,000、4,000、6,000、8,000 步 |

基座只根据当前观测生成连续动作，仿真环境根据是否完成任务评分。没有逐步的分类标签或训练目标。ACT 用专家示范训练，总损失为动作 L1 加上 `kl_weight` 乘 KL 项，默认权重 10。不同策略最终都用相同的任务成功判据比较。

## 训练时查看曲线

`download` 在同一个项目环境里安装 SwanLab、LeRobot 与 PyTorch，依赖锁选用 protobuf 6.33.6。无需另建解释器。在线记录需要在本机被忽略的 `.env` 或进程环境提供 `SWANLAB_API_KEY` 和 `WHU_SWANLAB_WORKSPACE`。不要把密钥写入命令、公开配置或日志。

### 在训练前核对记录模式 {#credentials}

在项目根目录的解释器中运行。它与 [training_log](https://github.com/NayukiChiba/VLA-Manipulation/blob/main/src/vla_manipulation/infrastructure/reporting/training.py) 用同样的顺序读取凭据，只打印变量是否存在，不联网、不打印凭据值。

```python
import os

from dotenv import dotenv_values

from configs import paths, swanlab_config

values = {**dotenv_values(paths.env_file), **os.environ}
keys = ("SWANLAB_API_KEY", "WHU_SWANLAB_WORKSPACE")
present = {name: bool(values.get(name)) for name in keys}
mode = swanlab_config["training_mode"]
if mode == "auto":
    mode = "online" if all(present.values()) else "offline"
print(present)
print(swanlab_config["project"], swanlab_config["platform"], mode)
print("public", swanlab_config["public"])
```

若使用默认在线策略，两项都应为 `True`。它们只代表配置存在，能否连接服务还要看初始化回执。项目名固定为 `VLA-Manipulation`，默认 `public: true`。首次开训前确认工作区和可见性，避免将个人信息放进训练输出。`swanlab login` 用于 CLI 访问，单独登录不会让项目的 `auto` 分支跳过两项变量检查。

### 按更新步核对数据

在 [GPU 环境](./local-gpu.md)完成资源准备后，运行以下两段命令可以验证断点恢复。

```bash
python main.py act train --until 1000
python main.py act resume
```

- `configs/swanlab.yaml` 的 `training_mode: auto` 在两项凭据齐全时使用在线模式，缺少时离线保存。可显式指定 `online` 或 `offline`。在线初始化失败会报错，请核对凭据和网络后从最近的完整状态恢复。
- 每个更新步记录 `train/loss`、`train/norm`。每 2,000 步追加同一步的 `validation/l1`。首次直接训练会记录标准输出中的进度、硬件与依赖版本。配置包含执行版本、训练超参数、数据摘要与软件版本。关闭主机名、完整命令、Git 远程地址和标准错误采集。请勿在训练输出中打印凭据。云端编号保存在训练目录的 `swanlab/online.id`。迁移训练时一并保留。
- 离线模式默认将日志写入训练目录的 `swanlab/`。训练归档位于项目之外时，SDK 日志在本地 `outputs/runs/swanlab/<训练编号>/`，在线恢复编号仍在原训练归档。日志按分段保存。登录后按 SDK 提示用 `swanlab sync 日志目录` 上传。切换在线模式不会自动补传此前离线记录。恢复实验时 SDK 会限制部分环境与终端采集，检查续训进度请同时核对绝对步号和训练目录的 `step_*.json`。
- 已经启动的历史版本可由本地只读同步归档。旧版 ACT 每 1,000 步提交一次完整的训练历史，曲线随检查点成批更新。回合监控可能滞后于设备上的实际进度。

### 从一次更新追到曲线

1. `infrastructure/training/act_training.py` 将更新、验证、保存及记录函数传给 `train_segment`。同一步同时满足多个条件时，顺序为更新、验证、保存、记录。
2. `domain/reporting/series.py:training_metrics` 选择有限的数字。`loss`、`norm` 必需，分项只在上游返回时记录。验证有值时，验证和训练的步号必须相同。
3. `training_log` 使用绝对更新步调用 `run.log`。控制台只在该段的第一步、每 100 步及验证时打印。训练到 1,000 步后有 1,000 次记录调用，没有 `validation/l1` 属于预期。
4. 续跑读到 `online.id` 时按原编号请求恢复。读取到空编号、SDK 回传另一个编号或在线连接失败都会报错。先核对实验归属再重试，保留原编号与异常日志。

## 从归档复算

下例需要一份完整的基准归档。将 `BENCHMARK_ID` 换成实际的 `benchmark_…` 目录名。为避免误发，先检查复算模式并调用离线接口。只有 Git 中的单包样本时，用[单包复核](../project/usage/reproduction.md#inspect)，不要强行导出总体分数。

```python
import json

from configs import paths, swanlab_config
from src.vla_manipulation.api import track

source = paths.archive_dir / "eval" / "BENCHMARK_ID"
if swanlab_config["mode"] != "offline":
    raise ValueError("先把复算模式设为 offline，再检查待记录的指标")
receipt = track("benchmark", source)
folder = paths.swanlab_dir / f"benchmark_{receipt['sha256']}"
points = json.loads((folder / "series.json").read_bytes())
print(receipt["mode"], [step for step, metrics in points])
print(sorted(points[0][1]))
```

复算默认输出 `offline [42, 43, 44]`。核对实验版本、种子、指标与可见性，如确实需要上传，再在同一解释器调用 `track("benchmark", source, online=True)`。`online=False` 会沿用 `configs/swanlab.yaml` 的 `mode`，不会强制覆盖已经配置的在线模式。

[record_series](https://github.com/NayukiChiba/VLA-Manipulation/blob/main/src/vla_manipulation/infrastructure/reporting/series.py) 先保存指标，再查相同摘要目录内的 `offline.json` 或 `online.json`。若已有对应模式的回执，会直接返回。换机器时若漏了回执，重复补传可能产生另一个实验。不要用补传来替代 `act resume`。

| KIND | SOURCE | 横轴与验收 |
| --- | --- | --- |
| language | `outputs/runs/diagnostics/instructions/<摘要>.json` | 1，检查文件名、模型、数据与样本数 |
| training | 归档内的 `training/act_*` 目录 | 完整训练历史、更新步与定期验证 |
| benchmark | `eval/benchmark_*` 目录 | 三个种子，须核验 1,200 回合 |
| controlled | `eval/controlled_*` 目录 | 三个种子，须核验 900 回合与 60 个配对块 |

在线与离线回执分别保存。复算入口和实时训练使用不同实验，切勿将种子间的连线解释为训练进展。SwanLab 只保存选定的指标，原始日志、视频和恢复状态见[归档迁移](../project/usage/reproduction.md)。

## 核对云端

在已登录的终端替换 `RUN_ID`。依次核对实验配置与环境、控制台日志、数值名称、视频键和最新统计。

```bash
swanlab api run info NayukiChiba/VLA-Manipulation/RUN_ID
swanlab api run logs NayukiChiba/VLA-Manipulation/RUN_ID --ignore-timestamp
swanlab api run series NayukiChiba/VLA-Manipulation/RUN_ID
swanlab api run series NayukiChiba/VLA-Manipulation/RUN_ID --type media
swanlab api run summary NayukiChiba/VLA-Manipulation/RUN_ID
```

[Colab-SmolVLA-Retrieval-73211803](https://swanlab.cn/@NayukiChiba/VLA-Manipulation/runs/reoxyum8) 关联文件摘要 `73211803`。CLI 回读包含 12 次正确选择、0 次错误替换与 23.60 ms 的 CPU 检索中位数。该记录只检查文本选择与日志传输。

## 看到空白页面时按顺序排查

| 现象 | 先检查 | 下一步 |
| --- | --- | --- |
| 只有成功率，没有 loss 或 acc | 实验名是否为 Benchmark 或 Ablation | 冻结模型执行推理。到 ACT 的 Train 查看回归损失，成功率由环境逐回合判定 |
| 训练运行了，但云端看不到 | 控制台是 `offline` 还是 `online`，工作区是否一致 | 离线先保留目录，检查凭据，选择 SDK 同步或最终历史复算，避免重复上传 |
| 有训练曲线却没有每步终端日志 | 分清 `series` 和 `logs`，核对当前步 | 每次更新记录指标，终端按间隔打印。旧实验归档同步还会受传输时间影响 |
| 环境信息不全 | 是 Train 还是事后 Summary | [SDK 设置](https://github.com/NayukiChiba/VLA-Manipulation/blob/main/src/vla_manipulation/infrastructure/reporting/tracking.py) 仅对现场训练开启硬件、依赖与标准输出收集。事后标量复算不采集复算电脑的硬件作为实验环境 |
| 目录里有检查点，但编号对应不上 | 比较 `plan.json` 的 SHA-256、目录名和云端配置 | `Train` 的后缀取计划摘要前 8 位，`TrainReplay` 取最后一次训练索引的摘要前 8 位，不能只比显示名 |
