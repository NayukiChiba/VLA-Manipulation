# VLA Manipulation

在 LIBERO 桌面仿真中复现 [SmolVLA](https://huggingface.co/lerobot/smolvla_libero)，训练不接收语言的 ACT 对照策略，比较指令改写和动作调度对机械臂操作的影响。

例如，把 “open the middle drawer of the cabinet” 换成 “Slide open the middle drawer of the cabinet”，保持场景和机器人初态不变，机械臂还能打开中间的抽屉吗？每个回合保存指令、动作、终止原因和视频，可以定位机械臂从哪一步开始偏离目标。

[完整手册](https://nayukichiba.github.io/VLA-Manipulation/project/) · [第一次运行](docs/project/quickstart.md) · [命令速查](docs/project/commands.md) · [批量实验](docs/project/batch-commands.md) · [源码导读](docs/project/architecture.md) · [SwanLab 曲线](docs/deployment/tracking.md)

在 Spatial 任务 0 的 30 个初态中，冻结的 SmolVLA 按原句成功 28 次，另 2 次超时。可以[同步查看成功和超时回放](https://nayukichiba.github.io/VLA-Manipulation/project/results.html#compare)，或从[回合包逐帧复算](docs/project/evidence.md)。这组数字只描述该任务。

## 安装

安装 Git 和 [uv](https://docs.astral.sh/uv/)，进入项目根目录。

```bash
git clone https://github.com/NayukiChiba/VLA-Manipulation.git
cd VLA-Manipulation
```

先在 [configs/platform.yaml](configs/platform.yaml) 选择平台。普通开发机和 Linux 服务器保留默认值 `platform: local`。[AutoDL](docs/deployment/local-gpu.md#reproduce) 在数据盘上使用 `platform: autodl`。[Colab](docs/deployment/colab.md) 挂载 Google Drive 后使用 `platform: colab`。

所有平台都运行以下安装命令。终端会打印平台、虚拟环境和批量归档位置。只预览安装计划可加 `--dry-run`。

```bash
uv run --no-project --python 3.12 main.py download
```

激活输出中 `venv` 指向的环境。默认使用以下命令，Colab 使用 `source /content/py-env/VLA-Manipulation/bin/activate`。

```bash
source .venv/bin/activate
```

- **无 GPU 开发机**会安装基础依赖和开发工具，尝试安装完整仿真组。完整组失败时，继续分别尝试图表、数据、物理引擎和策略依赖。终端逐组列出成功项和失败项。SwanLab 和训练代码共用项目环境。无需下载权重和示范。
- **训练机**使用 Linux x86_64、单张 NVIDIA GPU、580 或更新的驱动及 NVIDIA EGL。满足条件时，默认继续下载模型和示范，用一个预留回合检查渲染和推理。只想装依赖可用 `python main.py download --deps-only`，之后运行 `python main.py download --training` 准备资源。
- **只改代码或离线复核**可直接跳到[本地测试](#本地测试)，用轻量环境测试。Windows PowerShell 用 `.\.venv\Scripts\Activate.ps1` 激活环境。

## 跑通 SmolVLA 基线

使用预训练权重执行一次抓取，无需先训练。`python main.py baseline setup` 只检查相机首帧，`python main.py baseline describe` 查看本地权重和处理器。

```bash
python main.py baseline eval
```

终端会打印 `run_id`。在 `outputs/runs/<run_id>/` 中打开 `episode.mp4` 观看双视角回放，查看 `result.json` 和 `steps.jsonl` 核对结果与逐步动作。

需要比较两次运行时，用 `python main.py baseline verify FIRST SECOND` 传入两个运行编号。用 `python main.py baseline dev` 在四个套件各跑一个开发回合。

完整基准覆盖空间、物体、目标和长序列四个套件。每套 10 个任务，每个任务用 3 个种子分别评测 10 个初态，共 1,200 回合。

```bash
python main.py baseline plan
python main.py baseline run
```

首次运行会在 `archive` 目录生成 `studies/benchmark_*/plan.json`。中断后在相同代码、设备和配置下重跑同一命令，程序会校验并跳过已完成的回合。只想先试一个回合时，可用 `python main.py baseline run --limit 1` 新增一个回合。

## 训练 ACT

ACT 读取外部相机、腕部相机和机械臂状态。训练集与验证集按示范轨迹划分，同一条轨迹不会跨集合。首次准备[四任务示范](docs/project/dataset.md)时执行下面三步。若已通过 `download --training` 自检，可从第二步开始。

```bash
python main.py act data prepare
python main.py act data check
python main.py act train
```

`act data check` 只读核验训练示范，不需要运行编号。训练完成后用 `act check ACT_RUN` 核验选中的模型权重。

短跑可用 `python main.py act train --until 1000`，目标步数应为 1,000 的倍数。默认训练 8,000 步，每 1,000 步保存一次状态，每 2,000 步在固定验证集上评估动作误差。中断后用 `python main.py act resume` 恢复。训练结束时记录输出中的 `run`，对应归档目录中 `training/act_*/` 下的训练记录和选中权重。

训练和 SwanLab 共用安装时选定的虚拟环境。在不提交的 `.env` 中设置 `SWANLAB_API_KEY` 和 `WHU_SWANLAB_WORKSPACE` 后，训练自动记录每步损失、梯度范数和定期验证误差。缺少凭据时写入离线日志。在 [SwanLab 看板](https://swanlab.cn/@NayukiChiba/VLA-Manipulation) 按 `Platform-Model-Stage-Hash` 查找实验，例如 `AutoDL-SmolVLA-Benchmark-b6ca1929`。续训和补传见 [SwanLab 记录](docs/deployment/tracking.md)。

## 比较改进方法

将下面的 `ACT_RUN` 换成训练输出的完整编号。依次核对选中的权重、回放四个候选检查点、检查五组策略、执行正式对照。

```bash
python main.py act check ACT_RUN
python main.py act curve ACT_RUN
python main.py ablate plan
python main.py ablate pilot ACT_RUN
python main.py ablate run ACT_RUN
```

| 策略 | 输入和动作执行 |
| --- | --- |
| SmolVLA | 使用原始输入，按固定步数执行动作 |
| ACT | 只使用双视角图像和本体状态 |
| 指令处理 | 将语义匹配的表达换成已知指令，不确定时保留原句 |
| 动作调度 | 根据移动幅度和夹爪动作决定何时重新观察 |
| 联合策略 | 同时启用指令处理和动作调度 |

每组在 4 个任务上分别测试原句、同义改写和减弱光照，每个条件使用相同的 15 个初态，共 900 回合。开发回合单独统计。详见[实验协议](docs/project/protocol.md)和[指标复算](docs/project/protocol.md#独立复算)。

需要保存选出的模型时，运行 `python main.py act save ACT_RUN outputs/runs/model`。加载方式见[策略接口](docs/project/policy.md)。

## 一次运行完整实验

环境准备好后，在干净的 Git 检出中运行以下命令。允许仅在本机修改 `configs/platform.yaml` 并保持未暂存。使用这条流程时无需逐条执行前面的训练和对照命令。

```bash
python main.py reproduce --plan
python main.py reproduce
```

`--plan` 只看预算。完整流程按基准、ACT 训练、候选验证、联调和正式消融顺序执行并逐段核验。中断后，在同一版本和配置下重新运行 `python main.py reproduce`。已完成的回合会跳过，训练从最近的完整检查点继续。

| 想做什么 | 运行命令 |
| --- | --- |
| 只跑到基准结束 | `python main.py reproduce --through benchmark` |
| 继续到 ACT 训练完成 | `python main.py reproduce --through training` |
| 只新增一个消融回合 | `python main.py ablate run ACT_RUN --limit 1` |
| 查看各步骤参数 | `python main.py --help`、`python main.py act train --help` |

训练示范、运行记录和独立归档路径由 [configs/paths.yaml](configs/paths.yaml) 管理。示范默认在 `data/libero/`。本地记录默认在 `outputs/runs/`，AutoDL 和 Colab 的批量结果分别写入数据盘和 Drive 项目目录。详见[迁移与恢复](docs/project/reproduction.md)。

## 本地测试

换台电脑开发只需克隆仓库并安装锁定依赖。Git 已带上两次基线回放、逐步动作、示范划分和一份含真实回合的评测样本，可直接在 CPU 上[离线核对](outputs/runs/reference/README.md)。继续之前的训练或批量评测时，还要[迁移对应归档](docs/project/reproduction.md)。

```bash
uv sync --locked --inexact
uv run --no-sync python main.py reproduce --plan
uv run --no-sync pytest -q
```

[环境部署](docs/deployment/index.md) · [工程结构](docs/project/architecture.md) · [策略输入输出](docs/project/policy.md) · [预实验记录](outputs/runs/reference/README.md) · [第三方来源与许可](SOURCES.md)
