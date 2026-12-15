# Notebook 验证与历史预实验

仓库里有两份独立检查和一份早期评测 notebook。**新实验只需按需执行前两份。** 当前版的 SmolVLA、ACT 和五组评测使用[项目终端命令](./robot-training.md)，也能放进同一运行时的 Bash 单元。

| 从仓库根目录打开 | 何时运行 | 读取和写入范围 |
| --- | --- | --- |
| [`tests/colab/test_drive_mount.ipynb`](https://github.com/NayukiChiba/VLA-Manipulation/blob/main/tests/colab/test_drive_mount.ipynb) | 授权后，下载依赖前 | 只在专用 Drive 目录写入、读回并删除一个随机文件 |
| [`tests/colab/test_gpu.ipynb`](https://github.com/NayukiChiba/VLA-Manipulation/blob/main/tests/colab/test_gpu.ipynb) | 已装仿真依赖，GPU 空闲时 | 在临时盘写 EGL 配置，调用项目 Python 测试 CUDA 和渲染 |
| [`notebooks/colab/main.ipynb`](https://github.com/NayukiChiba/VLA-Manipulation/blob/main/notebooks/colab/main.ipynb) | 复核冻结的 T4 预实验 | 固定代码与安装目录，只执行早期 SmolVLA 四套件清单 |

## 当前版如何运行单元格 {#current}

先[连接同一台远端 GPU](./connect-gpu.md#notebook)。网页或 VS Code 用户可直接打开对应文件，逐个执行代码单元。CLI 用户从**本机仓库根目录**调用 `colab exec -s 会话名 -f 文件名`。连接方式任选一种，避免同时执行两个 notebook。

### 挂载与写入 {#drive}

1. 新会话先按[挂载步骤](./mount-drive.md#authorize)完成授权。读写检查 notebook 不会主动弹出 Drive 授权。
2. 执行 `test_drive_mount.ipynb` 第 2 个单元。这是文件中唯一的代码单元。收到“项目目录读写通过”后，才继续[准备项目环境](./robot-training.md#install)。
3. 出现“请先在本机执行 colab drivemount”时，重新核对运行时和挂载点。“核对 Drive 项目标志文件”表示要检查 `MyDrive/VLA-Manipulation/README.txt`。本机 CLI 的临时副本示例见[挂载检查](./mount-drive.md#probe)。

### GPU 与 EGL {#gpu}

执行 `test_gpu.ipynb` 第 2 个单元。这个单元使用固定的 `/content/py-env/VLA-Manipulation/bin/python`。若自定义了虚拟环境路径，优先使用项目的 `download --training` 核验实际环境。CLI 用户也可在本机仓库根目录执行下面的检查，换成实际会话名。

```bash
set -e
probe_dir=$(mktemp -d)
cp tests/colab/test_gpu.ipynb "$probe_dir/"
colab exec -s vla-demo -f "$probe_dir/test_gpu.ipynb"
```

逐项核对输出和错误位置。

| 单元做了什么 | 看哪个信号 | 出错时先查 |
| --- | --- | --- |
| 调用 `nvidia-smi` | GPU、驱动、显存 | 会话是否分配 GPU，是否通过[当前驱动要求](./connect-gpu.md#host) |
| 用项目解释器创建 CUDA 张量 | Python 3.12、Torch 版本、设备名和张量 | Python 路径是否存在，安装输出中完整仿真组是否成功 |
| 写 `/content/vla-nvidia-egl.json`，在子进程创建 256 × 256 的 MuJoCo 上下文 | 打印的渲染器非空且不含 `llvmpipe` | EGL 是否可加载 `libEGL_nvidia.so.0`，是否意外落在软件渲染 |

历史 T4 会话曾使用系统 Python 3.13.18、项目 Python 3.12，渲染器记录为 `Tesla T4/PCIe/SSE2`。新会话以实际输出为准。此单元只排除空渲染器和 `llvmpipe`，当前项目的[完整自检](../index.md#resources)还要求只有一张 CUDA 卡、张量求和值正确、OpenGL 厂商包含 NVIDIA，并验证模型与示范。

### 把当前 CLI 命令放入 notebook {#cli}

若已完成[当前版安装](./robot-training.md#install)，可在空白 notebook 的一个代码单元中先执行下面的只读检查。复制整个代码块，保留首行 `%%bash`。每个新单元都要重复目录和环境准备。

```text
%%bash
set -e
cd /content/VLA-Manipulation
source /content/py-env/VLA-Manipulation/bin/activate
python main.py reproduce --plan
python main.py act data check
```

后续按目标把最后两行换成相应命令。先等上个单元执行结束，保存输出的编号，再开始下一段。

| 要验证什么 | 替换成的命令 | 做完后看哪里 |
| --- | --- | --- |
| 初始画面 | `python main.py baseline setup` | 临时盘运行目录中的 `initial.png` |
| 单回合复跑 | `python main.py baseline eval`，分两次执行 | 两个不同的 `run_id`，按[单回合同步](./resume-training.md#mirror)保留 |
| 默认四套件联通性 | `python main.py baseline dev` | `dev_…` 批次和 Drive 中的四个开发回合 |
| 从头开始训练 | `python main.py act train --until 1000` | 保存 `act_…` 编号并[验证第一个状态](./resume-training.md#act) |
| 从 1,000 步继续到 2,000 步 | `python main.py act resume --until 2000` | 起止步号、第一份验证候选和新索引 |

## 冻结版本 0f304fc 的 notebook {#frozen}

仅复核早期批次 `benchmark_df9d250036fed68d` 时打开 `notebooks/colab/main.ipynb`。它检出到 `/content/code/vla-frozen`，却与当前版共用 `/content/py-env/VLA-Manipulation`。第 5 个单元会按旧锁文件同步依赖。请使用独立运行时，先挂载 Drive、确认 uv 可用，保持单一写进程。默认 `mode = "plan"` 会跳过评测，但前面的检出、安装和 GPU 检查仍会执行。

以下编号从 1 开始，计入 Markdown 单元。表中最后一列方便从历史操作定位当前接口。当前提交会产生自己的计划签名。

| 原 notebook 的章节与单元 | 实际动作与停下检查的条件 | 当前项目中的对应步骤 |
| --- | --- | --- |
| 1　核对项目目录 · 单元 3 | 检查真实挂载、项目标志，进行一次独占写入和读回 | [Drive 读写检查](#drive) |
| 2　取回冻结提交 · 单元 5 | 目录不存在时克隆、获取 `refs/pull/5/head`、分离检出 `0f304fc`。已有目录时断言 HEAD 完全相同，随后同步旧依赖 | 当前版[选择平台和安装](./robot-training.md#install) |
| 3　验证 GPU 渲染 · 单元 7 | 用项目 Python 验证单个 CUDA 张量及离屏渲染，建立后续使用的 `runtime` 字典 | [独立 GPU 检查](#gpu) |
| 4　核对清单 · 单元 9 | 旧入口 `study --plan` 断言 1,200 个回合，打印模型修订与数量 | `python main.py baseline plan` |
| 5　选择分段 · 单元 11 | `plan` 不调用评测。`development` 使用开发样本，`benchmark` 使用基准清单。`limit` 为正整数，默认 10 | `python main.py baseline dev --limit 10` 或 `python main.py baseline run --limit 10` |
| 6　复核 · 单元 12 | 这是文字提醒，需要自行核对 Drive 的 `outputs/eval/<批次>/`、回合包和 `errors/`。历史批次 `benchmark_df9d250036fed68d` 按原检出定位 | [逐包复核](../../project/usage/reproduction.md#inspect) |

历史 notebook 只负责基准。内核重启后要先核实没有原评测进程，再按顺序重建 `project`、`repo`、`env`、`runtime`、`command` 等变量。若第 5 个单元检测到提交不符，保留已有目录，先确认是否连接到正确的历史运行时。不要直接切换正在使用的检出。

## 从主线复核历史 T4 流程 {#reproduce}

这是另一种复核历史实验的方式，适用于需要检查训练与受控阶段的情况。使用已激活的主线仓库、`platform: colab` 和原始 Drive 归档，确认没有运行中的旧 notebook，并关闭[并行评测](../../project/control/configuration.md#parallel)。命令只在本次进程选择 [`preliminary.yaml`](https://github.com/NayukiChiba/VLA-Manipulation/blob/main/configs/experiments/preliminary.yaml)。

```bash
set -e
cd /content/VLA-Manipulation
source /content/py-env/VLA-Manipulation/bin/activate
git fetch origin refs/pull/5/head
VLA_STORAGE_BACKEND=colab VLA_EXPERIMENT=preliminary python main.py reproduce --plan
```

核对 `versions.benchmark_signature` 以 `df9d250036fed68d` 开头。历史训练编号为 `act_016775eb06a99149`，在训练归档中核对。下表是计划预算。只有确认原卡、原提交、原始目录与归档签名全部一致，才把 `--plan` 换成 `--through benchmark` 等执行终点。省略终点时默认到 `controlled`。

| 阶段 | 提交 | 预期核验 |
| --- | --- | --- |
| `benchmark` | `0f304fc` | 四套件共 1,200 个回合 |
| `training` | `3ca7d5c` | 165 条示范，先到 1,000 步再从独立进程恢复至 8,000 步 |
| `curve` | `548989d` | 每个候选 4 个开发回合 |
| `pilot` | `548989d` | 60 个联调回合 |
| `controlled` | `548989d` | 900 个正式对照回合，每个完整配对块 15 个 |

[`run_pipeline()`](https://github.com/NayukiChiba/VLA-Manipulation/blob/main/src/vla_manipulation/infrastructure/runtime/pipeline.py) 按阶段在 `outputs/runs/worktrees/<提交号>` 创建独立检出。训练和配对共享临时盘上的 `data/libero/` 示范。保持这些检出干净，不放入 `.env`，每个阶段通过验收才会继续。历史 T4 与 [AutoDL 冻结批次](../local-gpu.md#frozen)独立保存。

**验证范围**　历史 T4 会话分别完成过 Drive 读写、单回合双向核验、GPU 检查和策略评测。完整 notebook 从头到尾串行运行以及回收后的跨会话恢复，仍需在目标设备上单独验证。
