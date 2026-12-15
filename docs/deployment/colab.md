# Google Colab 部署

本页从新建 GPU 会话开始，走一遍挂载 Drive、安装、运行、归档和恢复。**本机终端**负责申请会话和授权，**Colab 终端**在 GPU 主机上执行项目命令。已有会话时直接核对会话名和挂载状态，避免重复申请。

## 1　创建会话并挂载 Drive {#mount}

### 用本机 Colab CLI

本机已安装 CLI 时跳过第一行。以下示例的会话名为 `vla-demo`，接入已有会话时把后续命令中的名称改为实际值。

```bash
uv tool install google-colab-cli
colab sessions
```

仅在没有可用会话、且已确认 GPU 额度时才执行创建命令。这里显式选择 T4。

```bash
colab new -s vla-demo --gpu T4
```

创建成功后，立即在**本机**执行挂载命令。按终端提示在浏览器中授权，回到终端完成确认，等到出现挂载成功提示。授权只在本机完成，不要把授权信息写入 notebook 或聊天记录。

```bash
colab drivemount -s vla-demo /content/drive
```

再次用 `colab sessions` 核对目标会话。需要交互式终端时，在支持 SSH 的 CLI 环境中连接到这个已存在的会话。

```bash
colab ssh -s vla-demo
```

### 直接使用 Colab notebook

如果已在网页上选择 GPU，可在该运行时的 Python 单元格中挂载 Drive。已用 CLI 挂载同一个运行时，跳过这个单元格。

```python
from google.colab import drive

drive.mount("/content/drive")
```

下面的 Bash 代码均在 **Colab 端**执行。使用 notebook 时，在单元格首行加 `%%bash`。每个 Bash 单元都是新的 shell，跨单元格请重复进入仓库并激活环境。不要在 GPU 计算过程中更换解释器、重装软件或运行额外探针。

## 2　检查存储隔离 {#storage}

首次使用时，在 Google Drive 的“我的云端硬盘”内建立 `VLA-Manipulation` 文件夹，放入一个说明用途的普通文本文件 `README.txt`。以后沿用这个标志。先确认真实挂载，再执行下列只读检查。创建一个名字叫 `drive` 的普通文件夹无法通过挂载检查。

```bash
set -e
nvidia-smi --query-gpu=name,driver_version,memory.total --format=csv,noheader
mountpoint /content/drive
test -d /content/drive/MyDrive
test -f /content/drive/MyDrive/VLA-Manipulation/README.txt
df -h /content /content/drive
```

