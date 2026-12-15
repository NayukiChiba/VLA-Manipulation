# VLA Manipulation

在 LIBERO 中复现 [SmolVLA](https://huggingface.co/lerobot/smolvla_libero)，训练无语言 ACT，对比指令改写和动作调度对机械臂抓取的影响。

SmolVLA 在四套件基准中成功 **993/1,200（82.75%）**。另在四个任务上完成 900 个配对回合。指令改写条件下，基座、仅指令处理和组合策略分别成功 26、37、36 次，每组 60 次。[分条件结果](https://nayukichiba.github.io/VLA-Manipulation/project/experiments/protocol.html#measured) · [下载权重、逐回合记录与视频](https://github.com/NayukiChiba/VLA-Manipulation/releases/tag/reproduction-v1)

[项目文档](https://nayukichiba.github.io/VLA-Manipulation/project/) · [快速开始](./docs/project/usage/quickstart.md) · [命令速查](./docs/project/usage/commands.md) · [输出目录](outputs/README.md) · [环境部署](docs/deployment/index.md) · [SwanLab](https://swanlab.cn/@NayukiChiba/VLA-Manipulation)

## 一键复现

准备好 Git 和 [uv](https://docs.astral.sh/uv/)，已有仓库直接进入根目录。

```bash
git clone https://github.com/NayukiChiba/VLA-Manipulation.git
cd VLA-Manipulation
```

使用 Linux 单张 NVIDIA GPU。普通服务器保留默认配置。[AutoDL](docs/deployment/autodl.md) 在数据盘上运行，[Colab](docs/deployment/colab.md) 先挂载 Drive，再将 [configs/platform.yaml](configs/platform.yaml) 中的 `platform` 分别设为 `autodl` 或 `colab`。

```bash
uv run --no-project main.py reproduce --setup
```

自动安装依赖、准备模型和示范、自检并执行实验。默认跑 1,200 个基准回合、8,000 步 ACT 训练和 900 个受控回合，会长时间占用 GPU。中断后在同一版本、设备和归档上重跑这条命令即可[续跑](https://nayukichiba.github.io/VLA-Manipulation/project/usage/reproduction.html#resume)。

本机默认把单回合写到 `outputs/runs/episodes/`，批量评测写到 `outputs/runs/eval/`，ACT 断点写到 `outputs/runs/training/`，SwanLab 指标与回执写到 `outputs/runs/swanlab/`。云端批量归档的位置见[输出目录](outputs/README.md)。

默认串行评测。要在单卡上并行跑回合，启动前把 [configs/parallel.yaml](configs/parallel.yaml) 的 `enabled` 改为 `true`，建议先用 [2 个进程试跑](https://nayukichiba.github.io/VLA-Manipulation/project/control/configuration.html#parallel)。

**Mac 或无 GPU 电脑**只核对仓库样本。下列命令自动准备测试环境，使用 CPU，不启动仿真。

```bash
uv run --locked pytest -q tests/test_reference.py
```

<details>
<summary>分步运行与调试命令</summary>

只想分步操作时，执行 `uv run --no-project main.py download`，激活输出的 `venv`。完整复现会自动串联各阶段。`FIRST`、`SECOND` 是两次回放的编号，`ACT_RUN` 是训练编号。

| 用途 | 按需选用 |
| --- | --- |
| 单回合 | `python main.py baseline setup` · `python main.py baseline describe` · `python main.py baseline eval` |
| 对照回放 | `python main.py baseline verify FIRST SECOND` |
| 基准 | `python main.py baseline plan` · `python main.py baseline dev` · `python main.py baseline run` |
| 准备示范 | `python main.py act data prepare` · `python main.py act data check` |
| [ACT 数据加载测速](https://nayukichiba.github.io/VLA-Manipulation/project/control/act.html#benchmark) | `python main.py act benchmark` |
| 训练与续训 | `python main.py act train` · `python main.py act resume` |
| 选模与保存 | `python main.py act check ACT_RUN` · `python main.py act curve ACT_RUN` · `python main.py act save ACT_RUN outputs/runs/model` |
| 五组对照 | `python main.py ablate plan` · `python main.py ablate pilot ACT_RUN` · `python main.py ablate run ACT_RUN` |
| 看预算或用现有环境复现 | `python main.py reproduce --plan` · `python main.py reproduce` |

ACT 默认在训练进程内读取示范。多进程预取可按测速建议设置 [configs/act_loader.yaml](configs/act_loader.yaml) 的 `workers`，一张卡始终只训练一份模型。

[分阶段操作](./docs/project/usage/batch-commands.md) · [迁移与备份](https://nayukichiba.github.io/VLA-Manipulation/project/usage/reproduction.html#storage) · [日志和曲线](docs/deployment/tracking.md)

</details>

## 第三方来源与许可

模型与示范的版本由 [configs](configs/) 固定，Python 依赖由 [uv.lock](uv.lock) 锁定。项目代码、数据和预训练权重各自采用来源方标明的许可。

<details>
<summary>查看模型修订、示范划分、软件许可和文件摘要</summary>

### 模型

| 来源及固定版本 | 实验用途 | 来源声明 |
| --- | --- | --- |
| LeRobot [smolvla_libero](https://huggingface.co/lerobot/smolvla_libero/tree/1611e7bf8e0769ca05e39c7604fdee32a96dd82d) | [SmolVLA](https://arxiv.org/abs/2506.01844) 冻结推理，沿用上游预处理、状态和动作统计。上游已使用 LIBERO 训练 | 模型卡 Apache-2.0 |
| Hugging Face TB [SmolVLM2-500M-Video-Instruct](https://huggingface.co/HuggingFaceTB/SmolVLM2-500M-Video-Instruct/tree/4cde9d208e19519c36917aa170fffc7e381aa0ad) | 视觉语言骨干配置与分词器 | 模型卡 Apache-2.0 |
| Sentence Transformers [all-MiniLM-L6-v2](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/tree/1110a243fdf4706b3f48f1d95db1a4f5529b4d41) | 英语改写与训练指令的相似度检索，冻结编码器 | 模型卡 Apache-2.0 |
| TorchVision 0.29.2 [ResNet-18](https://docs.pytorch.org/vision/stable/models/generated/torchvision.models.resnet18.html) | 以 `ResNet18_Weights.IMAGENET1K_V1` 初始化 [ACT](https://arxiv.org/abs/2304.13705) 图像编码器，再与策略一同训练 | [代码为 BSD-3-Clause，预训练权重另受来源条款约束](https://github.com/pytorch/vision#pre-trained-model-license) |

SmolVLA 的 `model.safetensors` 在 Colab 读取的 SHA-256 为 `9a9f6413e42c0f332fccbce9a0dc796af2790f82cf002f791cdbf7e01e1afca8`。可用 `python main.py baseline describe` 对照。语言检索、约束检查和动作块执行长度由本项目控制，没有对 SmolVLA 更新梯度。ACT 不接收文本，按固定验证帧的动作误差选模。

### 示范与转换

- 原始示范来自 Liu 等人的 [LIBERO](https://arxiv.org/abs/2306.03310)。[原项目](https://github.com/Lifelong-Robot-Learning/LIBERO#license)对数据标注 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)，对代码标注 MIT。
- 使用 LeRobot 团队的 [LIBERO 转换版](https://huggingface.co/datasets/lerobot/libero/tree/a1aaacb7f6cd6ee5fb43120f673cebb0cfea7dd4)。该数据卡标注 Apache-2.0。保留两处署名与声明。
- 本项目按四套任务各自第 0 项的原始指令选出 165 条示范。按任务分层，种子 42，整条轨迹划分。训练集 131 条共 21,197 帧，验证集 34 条共 5,747 帧。解码两路 RGB，按帧对齐 8 维状态和 7 维动作，只从训练集计算状态与动作统计。无重标注。可用 `python main.py act data prepare` 重建。
- 划分清单 SHA-256 为 `aea898da314617bd4eb1551bfc54809db00eb8a3480499d02b589ef29b5fa212`。它标识划分与统计，不覆盖上游视频字节。轨迹分离不能证明测试任务对预训练模型未见。
- 场景与物体从 [LIBERO Assets](https://huggingface.co/datasets/lerobot/libero-assets/tree/0b3ea86be5fe169d0fd036ae63d1070ec09e90f6) 按固定修订加载，存放位置由 `configs/paths.yaml` 的 `assets_dir` 指定。

### 软件与复核样本

[LeRobot 0.7.1](https://github.com/huggingface/lerobot) 提供策略和环境接口，代码为 Apache-2.0。仿真依赖 [hf-libero 0.1.6](https://pypi.org/project/hf-libero/0.1.6/)（MIT）、[robosuite 1.4.0](https://github.com/ARISE-Initiative/robosuite/blob/v1.4.0/LICENSE)（MIT）和 [MuJoCo 3.3.7](https://github.com/google-deepmind/mujoco#license-and-disclaimer)（源码 Apache-2.0）。[SwanLab 0.10.7](https://github.com/SwanHubX/SwanLab)（Apache-2.0）与训练代码共用项目环境，离线复算无需账号。现场训练和历史记录的上传方式见 [SwanLab 指南](docs/deployment/tracking.md)。

[输出目录](outputs/README.md)保留两次开发回放、一个完整基准样本、配置摘要和[单任务示例](./docs/project/experiments/sample.md)。该示例包含同一基准批次 Spatial 任务 0 的 30 条数值摘要、初态 1 和 2 的原始视频及初态 1 的首末帧。原始示范、训练状态、外部权重和仿真资产库单独保存。完整复跑须按各自来源下载依赖。再利用权重或素材时请单独核对适用条款，不应将本项目的代码许可套用于全部资产。

</details>
