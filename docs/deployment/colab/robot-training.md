# 运行 SmolVLA 与训练 ACT

完成挂载并选择 Colab 后，可以[一键复现](../../project/usage/quickstart.md#gpu)。本页按步骤说明如何分别检查环境、运行基线和训练 ACT。

这页使用当前版本的 `main.py`。前提是已[连接空闲 GPU](./connect-gpu.md#host)，并在同一运行时[验证 Drive 读写](./mount-drive.md#probe)。首次安装要能访问 GitHub、Python 包源、Hugging Face 和视觉骨干权重的下载地址。所有命令在 **Colab 端**运行。

## 1　在临时磁盘安装 {#install}

首次部署时克隆到 `/content`。已有检出直接进入该目录核对提交。要恢复已有批次，先按[重连步骤](./resume-training.md#reconnect)取得原提交，避免把新版本的结果写入旧归档。

```bash
set -e
cd /content
git clone https://github.com/NayukiChiba/VLA-Manipulation.git
```

确认运行时有 uv。若 `uv --version` 找不到命令，先用运行时系统 Python 执行 `python -m pip install uv`，然后重新检查。选择平台后先预览安装计划。

```bash
set -e
cd /content/VLA-Manipulation
uv --version
git rev-parse HEAD
printf 'platform: colab\n' > configs/platform.yaml
git status --short
uv run --no-project --python 3.12 main.py download --dry-run
```

记录完整提交号。仅 `configs/platform.yaml`、`configs/parallel.yaml` 和 `configs/act_loader.yaml` 可有未暂存的修改。默认预览应出现以下三行。

```text
platform=colab
venv=/content/py-env/VLA-Manipulation
archive=/content/drive/MyDrive/VLA-Manipulation/outputs
```

手动隔离的实验还会在 `archive` 末尾看到独立子目录。若指向仓库的 `outputs/runs` 或意外的虚拟环境，先核对 `VLA_PLATFORM`、`UV_PROJECT_ENVIRONMENT`、`VLA_ARCHIVE_DIR` 及 [`paths.local.yaml`](../../project/control/configuration.md#paths)。修正后在新进程重复预览。

确认目录和磁盘容量后执行严格安装。这个命令会真正下载资产并跑一个预留回合。只想验证能否安装 Python 包时可把 `--training` 换成 `--deps-only`，此分支不会核对 Drive、下载示范或启动模型。

```bash
set -e
cd /content/VLA-Manipulation
uv run --no-project --python 3.12 main.py download --training
```

### 确认安装结果 {#preflight}

检查命令最后一段 JSON。程序先测试 CUDA 张量和 NVIDIA 离屏渲染，再执行一次 SmolVLA，最后核对示范、指令检索和 ACT 的 ResNet18 初始权重。详细调用顺序见[资源自检](../index.md#resources)。

| 先看哪个字段 | 可继续的条件 | 不满足时如何定位 |
| --- | --- | --- |
| `device.gpu`、`device.renderer` | 使用申请到的 GPU，渲染器对应 NVIDIA | 若出现 `llvmpipe`、`ValueError: Key backend` 或 EGL 报错，先查平台，再单独运行 [GPU 验证 notebook](./notebooks.md#gpu) |
| `run`、`reason`、`smolvla` | 预留初态 0 已有回合编号、终止原因与模型摘要 | 进入该编号的目录看录像和记录。任务超时可以生成有效回合，加载或渲染报错则需排查 |
| `dataset` | 165 条轨迹，26,944 帧，清单 SHA-256 与训练配置相同 | 先查临时盘容量，再查[缺失或损坏的数组](../../project/control/dataset.md#errors) |
| `language`、`backbone` | 正例全部命中，误替换为 0，有视觉骨干摘要 | 检查检索器或预训练权重是否完整下载 |

[`scripts.configure_platform`](https://github.com/NayukiChiba/VLA-Manipulation/blob/main/scripts/__init__.py) 先校验目录，再给运行进程设置 `MUJOCO_GL=egl`、`MPLBACKEND=Agg`，用 `scripts/nvidia-egl.json` 指定 NVIDIA EGL。这样可以避开 notebook 内核的交互绘图后端，无需改动系统的 EGL 文件。自检完成时 ACT 尚未训练。

### 打开项目终端 {#activate}

在同一个终端执行下列准备命令，后续代码块都沿用这个目录和解释器。在 notebook 里，每个新的 Bash 单元都要把 `%%bash` 放在首行，再重复前 3 行命令。单元中使用的运行编号也要在该单元内赋值。若预览打印了自定义 `venv`，使用相应的激活路径。

```bash
set -e
cd /content/VLA-Manipulation
source /content/py-env/VLA-Manipulation/bin/activate
python -V
python -c "import sys; print(sys.executable)"
python main.py reproduce --plan
```

解释器应属于项目的 Python 3.12 环境。记录计划里的 `versions.benchmark` 与 `versions.benchmark_signature`。默认预算为 1,200 个基准回合、8,000 次 ACT 更新、16 个候选回放、60 个联调回合和 900 个正式对照回合。`--plan` 只显示预算，随时可重查。

## 2　从首帧到两次独立评测 {#runs}

先单独运行 `setup`。用 Colab 文件面板打开 `outputs/runs/episodes/<run_id>/initial.png`，核对外部相机和腕部相机画面。准备完成后，用两个独立的 Python 进程运行相同配置的完整回合。

```bash
python main.py baseline setup
```

```bash
python main.py baseline eval
python main.py baseline eval
```

记下最后两次返回的不同 `run_id`。逐个打开对应的 `episode.mp4`，确认 `result.json` 中的 `steps` 等于 `steps.jsonl` 行数，`frames` 等于 `steps + 1`。将下列占位符替换为两个编号，**只填编号，不填目录**。

```bash
python main.py baseline verify FIRST_EVAL_RUN_ID SECOND_EVAL_RUN_ID
```

命令会检查回合条件和日志，输出 `same_initial_images`、`same_initial_state`、`first_different_step` 和 `same_video`。有差异时保留两个原始记录，按[定位首次差异](../../project/control/baseline.md#verify)逐步看动作。此时文件仍在临时盘。准备离开前先[同步两个回合](./resume-training.md#mirror)。

## 3　用四个开发回合验证续跑 {#batch}

先在四个套件各运行一个开发回合，再重复同一命令。开发回合用初态 46，单回合检查用初态 0，两者均不计入正式基准。

```bash
python main.py baseline dev
python main.py baseline dev
```

两次输出应指向同一个 `dev_…` 目录。四个 ZIP 均通过校验时，第二次返回 `completed=0`、`resumed=4`、`total=4`。到这里可以结束环境验证。要正式启动四套件基准，再执行以下命令。

```bash
python main.py baseline run --limit 10
```

记录终端中的 `study=benchmark_… commit=…`。每次调用最多**新增** 10 个回合。Drive 中已验证的包会跳过。希望分段时重复同一命令，想跑完剩余清单时用 `python main.py baseline run`。全局进度按[实际归档](./resume-training.md#batch)核对，首段十个回合只覆盖一个任务。

## 4　准备 ACT 示范并保存第一个断点 {#act}

`download --training` 已经完成示范准备。先只读检查训练输入，确认摘要一致后再开始。若只安装过依赖，先完成[严格自检](#install)。

```bash
python main.py act data check
```

如果重新挂载后发现当前临时盘缺少数组，可以显式运行下列两行。已通过检查的机器跳过这一步。`prepare` 会重新准备示范，执行时确保没有进程正读取同一目录。

```bash
python main.py act data prepare
python main.py act data check
```

要在线查看训练曲线，先做 [SwanLab 凭据预检](../tracking.md#credentials)。默认 `training_mode: auto` 在凭据不全时使用离线记录。当前版本的 `baseline run` 只写评测归档，训练损失从 ACT 第一次参数更新时开始记录。

以下命令仅用于**首次启动该训练计划**。已经有相同训练编号时，改走[断点续训](./resume-training.md#act)。

```bash
python main.py act train --until 1000
```

记下 `act_…` 编号和 `checkpoint 1000` 后的摘要。第 1,000 步在 Drive 的 `outputs/training/act_…/` 写出 `step_01000.json` 及配套 `.pt`。默认第 2,000 步才产生第一份验证候选。按[断点核对与恢复](./resume-training.md#act)验证后，执行 `act resume --until 2000` 接着训练。全部更新和选模见 [ACT 训练说明](../../project/control/act.md#check)。

## 5　运行完整流程 {#pipeline}

如果希望程序自动组织各阶段，可以在资源自检后直接使用 `reproduce`。它会按当前提交和配置从基准开始，核对已有归档，按阶段继续。先用计划确认预算，准备好持续运行时再选一行执行。

| 目标 | 在已激活的项目终端执行 |
| --- | --- |
| 查看签名与预算 | `python main.py reproduce --plan` |
| 完成并核验基准 | `python main.py reproduce --through benchmark` |
| 在基准之后完成 ACT 训练 | `python main.py reproduce --through training` |
| 继续至候选回放、联调和正式对照全部结束 | `python main.py reproduce` |

训练完成后也可按[受控评测协议](../../project/experiments/protocol.md)分别执行 `act curve`、`ablate pilot` 与 `ablate run`。即使启用[并行评测](../../project/control/configuration.md#parallel)，同一批次也只启动一条命令，避免手动命令和完整流程同时写入同一归档。