如需验证写入，使用 [`tests/colab/test_drive_mount.ipynb`](https://github.com/NayukiChiba/VLA-Manipulation/blob/main/tests/colab/test_drive_mount.ipynb)。已在本机克隆仓库的 CLI 用户可从**本机仓库根目录**提交这个探针。它只在项目目录独占创建一个随机文件，写入、读回并清理，成功时输出“项目目录读写通过”。

```bash
set -e
probe_dir=$(mktemp -d)
cp tests/colab/test_drive_mount.ipynb "$probe_dir/"
colab exec -s vla-demo -f "$probe_dir/test_drive_mount.ipynb"
```

CLI 可能在输入文件旁生成带执行结果的笔记本，所以上例使用本机临时副本。检查结果后仅在本机保留需要的记录，不要提交输出。

| 位置 | 保存内容 | 运行时回收后 |
| --- | --- | --- |
| `/content/VLA-Manipulation/` | 源码、`data/libero/` 示范、`data/simulator/` 仿真配置 | 重新取得原提交并准备数据 |
| `/content/py-env/VLA-Manipulation/` | Python 3.12 和项目依赖 | 按锁文件重建 |
| 仓库内的 `outputs/runs/<run_id>/`、`configs/snapshots/<run_id>/` | 单回合回放、动作、摘要与配置 | 按[第 5 节](#mirror)单独同步才能保留 |
| Drive 项目的 `outputs/studies/`、`outputs/training/` | 批量清单、回合包、ACT 断点与权重 | 使用相同归档、版本和设备条件核验后恢复 |
| 仓库内的 `outputs/runs/audits/`、`outputs/runs/tracking/` | 全流程核验摘要与实验跟踪记录 | 需要时另行保留经过检查的文件 |

全程只向 `/content/drive/MyDrive/VLA-Manipulation/` 写入项目归档。不要批量同步 Drive 根目录，也不要复制 `.env`、CLI 状态、整套 Python 环境或含本机路径的仿真配置。

## 3　在临时磁盘安装 {#install}

以下步骤回到 **Colab 终端**。首次克隆时执行以下代码。若已有项目，进入原目录核对 `git rev-parse HEAD` 即可。缺少 uv 时可在运行时的系统 Python 中先执行 `python -m pip install uv`，之后项目依赖统一交给 `download`。

```bash
set -e
cd /content
git clone https://github.com/NayukiChiba/VLA-Manipulation.git
cd VLA-Manipulation
printf 'platform: colab\n' > configs/platform.yaml
uv --version
uv run --no-project --python 3.12 main.py download --dry-run
```

预览输出应包含以下三行。若 `archive` 指向了 `/content/VLA-Manipulation/outputs/runs`，请先检查平台设置与环境覆盖。预览成功仅说明安装计划可解析。

```text
platform=colab
venv=/content/py-env/VLA-Manipulation
archive=/content/drive/MyDrive/VLA-Manipulation/outputs
```

确认 Drive 已挂载且容量充足，再执行严格安装。该命令会运行一个保留初态的单回合，并准备示范和模型。只想装依赖时改用 `--deps-only`，它不会检查 Drive 或准备模型。

```bash
set -e
cd /content/VLA-Manipulation
uv run --no-project --python 3.12 main.py download --training
source /content/py-env/VLA-Manipulation/bin/activate
python -V
python main.py reproduce --plan
```

### 平台脚本检查什么

- [`scripts/colab/__init__.py`](https://github.com/NayukiChiba/VLA-Manipulation/blob/main/scripts/colab/__init__.py) 的 `drive_root()` 检查真实挂载点、项目目录和 `README.txt`，拒绝指向其他位置的链接。`configure()` 要求仓库位于临时磁盘且在挂载点之外，批量结果位于 Drive 项目专属目录内。
- [`scripts/__init__.py`](https://github.com/NayukiChiba/VLA-Manipulation/blob/main/scripts/__init__.py) 的 `configure_platform()` 在子进程中使用 `MUJOCO_GL=egl`、`MPLBACKEND=Agg` 和 `scripts/nvidia-egl.json`。这既避免依赖内核中的 Matplotlib 交互插件，也将 EGL 指向 NVIDIA 驱动，不需要修改系统的供应商配置。
- 对照[完整资源检查](./index.md#resources)查看 `device.renderer` 和 `run`。历史 T4 环境的系统 Python 是 3.13.18，项目解释器是 3.12，渲染器记录为 `Tesla T4/PCIe/SSE2`。可在安装后用 [`tests/colab/test_gpu.ipynb`](https://github.com/NayukiChiba/VLA-Manipulation/blob/main/tests/colab/test_gpu.ipynb) 独立验证 CUDA 张量运算与离屏渲染。

## 4　执行两次单回合 {#runs}

在同一台 GPU 上以相同配置创建两个独立进程。`setup` 用于检查首帧，记录后两条 `eval` 打印的两个不同 `run_id`。

```bash
set -e
cd /content/VLA-Manipulation
source /content/py-env/VLA-Manipulation/bin/activate
python main.py baseline setup
python main.py baseline eval
python main.py baseline eval
```

打开 `outputs/runs/<run_id>/initial.png` 和 `episode.mp4`，确认两个视角均可见。`result.json` 的 `steps` 应与 `steps.jsonl` 的行数一致，`frames` 应等于 `steps + 1`。核对方式见[基线验收](./index.md#baseline)。

## 5　将单回合同步至 Drive {#mirror}

将下面两行的示例值替换为**本次**的两个 `eval` 编号。随仓库的两次 T4 回放只包含结果、动作和视频，可用来运行 `baseline verify`。它们缺少首末帧、初态文件与配置快照，不能直接用于下方的 14 文件同步。在同一 Bash 会话中完成变量赋值和操作。`baseline verify` 检查两个回合的输入、日志和视频，若发现轨迹差异，应保留并查看 `first_different_step`。

```bash
set -e
cd /content/VLA-Manipulation
source /content/py-env/VLA-Manipulation/bin/activate
first=FIRST_EVAL_RUN_ID
second=SECOND_EVAL_RUN_ID
python main.py baseline verify "$first" "$second"
python -m scripts.colab.archive "$first" "$second"
```

[`scripts/colab/archive.py`](https://github.com/NayukiChiba/VLA-Manipulation/blob/main/scripts/colab/archive.py) 的 `mirror()` 只同步以下文件。它要求运行目录与快照目录都在仓库内，复制时保留相对位置，目标已有同名文件就逐字节比较。两次回合共检查 14 个文件。

```text
outputs/runs/<run_id>/
├── initial.json
├── initial.png
├── result.json
├── steps.jsonl
├── episode.mp4
└── terminal.png
configs/snapshots/<run_id>/config.json
```

成功时检查 `verified_files` 是否为 `14`，核对返回的 `runs` 和 `reasons`。这个脚本不会上传整批实验。执行 `baseline run`、`act train` 或 `reproduce` 时，批量结果由程序直接写到已校验的 `archive_dir`。在仓库的 `outputs/runs/studies/` 看到 `plan.json`，仍需到 Drive 归档下确认实际回合包。

### 新会话恢复两次单回合

重新挂载、检查项目标志、取得原版本并激活环境。在同一终端设置先前保存的 `first` 和 `second`，确认 Drive 是来源。需要从 Drive 拷回时先执行带 `--restore` 的命令，再做本地复核。

```bash
python -m scripts.colab.archive "$first" "$second" --restore
python main.py baseline verify "$first" "$second"
```

若报告“归档冲突”，保留两边原件，先核对运行编号、提交和文件摘要。不要覆盖同名文件或把 `setup` 的编号传给同步脚本。

## 6　当前版本中断后如何继续 {#resume}

1. 确认原会话已停止写入。Colab 的 `reproduce` 使用临时磁盘上的 `/content/vla-manipulation.lock`，不能协调另一台主机，也不能阻止单独启动训练或基准命令。
2. 新会话重复挂载与环境准备，在相同提交上使用原平台配置，核对模型版本、种子、设备和 `archive`。如果分配到了不同的卡，为新批次独立建档，保留原记录。Colab 不执行 AutoDL 的 GPU 设备绑定。
3. 查看 `python main.py reproduce --plan`。核对输出的基准签名和原 `plan.json`，确认同一执行版本后才恢复。`python main.py reproduce --through benchmark` 验收至基准结束，`python main.py reproduce` 依次执行全部阶段。
4. 已有回合包需通过清单归属和文件摘要校验才会跳过。缺失的回合重新执行，损坏的包会报错。训练恢复需要完整索引、模型、优化器和随机数状态。迁移细节见[运行与复现](../project/reproduction.md)。

| 常见现象 | 先做的检查 |
| --- | --- |
| `请先挂载 Drive` | 确认本机 `colab sessions` 中的会话名、`mountpoint /content/drive` 结果和项目 `README.txt`。重新授权后再试 |
| `请从 Colab 临时磁盘上的仓库运行` | 检查 `pwd`，将 Git 检出放回 `/content` 下且在 `drive` 之外 |
| 提示找不到 Python 包 | 检查同一 Bash 单元中是否已激活目标环境。系统内核安装的包和项目虚拟环境相互独立 |
| `ValueError: Key backend` 或渲染器为 `llvmpipe` | 先核对 `platform: colab` 和 `scripts/nvidia-egl.json`，再在新进程执行 GPU 探针。确认 NVIDIA 渲染通过后再计时 |
| 运行时回收后只找得到回合 ZIP | 已完成的批量包按归档恢复。单回合另查 Drive 中 `outputs/runs` 与 `configs/snapshots` 是否执行过同步 |

## 仅恢复历史 T4 预实验 {#reproduce}

新实验无需以下步骤。历史批次使用 `configs/experiments/preliminary.yaml`，[`notebooks/colab/main.ipynb`](https://github.com/NayukiChiba/VLA-Manipulation/blob/main/notebooks/colab/main.ipynb) 也固定到早期基准提交 `0f304fc`。旧 notebook 的安装单元使用同一虚拟环境目录，避免与当前版实例混跑。正式单卡批次另见 [AutoDL 冻结版本](./local-gpu.md#frozen)。

在已挂载 Drive、设置 `platform: colab`、激活环境的主线仓库获取合并前的基准提交，先检查预实验计划。

```bash
git fetch origin refs/pull/5/head
VLA_STORAGE_BACKEND=colab VLA_EXPERIMENT=preliminary python main.py reproduce --plan
```

预期基准签名以 `df9d250036fed68d` 开头，预期 ACT 训练编号为 `act_016775eb06a99149`。以下数字均为计划预算。只有在接续该批次且确认设备、版本和归档一致后，才去掉命令末尾的 `--plan`。用 `--through` 指定最后执行的阶段，默认到 `controlled`。

| 阶段 | 冻结提交 | 验收内容 |
| --- | --- | --- |
| `benchmark` | `0f304fc` | 四套件共 1,200 个回合，复核[完整清单](../project/protocol.md#独立复算) |
| `training` | `3ca7d5c` | 核对 165 条示范，训练至 1,000 步，再从独立进程恢复至 8,000 步 |
| `curve` | `548989d` | 每个候选权重 4 个开发回合 |
| `pilot` | `548989d` | 60 个开发回合，核对配对条件 |
| `controlled` | `548989d` | 900 个对照回合，每个完整块含 15 个包 |

程序在 `outputs/runs/worktrees/<提交号>` 下创建三个独立检出，训练与配对共用本机 `data/libero/` 的示范。不要在冻结检出中写入 `.env` 或修改代码。每个阶段验收后再启动下一个。

**已验证范围**　历史 T4 运行时完成过 Drive 读写、独立目录双向复核、GPU 探针和策略评测。上述操作分开验证。完整 notebook 串行重跑和更换运行时后的恢复仍需在目标会话验证。
