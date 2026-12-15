# VLA Manipulation

在 LIBERO 桌面仿真中复现 [SmolVLA](https://huggingface.co/lerobot/smolvla_libero)，训练不接收语言的 ACT 对照策略，比较指令改写和动作调度对机械臂操作的影响。

例如，把 “open the middle drawer of the cabinet” 换成 “Slide open the middle drawer of the cabinet”，保持场景和机器人初态不变，机械臂还能打开中间的抽屉吗？每个回合保存指令、动作、终止原因和视频，可以定位机械臂从哪一步开始偏离目标。

## 安装

安装 Git 和 [uv](https://docs.astral.sh/uv/)，进入项目根目录。

```bash
git clone https://github.com/NayukiChiba/VLA-Manipulation.git
cd VLA-Manipulation
```

开发机和训练机都可以运行以下命令。只想预览安装清单时，加上 `--dry-run`。

```bash
uv run --no-project --python 3.12 main.py download
source .venv/bin/activate
```

- **无 GPU 开发机**会安装基础依赖和开发工具，尝试安装完整仿真组。完整组失败时，继续分别尝试图表、数据、物理引擎和策略依赖。终端逐组列出成功项和失败项。SwanLab 和训练代码共用项目环境。无需下载权重和示范。
- **训练机**使用 Linux x86_64、单张 NVIDIA GPU、580 或更新的驱动及 NVIDIA EGL。满足条件时，默认继续下载模型和示范，用一个预留回合检查渲染和推理。只想装依赖可用 `download --deps-only`，之后用 `prepare` 单独准备资源。
- **只改代码或离线复核**可直接跳到[本地测试](#本地测试)，用轻量环境测试。Windows PowerShell 用 `.\.venv\Scripts\Activate.ps1` 激活环境。

## 跑通 SmolVLA 基线

使用预训练权重执行一次抓取，无需先训练。

```bash
python main.py baseline eval
```

终端会打印 `run_id`。在 `outputs/runs/<run_id>/` 中打开 `episode.mp4` 观看双视角回放，查看 `result.json` 和 `steps.jsonl` 核对结果与逐步动作。

完整基准覆盖空间、物体、目标和长序列四个套件。每套 10 个任务，每个任务用 3 个种子分别评测 10 个初态，共 1,200 回合。

```bash
python main.py baseline plan
python main.py baseline run
```

首次运行会生成 `outputs/runs/studies/benchmark_*/plan.json`。中断后在相同代码、设备和配置下重跑同一命令，程序会校验并跳过已完成的回合。只想先试一个回合时，可用 `python main.py baseline run --limit 1` 新增一个回合。

## 训练 ACT

ACT 读取外部相机、腕部相机和机械臂状态。训练集与验证集按示范轨迹划分，同一条轨迹不会跨集合。

```bash
python main.py data prepare
python main.py data check
python main.py act train
```

默认训练 8,000 步，每 1,000 步保存一次状态，每 2,000 步在固定验证集上评估动作误差。中断后用 `python main.py act resume` 恢复。训练结束时记录输出中的 `run`，对应 `outputs/runs/training/act_*/` 下的训练记录和选中权重。

训练和 SwanLab 共用 `.venv`。在不提交的 `.env` 中设置 `SWANLAB_API_KEY` 和 `WHU_SWANLAB_WORKSPACE` 后，训练自动记录每步损失、梯度范数和定期验证误差。缺少凭据时写入离线日志。在 [SwanLab 看板](https://swanlab.cn/@NayukiChiba/VLA-Manipulation) 按 `Platform-Model-Stage-Hash` 查找实验，例如 `AutoDL-SmolVLA-Benchmark-b6ca1929`。续训和补传见 [SwanLab 记录](docs/deployment/tracking.md)。

## 比较改进方法

将下面的 `ACT_RUN` 换成训练输出的完整编号。依次核对选中的权重、回放四个候选检查点、检查五组策略、执行正式对照。

```bash
python main.py act check ACT_RUN
python main.py act curve ACT_RUN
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

每组在 4 个任务上分别测试原句、同义改写和减弱光照，每个条件使用相同的 15 个初态，共 900 回合。开发回合单独统计。详见[实验协议](docs/project/protocol.md)和[指标复算](docs/project/reproduction.md)。

## 核验与导出

`baseline run` 和 `ablate run` 会打印各自的实验编号。将 `BENCHMARK` 和 `STUDY` 替换为对应编号，生成评测清单、统计图和带时间戳的回放。最后两条用于保存模型和独立复测。

```bash
python main.py audit outputs/runs/studies/BENCHMARK
python main.py audit outputs/runs/studies/STUDY
python main.py figures outputs/runs STUDY
python main.py media outputs/runs/studies/STUDY
python main.py act save ACT_RUN outputs/runs/model
python main.py verify-model outputs/runs/model --group combined
```

## 命令速查

在项目根目录运行 `python main.py --help` 查看全部命令，或用 `python main.py act train --help` 查看单个命令的选项。下表每行都省略了开头的 `python main.py`。方括号表示可选参数，大写参数请换成实际值。

| 命令与参数 | 作用和输出 | 运行条件 |
| --- | --- | --- |
| `download [--dry-run / --deps-only / --training]` | 默认按主机能力安装。三个选项互斥，分别表示预览、只装依赖、要求 GPU 准备通过 | uv，首次安装需联网 |
| `prepare` | 单独检查 CUDA 与渲染，准备权重和示范并验证预留回合 | GPU，已安装仿真组 |
| `baseline setup [--device cuda]` | 检查环境和双视角首帧 | 仿真环境 |
| `baseline eval [--device cuda]` | 运行一次基线并保存动作和视频 | 仿真环境 |
| `baseline verify FIRST SECOND` | 比对两次 `baseline eval` 的初态、轨迹和视频摘要 | 只读，两个运行编号 |
| `baseline describe` | 打印基座权重和处理器摘要 | 只读，已有模型缓存 |
| `data prepare` | 下载并解码四任务示范，生成轨迹划分和归一化统计 | 仿真依赖，可用 CPU |
| `data check` | 核对轨迹清单、数据类型与数组形状 | 只读，已有缓存 |
| `act train [--until STEP]` | 训练 ACT，STEP 为绝对步号，按 1,000 步对齐 | GPU，已有示范 |
| `act resume [--until STEP]` | 从最近的完整检查点继续 | GPU，已有训练记录 |
| `act check ACT_RUN` | 核对验证误差、选中权重文件和 SHA-256 | 只读，训练已完成 |
| `act curve ACT_RUN` | 在独立初态回放四个候选检查点，共 16 回合 | GPU，训练已完成 |
| `baseline plan` | 打印完整基准清单 | 只读，CPU |
| `baseline dev [--limit N]` | 在四套任务上各运行一个开发回合 | GPU |
| `baseline run [--limit N]` | 执行完整基准，N 限制本次新增回合 | GPU |
| `audit DIR [--progress]` | 核验归档，完整时复算指标。加 `--progress` 可查看未完成的清单 | 只读，CPU |
| `check-language` | 检查改写匹配和冲突回退，保存逐条诊断 | CPU，已有示范和 MiniLM |
| `check-schedule DIR` | 从四个开发回合分析动作块何时提前结束 | CPU，已有开发记录 |
| `ablate plan` | 打印全部受控样本 | 只读，无需权重 |
| `ablate pilot ACT_RUN [--limit N]` | 用开发初态联调 60 回合 | GPU |
| `ablate run ACT_RUN [--limit N]` | 用配对初态正式评测 900 回合 | GPU |
| `reproduce [--through STAGE] [--plan]` | 从基准开始串行执行，复用核验通过的结果 | GPU，计划只读 |
| `act save ACT_RUN MODEL_DIR` | 将验证集选出的 ACT 权重、统计量和策略配置写入指定目录 | 已训练并准备好模型缓存 |
| `verify-model MODEL_DIR [--group GROUP]` | 用导出的策略运行独立开发回合并保存视频 | GPU |
| `serve MODEL_DIR [--group GROUP]` | 从标准输入逐行读取观测，返回动作块 | GPU，[请求格式](docs/project/policy.md) |
| `figures ROOT STUDY` | 生成六张统计图、逐回合表和评测清单 | 已完成基准、训练、曲线和对照 |
| `media DIR [--development]` | 生成关键帧和视频，开发模式只预览开发回合 | 已有回放，须安装媒体依赖 |
| `track KIND SOURCE [--online]` | 生成指标序列，默认离线，显式指定后上传 | [SwanLab 记录](docs/deployment/tracking.md) |

- `FIRST` 和 `SECOND` 是 `baseline eval` 打印的运行编号。`ACT_RUN` 是 `act train` 返回的 `act_…` 编号。`MODEL_DIR` 是自行指定的推理目录。
- `ROOT` 默认为 `outputs/runs`，包含 `studies/` 和 `training/`。`STUDY` 是 `controlled_…` 目录名。`DIR` 是包含 `plan.json` 的完整实验目录路径。
- `GROUP` 可选 `act`、`smolvla`、`combined`，默认 `combined`。`KIND` 可选 `language`、`training`、`benchmark`、`controlled`，`SOURCE` 为指令测试 JSON 或对应运行目录。
- `STAGE` 按执行顺序为 `benchmark`、`training`、`curve`、`pilot`、`controlled`。省略时执行到最后。只想看预算，用 `--plan`，无需 GPU。

## 一次运行完整实验

环境准备好后，在干净的 Git 检出中运行以下命令。使用这条流程时无需逐条执行前面的训练和对照命令。

```bash
python main.py reproduce --plan
python main.py reproduce
```

示范缓存、运行记录和独立归档路径由 [configs/paths.yaml](configs/paths.yaml) 管理。默认使用项目相对路径。换机器后可以仅在本地创建 `configs/paths.local.yaml` 覆盖路径。详见[迁移与恢复](docs/project/reproduction.md)。

## 本地测试

换台电脑开发只需克隆仓库并安装锁定依赖。Git 已带上两次基线回放、逐步动作、示范划分和一份含真实回合的评测样本，可直接在 CPU 上[离线核对](outputs/runs/reference/README.md)。继续之前的训练或批量评测时，还要[迁移对应归档](docs/project/reproduction.md)。

```bash
uv sync --locked --inexact
uv run --no-sync python main.py reproduce --plan
uv run --no-sync pytest -q
```

[环境部署](docs/deployment/index.md) · [工程结构](docs/project/architecture.md) · [策略输入输出](docs/project/policy.md) · [预实验记录](outputs/runs/reference/README.md) · [第三方来源与许可](SOURCES.md)
