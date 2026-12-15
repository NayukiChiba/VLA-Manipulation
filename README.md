# VLA Manipulation

在 LIBERO 桌面仿真中复现 [SmolVLA](https://huggingface.co/lerobot/smolvla_libero)，测试机械臂能否听懂同一条指令的不同说法。例如，把 “open the middle drawer of the cabinet” 换成 “Slide open the middle drawer of the cabinet”，保持抽屉位置和机器人初态不变，比较机械臂是否仍能打开中间的抽屉。

项目提供预训练策略评测、无语言 ACT 训练和五组对照实验。每个回合保存输入指令、动作、终止原因和视频，可从失败画面追查到对应的控制步。

## 安装

安装 [uv](https://docs.astral.sh/uv/) 和 Git。在 AutoDL 上先进入数据盘 `/root/autodl-tmp`，再完整克隆仓库。

```bash
git clone https://github.com/NayukiChiba/VLA-Manipulation.git
cd VLA-Manipulation
```

**在普通电脑上查看实验设计**，运行下面两条命令。只安装 Python 3.12 开发依赖，无需显卡、模型权重或云端账号。

```bash
uv sync --locked
VLA_EXPERIMENT=autodl uv run --no-sync python main.py reproduce --plan
```

输出列出实验版本和各项预算。可以直接查看[两次单回合记录、示范划分和语言测试](outputs/records/README.md)，或运行 `uv run --no-sync pytest -q` 检查代码。

**在 GPU 上跑基线和训练**，使用 Linux x86_64 单卡、NVIDIA 驱动 580 或更新版本及 NVIDIA EGL。以下示例使用 AutoDL 的目录布局，已在 24 GB RTX 4090 D 上跑通单回合。安装前请核对[存储路径、显卡与磁盘空间](docs/deployment/local-gpu.md)。

```bash
export VLA_EXPERIMENT=autodl
uv run --no-project --python 3.12 main.py download --training
source .venv/bin/activate
```

安装命令会检查 CUDA 和双相机渲染，下载指定版本的模型、场景与示范，执行一次预留回合并校验视频。重新打开终端后，进入仓库，重新执行 `export` 和 `source` 两行即可。普通 `uv sync` 会移除 GPU 可选依赖。

## 跑通 SmolVLA 基线

在准备好的 GPU 环境中，用公开权重执行一个抓取任务，无需训练。

```bash
python main.py eval
```

终端会打印 `run_id`。打开 `outputs/runs/<run_id>/episode.mp4` 查看机械臂的动作，查看同目录的 `result.json` 和 `steps.jsonl` 核对结果与逐步日志。这个回合使用预留初态，单独验证流程。

要测量基线成功率，执行完整基准。以下命令在本地缓存齐备后运行。

```bash
export HF_HUB_OFFLINE=1
python main.py reproduce --through benchmark
```

基准覆盖空间、物体、目标和长序列四个套件。每套 10 个任务，每个任务用 3 个种子分别评测 10 个初态，共 1,200 回合。超时计为失败，执行异常单独记录。

## 训练 ACT 与比较改进方法

```bash
python main.py reproduce
```

可以直接从头执行，也可以接着上面的基准继续。程序校验已有回合，训练一个只看图像与机器人状态的 ACT 策略（8,000 步），检查候选权重，再运行下列五组对照。

| 策略 | 与基线的区别 |
| --- | --- |
| SmolVLA | 直接使用输入指令，按固定步数执行动作 |
| ACT | 使用四个任务的示范训练，不接收语言 |
| 指令处理 | 匹配熟悉的指令表达，匹配不确定时保留输入 |
| 动作调度 | 根据动作变化决定何时重新观察 |
| 联合策略 | 同时启用指令处理与动作调度 |

每组在 4 个任务上测试原句、同义改写和减弱光照，每个条件使用相同的 15 个初态，共 900 回合。检查点测试和开发联调单独统计。详见[实验设计与指标](docs/project/protocol.md)。

## 查看结果与断点恢复

AutoDL 的正式归档在 `/root/autodl-tmp/VLA-Manipulation-archive/outputs/`。其中 `studies/` 保存实验清单和回合包，`training/` 保存训练日志与检查点。以下命令只检查基准进度。

```bash
root=/root/autodl-tmp/VLA-Manipulation-archive/outputs
python main.py audit "$root/studies/benchmark_b6ca1929ef97b1f5" --progress
```

中断后在同一台机器上恢复原环境，重新运行 `python main.py reproduce`。同一时间只运行一个实验进程。完整实验仍在执行，正式成功率与[下载复核包](docs/project/reproduction.md)将在全量检查后提供。

[运行环境](docs/deployment/index.md) · [策略输入输出](docs/project/policy.md) · [工程结构与命令](docs/project/architecture.md) · [实验结果复核](docs/project/reproduction.md) · [第三方来源与许可](SOURCES.md)
