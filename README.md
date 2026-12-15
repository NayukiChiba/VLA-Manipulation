# VLA Manipulation

在 LIBERO 桌面仿真中复现 [SmolVLA](https://huggingface.co/lerobot/smolvla_libero)，训练不接收语言的 ACT 对照策略，比较指令改写和动作调度对机械臂操作的影响。

例如，把 “open the middle drawer of the cabinet” 换成 “Slide open the middle drawer of the cabinet”，保持场景和机器人初态不变，机械臂还能打开中间的抽屉吗？每个回合保存指令、动作、终止原因和视频，可以定位机械臂从哪一步开始偏离目标。

## 安装

安装 Git 和 [uv](https://docs.astral.sh/uv/)，进入项目根目录。

```bash
git clone https://github.com/NayukiChiba/VLA-Manipulation.git
cd VLA-Manipulation
```

训练和仿真使用 Linux x86_64、单张 NVIDIA GPU、580 或更新的驱动及 NVIDIA EGL。以下命令安装锁定的 Python 3.12 环境，下载模型与示范，并用一个预留回合检查渲染和推理。

```bash
uv run --no-project --python 3.12 main.py download
source .venv/bin/activate
```

已经准备好资源时，重新打开终端只需在仓库根目录激活环境。只想安装依赖时使用 `uv sync --locked --extra simulation`。

## 跑通 SmolVLA 基线

使用预训练权重执行一次抓取，无需先训练。

```bash
python main.py eval
```

终端会打印 `run_id`。在 `outputs/runs/<run_id>/` 中打开 `episode.mp4` 观看双视角回放，查看 `result.json` 和 `steps.jsonl` 核对结果与逐步动作。

完整基准覆盖空间、物体、目标和长序列四个套件。每套 10 个任务，每个任务用 3 个种子分别评测 10 个初态，共 1,200 回合。

```bash
python main.py study
```

首次运行会生成 `outputs/runs/studies/benchmark_*/plan.json`。中断后在相同代码、设备和配置下重跑同一命令，程序会校验并跳过已完成的回合。只想先试一个回合时，可用 `python main.py study --limit 1` 新增一个回合。

## 训练 ACT

ACT 读取外部相机、腕部相机和机械臂状态。训练集与验证集按示范轨迹划分，同一条轨迹不会跨集合。

```bash
python main.py prepare-data --check
python main.py train
```

默认训练 8,000 步，每 1,000 步保存一次状态，每 2,000 步在固定验证集上评估动作误差。中断后用 `python main.py train --resume` 恢复。训练结束时记录输出中的 `run`，对应 `outputs/runs/training/act_*/` 下的训练记录和选中权重。

## 比较改进方法

将下面的 `ACT_RUN` 换成训练输出的完整编号。第一条命令用独立初态检查五组策略，第二条执行正式对照。

```bash
python main.py ablate --act-run ACT_RUN --development
python main.py ablate --act-run ACT_RUN
```

| 策略 | 输入和动作执行 |
| --- | --- |
| SmolVLA | 使用原始输入，按固定步数执行动作 |
| ACT | 只使用双视角图像和本体状态 |
| 指令处理 | 将语义匹配的表达换成已知指令，不确定时保留原句 |
| 动作调度 | 根据移动幅度和夹爪动作决定何时重新观察 |
| 联合策略 | 同时启用指令处理和动作调度 |

每组在 4 个任务上分别测试原句、同义改写和减弱光照，每个条件使用相同的 15 个初态，共 900 回合。开发回合单独统计。详见[实验协议](docs/project/protocol.md)和[指标复算](docs/project/reproduction.md)。

## 本地测试

在无需仿真的独立开发环境中执行。普通同步会移除可选的 GPU 依赖。

```bash
uv sync --locked
uv run --no-sync python main.py reproduce --plan
uv run --no-sync pytest -q
```

[环境部署](docs/deployment/index.md) · [工程结构](docs/project/architecture.md) · [策略输入输出](docs/project/policy.md) · [预实验记录](outputs/runs/reference/README.md) · [第三方来源与许可](SOURCES.md)
