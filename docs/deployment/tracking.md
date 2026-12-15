# SwanLab 实验记录

[项目看板](https://swanlab.cn/@NayukiChiba/VLA-Manipulation)中，[AutoDL-SmolVLA-Benchmark-b6ca1929](https://swanlab.cn/@NayukiChiba/VLA-Manipulation/runs/wok73vax)按清单顺序展示已核验的回合。横轴为回合序号。累计成功率会受任务先后顺序影响，完整分数按[实验协议](../project/protocol.md)另行计算。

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

在 [GPU 环境](./local-gpu.md)完成资源准备后，运行以下两段命令可以验证断点恢复。

```bash
python main.py act train --until 1000
python main.py act resume
```

- `configs/swanlab.yaml` 的 `training_mode: auto` 在两项凭据齐全时使用在线模式，缺少时离线保存。可显式指定 `online` 或 `offline`。在线初始化失败会报错，请核对凭据和网络后从最近的完整状态恢复。
- 每个更新步记录 `train/loss`、`train/norm`。每 2,000 步追加同一步的 `validation/l1`。首次直接训练会记录标准输出中的进度、硬件与依赖版本。配置包含执行版本、训练超参数、数据摘要与软件版本。关闭主机名、完整命令、Git 远程地址和标准错误采集。请勿在训练输出中打印凭据。云端编号保存在训练目录的 `swanlab/online.id`。迁移训练时一并保留。
- 离线模式默认将日志写入训练目录的 `swanlab/`。训练归档位于项目之外时，SDK 日志在本地 `outputs/runs/tracking/<训练编号>/`，在线恢复编号仍在原训练归档。日志按分段保存。登录后按 SDK 提示用 `swanlab sync 日志目录` 上传。切换在线模式不会自动补传此前离线记录。恢复实验时 SDK 会限制部分环境与终端采集，检查续训进度请同时核对绝对步号和训练目录的 `step_*.json`。
- 已经启动的历史版本可由本地只读同步归档。旧版 ACT 每 1,000 步提交一次完整的训练历史，曲线随检查点成批更新。回合监控可能滞后于设备上的实际进度。

## 从归档复算

训练期间由程序自动记录。已有完整归档时，可用 Python 接口单独补传。下例先生成离线结果，将目录换成实际的归档位置。核对 `outputs/runs/tracking/<类型>_<摘要>/series.json` 后，指定 `online=True` 上传。

```python
from pathlib import Path

from src.vla_manipulation.api import track

source = Path("outputs/runs/studies/benchmark_b6ca1929ef97b1f5")
print(track("benchmark", source))
```

| KIND | SOURCE | 横轴与验收 |
| --- | --- | --- |
| language | `outputs/runs/diagnostics/instructions/<摘要>.json` | 1，检查文件名、模型、数据与样本数 |
| training | 归档内的 `training/act_*` 目录 | 完整训练历史、更新步与定期验证 |
| benchmark | `studies/benchmark_*` 目录 | 三个种子，须核验 1,200 回合 |
| controlled | `studies/controlled_*` 目录 | 三个种子，须核验 900 回合与 60 个配对块 |

在线与离线回执分别保存。复算入口和实时训练使用不同实验，切勿将种子间的连线解释为训练进展。SwanLab 只保存选定的指标，原始日志、视频和恢复状态见[归档迁移](../project/reproduction.md)。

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
