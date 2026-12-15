# Linux GPU 与 AutoDL 部署

从新检出直接跑完整实验，使用[一键复现](../project/usage/quickstart.md#gpu)。以下步骤适合只准备机器或排查故障。

只安装和自检时，两种主机都运行 `python main.py download --training`。普通 Linux 机默认把批量结果放在仓库内，AutoDL 把结果保存在独立数据盘并绑定单张 GPU。**第一次部署**按第 1 节检查主机，再按第 2 或第 3 节安装。**接续已有训练**先核对[版本与归档](#resume)，避免新建一批同名任务。

## 1　检查主机和磁盘 {#preflight}

在实际运行仿真的 Linux 终端执行。使用容器时要在容器内检查。

```bash
uname -sm
git --version
uv --version
nvidia-smi --query-gpu=name,driver_version,memory.total --format=csv,noheader
df -h .
```

| 检查项 | 如何判断 |
| --- | --- |
| 操作系统 | `Linux x86_64`。安装器也接受 Linux 的 `AMD64` 架构标识 |
| 显卡 | `nvidia-smi` 只返回一行 GPU 记录。如果有多张卡，让分配器或容器只暴露一张，再复查行数 |
| 驱动与渲染 | 本项目检查驱动主版本 ≥ 580。容器还需要映射 NVIDIA 图形驱动与 EGL，后面会做一次真实渲染检查 |
| 依赖 | 安装器使用 Python 3.12 和 `uv.lock`。锁定 PyTorch 2.15.0、torchvision 0.29.2、MuJoCo 3.3.7。系统自带的 Python 和 PyTorch 版本可不同 |
| 网络 | 首次同步依赖要访问包源，准备资产时还要能读取 Hugging Face 的场景、示范、SmolVLA 与 MiniLM，以及 TorchVision 的 ResNet18 文件 |
| 容量 | 仅解码后的双相机 RGB 数组就有 `26,944 × 2 × 256 × 256 × 3` 字节，约 9.87 GiB。额外预留虚拟环境、模型、原视频、训练状态和评测回放所需空间，分别检查各挂载点 |

本项目的 AutoDL 预检记录使用 RTX 4090 D（24 GB）、驱动 580.76.05、Python 3.12.3、PyTorch 2.15.0+cu132 和 MuJoCo 3.3.7。NVIDIA EGL 与 Spatial 任务 0 的单回合已通过，详见[单回合记录](./tracking.md)。这是一次实测配置，其他显卡应在本机重新验收。驱动检查逻辑见 [`check_host()`](https://github.com/NayukiChiba/VLA-Manipulation/blob/main/src/vla_manipulation/launchers/download.py)，兼容性背景见 [NVIDIA 文档](https://docs.nvidia.com/deploy/cuda-compatibility/latest/minor-version-compatibility.html)。

## 2　普通 Linux 单卡 {#linux}

在有写入权限的工作目录克隆仓库。已克隆的机器进入原目录，检查 `configs/platform.yaml` 保留 `platform: local`。

```bash
git clone https://github.com/NayukiChiba/VLA-Manipulation.git
cd VLA-Manipulation
uv run --no-project --python 3.12 main.py download --training
source .venv/bin/activate
python main.py reproduce --plan
```

默认结果位于仓库的 `outputs/runs/studies/` 与 `outputs/runs/training/`。需要存入其他磁盘时，在首次运行前[指定已有磁盘下的独立目录](../project/usage/reproduction.md)。普通 Linux 模式没有 AutoDL 的设备标记检查，请自行核对设备与实验版本。安装完成后跳到[第 4 节](#acceptance)。

## 3　AutoDL 单卡运行与恢复 {#reproduce}

第一次使用先按本节确认安装目录。已有远端任务、SSH 刚断开或需要备份时，请直接打开[AutoDL 单卡运行与接续](./autodl.md)，先核对进程和写入位置。

以下示例使用默认数据盘。若只看到系统盘、数据盘目录不存在或不可写，请先检查实例存储。不要在系统盘创建同名目录代替数据盘。

```bash
cd /root/autodl-tmp
df -h .
test -w . && echo "数据盘目录可写"
```

### 首次部署

确认位置正确后，在数据盘中执行。已克隆的项目跳过第一行，进入原仓库。`printf` 只用于设置 `configs/platform.yaml` 中唯一的 `platform` 字段，也可直接编辑该文件。

```bash
git clone https://github.com/NayukiChiba/VLA-Manipulation.git
cd VLA-Manipulation
printf 'platform: autodl\n' > configs/platform.yaml
uv run --no-project --python 3.12 main.py download --dry-run
```

检查终端中的 `archive=` 是 `/root/autodl-tmp/VLA-Manipulation-archive/outputs`。首次初始化时，`VLA-Manipulation-archive` 应当尚不存在或为空。不要预建里面的 `outputs` 子目录。已有实验时请确认正在使用原 GPU 和原归档，勿删除其中的标记文件。

```bash
uv run --no-project --python 3.12 main.py download --training
source .venv/bin/activate
python main.py reproduce --plan
```

### 在哪里找文件

下面是完成相应步骤后的默认布局。未训练时没有 `training/`，未进行批量评测时没有正式回合包。

```text
/root/autodl-tmp/
├── VLA-Manipulation/                     # Git 检出
│   ├── .venv/                            # Python、Torch、SwanLab 等
│   ├── data/libero/                      # 本机示范数组和清单
│   ├── data/simulator/                   # LIBERO 环境配置
│   ├── configs/snapshots/                # 单回合配置
│   └── outputs/runs/                     # 单回合、诊断、复核摘要和运行日志
└── VLA-Manipulation-archive/             # 独立持久目录
    ├── .vla-device.sha256                # 实验设备标记
    ├── .reproduce.lock                   # 完整流程的进程锁文件
    └── outputs/                          # archive_dir
        ├── studies/<评测编号>/             # 清单、回合 ZIP、异常记录
        └── training/<训练编号>/            # 训练索引、断点、候选和最终选择
```

[`scripts/autodl/__init__.py`](https://github.com/NayukiChiba/VLA-Manipulation/blob/main/scripts/autodl/__init__.py) 的 `configure()` 检查仓库和归档都位于数据盘，且相互独立。`autodl_root()` 读取唯一 GPU 的 UUID，首次使用空目录时写入其 SHA-256。后续运行只比对摘要，拒绝设备变化、归档目录指向链接等情况。`--dry-run` 和 `--deps-only` 都不会创建这个标记。

适配器还会在进程未指定 `HF_HOME`、`TORCH_HOME` 时使用 `configs/paths.yaml` 中的 `autodl_hf` 与 `autodl_torch`。模型下载目录与训练断点分开。场景资产使用 `assets_dir`，不能假定所有大文件都位于 `archive_dir`。

## 4　确认使用正确的解释器、显卡和数据 {#acceptance}

每次开新终端都要进入原检出并激活环境。默认位置用 `source .venv/bin/activate`。若曾覆盖路径，以安装器打印的 `venv=` 为准。下面的命令只在已完成安装的 GPU 主机执行。

```bash
python -V
python -c "import sys; print(sys.executable)"
python -c "import torch; print(torch.__version__, torch.version.cuda, torch.cuda.is_available(), torch.cuda.device_count())"
python main.py act data check
git rev-parse HEAD
git status --short
```

1. PyTorch 的可用性和设备数应为 `True 1`。`nvidia-smi` 显示主机驱动信息，`torch.version.cuda` 显示当前环境中的 PyTorch 构建信息。
2. 复查 `download --training` 的 [JSON 字段](./index.md#resources)。`device.renderer` 应指向实际 NVIDIA GPU。`act data check` 应回显 165 条示范、26,944 帧和与训练配置相同的清单摘要。
3. 在单回合目录打开 `initial.png`、`terminal.png` 和 `episode.mp4`。确认两路画面正常、动作可见。要验证固定初态的可重复性，再做[两次独立复跑](./index.md#baseline)。
4. `git status --short` 应为空，或只显示 `configs/platform.yaml`、`configs/parallel.yaml` 和 `configs/act_loader.yaml` 的未暂存修改（状态为 ` M`）。批量评测、训练和当前版完整流程都执行这项检查。其他改动需在开发机提交并在独立、干净的检出中运行。若设备上还有旧任务在跑，保持该检出不变。

## 5　启动新实验或继续已有进度 {#resume}

**当前检出**以 `git rev-parse HEAD` 为执行版本。先运行 `python main.py reproduce --plan`，比对 `versions`、`benchmark_signature` 以及回合和训练预算。计划预览不会读取归档，不能用来判断完成进度。需要在线训练曲线时，先按 [SwanLab 说明](./tracking.md) 配置。以下三种用途按需要选择。

| 目的 | 命令 | 会产生的工作 |
| --- | --- | --- |
| 先确认能写入并读回正式清单 | `python main.py baseline run --limit 1` | 最多新增一个基准回合，同一版本和配置下会被后续复跑复用 |
| 完成基准后停下 | `python main.py reproduce --through benchmark` | 补齐并复核 1,200 个基准回合 |
| 依次完成全部阶段 | `python main.py reproduce` | 基准、ACT 训练、候选回放、联调与配对评测。已完成的阶段会复核 |

需要保存完整终端输出时，可在 Bash 里用下面的方式执行最后一项。`pipefail` 让管道保留程序的失败状态。请先确认没有其他任务在写同一归档。日志中可能包含服务地址和本机路径，只保留在自己的实验目录。

```bash
set -o pipefail
umask 077
mkdir -p outputs/runs/logs
log="outputs/runs/logs/reproduce-$(date -u +%Y%m%dT%H%M%SZ).log"
python main.py reproduce 2>&1 | tee "$log"
```

中断后在同一 GPU、同一检出和相同配置下重新执行原命令。控制台的 `study=... commit=...` 可定位 `archive_dir/studies/<评测编号>/plan.json`。程序会复核已完成的回合包，从第一条缺失记录继续。ACT 从最后一个有效索引恢复，单独恢复训练时参阅 [ACT 训练与恢复](../project/control/act.md)。若换了 GPU，为新实验选择单独的空归档。不要改写原设备标记。

### 仅接续历史冻结批次 {#frozen}

只有当原始清单登记的是下面的冻结版本时，才使用这一节。保留 `platform: autodl`、同一设备、原始归档和完整 Git 历史。普通新实验无需设置 `VLA_STORAGE_BACKEND`。使用它接续冻结版本时须关闭[并行评测](../project/control/configuration.md#parallel)。

```bash
VLA_STORAGE_BACKEND=autodl python main.py reproduce --plan
```

核对 `benchmark`、`training`、`controlled` 三个提交都为 `db4129c0707a7384407049fe6640235c7a4dad71`。基准清单为 `benchmark_b6ca1929ef97b1f5`，预期训练编号为 `act_3a017db91e580430`。确认与已有归档一致、没有运行中的写入进程后再接续。

```bash
VLA_STORAGE_BACKEND=autodl python main.py reproduce
```

[`run_pipeline()`](https://github.com/NayukiChiba/VLA-Manipulation/blob/main/src/vla_manipulation/infrastructure/runtime/pipeline.py) 使用 `configs/reproduction.yaml` 的固定提交与清单签名。[`checkout()`](https://github.com/NayukiChiba/VLA-Manipulation/blob/main/src/vla_manipulation/infrastructure/runtime/runner.py) 在本机 `outputs/runs/worktrees/` 独立检出这些提交，检查版本和工作区状态。新添的凭据或手动改动可能使检出校验失败。不要编辑这些工作区，也不要用 [Colab 预实验](./colab.md#reproduce) 的回合填补正式清单。

## 6　保留结果和排查错误 {#troubleshooting}

备份时保留整个 `VLA-Manipulation-archive/` 下的 `outputs/studies/`、`outputs/training/` 以及根目录的隐藏文件 `.vla-device.sha256`。仅复制 `outputs/` 会遗漏原设备标记，恢复时程序会拒绝初始化已有内容的目录。在原卡恢复前核对原始标记和备份来源，不要重建、修改或公开标记。另存仓库内的单回合、配置快照、日志和复核摘要。SwanLab 曲线不能恢复优化器或随机数状态。结束实例前检查[独立备份与迁移](../project/usage/reproduction.md)、[逐回合复算](../project/experiments/protocol.md#独立复算)和[平台存储说明](https://www.autodl.com/docs/instance_data/)。

| 现象 | 定位和处理 |
| --- | --- |
| `GPU 训练不可用` | 查看 `uname -sm`、`nvidia-smi` 的行数和驱动版本、`CUDA_VISIBLE_DEVICES` 是否为空或 `-1`。仅修改 PyTorch 的可见设备不一定改变 `nvidia-smi` 返回的行数 |
| 提示归档未初始化 | 检查生效平台、数据盘与归档目录。只装依赖不会初始化设备标记，首次需在独立空目录执行 `download --training` |
| 提示 GPU 已变化或目录已有内容 | 保留原数据，核对是否换卡或指错位置。新批次另选空目录，旧批次回到原设备 |
| CUDA 可用，EGL 检查失败 | 检查容器是否映射 NVIDIA 图形驱动，确认能访问 `libEGL_nvidia.so.0`。AutoDL 适配器指定 `scripts/nvidia-egl.json`，普通 Linux 使用系统 EGL 配置 |
| 单回合生成 `error.json` | 先读 `stage`。`dependencies` 查虚拟环境，`device` 查显卡，`environment` 查场景和 EGL，`model` 查修订和显存，`episode` 查最后一条逐步记录，`video` 查编码器与磁盘 |
| `示范清单与训练协议不符` | 对照 [示范划分](../project/control/dataset.md) 检查数据集版本和训练摘要。保留原始清单，修复输入后重新验证，勿将错误摘要填回训练配置 |
| `已有复跑进程占用该设备` | 先检查原进程。`reproduce` 通过文件锁防止重复启动，进程退出后系统释放锁。文件存在不等于正在占用，删除锁文件会破坏互斥 |
| 能生成动作但表现异常 | 按[策略接口](../project/control/policy.md)核对视角、动作维度、控制方式和夹爪方向。显存不足时先停止无关负载。另改批量、分辨率或精度的测试应独立记录 |
