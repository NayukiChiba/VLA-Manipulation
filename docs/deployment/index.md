# 环境与验收

已选好平台的训练机可以直接[一键复现](../project/usage/quickstart.md#gpu)。下面按步骤说明平台、安装和自检。

如果只想改代码或核对已有实验，普通电脑就可以完成[离线验收](#offline)。要让机械臂在仿真中执行动作，先选一台可运行 CUDA 和 NVIDIA EGL 的 Linux GPU 主机。两种工作都从仓库根目录的 `main.py` 开始。

## 从手头的设备开始

| 你现在在哪里 | 依次阅读 | 最后能核验什么 |
| --- | --- | --- |
| Mac 或普通电脑 | [无卡验收](#offline) → [示例回放](../project/control/baseline.md#replay) → [复算样本](../project/experiments/sample.md#recompute) | 两条预实验轨迹、单任务分种子统计和命令测试 |
| 自有 Linux 训练机 | [主机自检](./local-gpu.md#preflight) → [依赖与资源](#resources) → [批量命令](../project/usage/batch-commands.md) | GPU、双相机渲染、权重和示范均可用 |
| AutoDL 数据盘 | [按提交部署](./autodl.md#checkout) → [检查原卡](./autodl.md#preflight) → [观察日志](./autodl.md#monitor) → [备份](./autodl.md#backup) | 认出正在写入的进程，核对批次和独立备份 |
| Colab 运行时 | [连接](./colab/connect-gpu.md) → [挂载](./colab/mount-drive.md) → [运行](./colab/robot-training.md) → [回读](./colab/resume-training.md) | 确认挂载位置和能跨会话保留的文件 |
| 已有实验记录 | [SwanLab](./tracking.md) → [归档核验](../project/usage/reproduction.md#inspect) → [迁移](../project/usage/reproduction.md#move) | 分清在线曲线、原始回合与训练断点 |

## 1　按工作选择环境 {#platform}

| 在哪里执行 | `configs/platform.yaml` | Python 虚拟环境 | 批量评测、ACT 断点写到哪里 |
| --- | --- | --- | --- |
| 本地开发机，或[普通 Linux 单卡](./local-gpu.md#linux) | `platform: local` | 仓库的 `.venv` | 仓库的 `outputs/runs` |
| [AutoDL](./local-gpu.md#reproduce) | `platform: autodl` | 仓库的 `.venv` | 数据盘的 `VLA-Manipulation-archive/outputs` |
| [Google Colab](./colab.md) | `platform: colab` | `/content/py-env/VLA-Manipulation` | Drive 的 `MyDrive/VLA-Manipulation/outputs` |

平台选择只影响环境准备、运行目录、设备检查与实验名称。Local 也能训练，前提是主机通过下方的 CUDA 和渲染检查。三种平台的**单回合**回放默认都留在仓库的 `outputs/runs/episodes/<run_id>/`，和表中的**批量归档**分开看。

在开发机上先安装 [Git](https://git-scm.com/downloads) 与 [uv](https://docs.astral.sh/uv/getting-started/installation/)，打开终端执行以下命令。已有代码时进入包含 `main.py`、`pyproject.toml`、`uv.lock` 的目录即可。云端首次部署请先按上表链接准备数据盘或挂载 Drive。

```bash
git --version
uv --version
git clone https://github.com/NayukiChiba/VLA-Manipulation.git
cd VLA-Manipulation
uv run --no-project --python 3.12 main.py download --help
```

默认配置只有一项。需要更换平台时，编辑这一行，保留一个值。无需新建平台专用的路径文件。

```yaml
platform: local
```

## 2　安装依赖 {#install}

先用下面一条命令查看安装计划。它会打印目标路径并请求 uv 解析依赖。首次取得 Python 3.12 和配置读取工具可能需要联网。预览不会安装项目依赖、初始化归档、下载权重或运行仿真。

```bash
uv run --no-project --python 3.12 main.py download --dry-run
```

在第一批输出里找 `platform=`、`venv=`、`archive=` 三行。以默认 AutoDL 目录为例，正确的路径应分别指向仓库内的环境和仓库外的归档。

```text
platform=autodl
venv=/root/autodl-tmp/VLA-Manipulation/.venv
archive=/root/autodl-tmp/VLA-Manipulation-archive/outputs
```

如果输出与选项不一致，先查终端是否已有 `VLA_PLATFORM`、`UV_PROJECT_ENVIRONMENT` 或 `VLA_ARCHIVE_DIR`，再查机器上的 `configs/paths.local.yaml`。路径在读取 `.env` 前解析。详见[配置与覆盖顺序](../project/control/configuration.md)。

接下来按需求选**一条**安装命令。`--dry-run`、`--deps-only`、`--training` 三个参数互斥。

| 要完成的事 | 在仓库根目录执行 | 何时结束 |
| --- | --- | --- |
| 最小开发环境 | `uv sync --locked --inexact` | 装核心包和开发工具，适用于默认本地目录。直接调用 uv 不读取项目的平台配置 |
| 尽量装齐本机支持的依赖 | `uv run --no-project --python 3.12 main.py download --deps-only` | 完成依赖处理和主机条件检查后停止，不跑模型 |
| 根据主机条件自动准备 | `uv run --no-project --python 3.12 main.py download` | 有合适的 GPU 和完整仿真依赖时继续准备资产、运行一个预留回合，否则输出缺项 |
| 严格验收训练机 | `uv run --no-project --python 3.12 main.py download --training` | 要求主机、完整仿真组和全部资源检查通过。失败时以非零状态退出 |

### 安装器如何决定继续还是停止 {#installer}

命令由 [`launchers/args/runtime.py`](https://github.com/NayukiChiba/VLA-Manipulation/blob/main/src/vla_manipulation/launchers/args/runtime.py) 注册。安装逻辑集中在 [`launchers/download.py`](https://github.com/NayukiChiba/VLA-Manipulation/blob/main/src/vla_manipulation/launchers/download.py)，从 `install_training()` 依次执行以下步骤。

1. `project_paths()` 导入 `configs.paths`。如果启动解释器缺少 PyYAML 或 python-dotenv，安装器会调用 uv 临时提供这两个包，再以原参数启动。`--no-project` 让启动解释器先读取平台选择，随后由项目自己确定安装位置。
2. `_sync()` 把解析后的虚拟环境目录传给 uv。每轮都用 `uv sync --locked --python 3.12 --inexact`。锁文件必须和依赖声明相符，增量安装保留之前成功的组。开发工具单独同步，其余轮次使用 `--no-dev`。
3. 核心组安装失败会直接终止。开发工具失败会记录错误并继续。完整 `simulation` 组失败后，按下表顺序逐组尝试。终端中的“计划可解析”只表示预览通过，“已安装”才表示对应的同步命令已成功。
4. `check_host()` 验证操作系统、架构、命令和驱动。无 GPU 开发机到这里即可结束。默认安装和 `--deps-only` 可能在部分依赖失败时正常退出，务必阅读每条“未完成”以及前面的 uv 具体报错。
5. 只有完整 `simulation` 组成功且通过主机检查，默认安装或 `--training` 才会调用 `scripts.configure_platform(..., initialize=True)`。程序随后在新环境的 Python 中调用 `prepare_training()` 进行[设备和资源检查](#resources)。四个可选组都装好仍需单独通过完整仿真组检查。

| 依赖组 | 关键软件 | 能用来做什么 |
| --- | --- | --- |
| 共享核心 | PyYAML、python-dotenv、SwanLab 0.10.7 | 读配置、查看计划、离线核对、记录实验 |
| 开发工具 | pytest、Ruff、pre-commit、ipykernel、nbstripout | 单元测试、代码检查和 notebook 开发 |
| `simulation` | LeRobot 0.7.1 的 LIBERO 和 SmolVLA 扩展、hf-libero 0.1.6、MuJoCo 3.3.7、imageio-ffmpeg | 完整训练与评测 |
| 回退 1 · `analysis` | Matplotlib、NumPy、Pillow、imageio-ffmpeg | 处理已有图片、曲线与回放 |
| 回退 2 · `data` | NumPy、PyAV、PyArrow、huggingface-hub | 读取示范表格、解码视频 |
| 回退 3 · `physics` | MuJoCo | 安装物理引擎，渲染能力仍需实机验证 |
| 回退 4 · `policies` | LeRobot 的 SmolVLA 扩展及其依赖 | 安装策略库，完整仿真还依赖 LIBERO |

## 3　在无 GPU 电脑上验收 {#offline}

激活上面打印的 `venv`。默认本地路径在 Bash 或 Zsh 中用 `source .venv/bin/activate`，Windows PowerShell 中用 `.\.venv\Scripts\Activate.ps1`。也可以直接使用相应目录的 Python 可执行文件。检查当前解释器和锁定版本时，无需导入模型。

```bash
python -V
python -c "import sys; print(sys.executable)"
python -c "from importlib.metadata import version; print(version('swanlab'))"
python main.py reproduce --plan
python -m pytest -q tests/test_download.py tests/test_platforms.py tests/test_reference.py
```

- `sys.executable` 应指向刚准备的 Python 3.12 环境。若找不到 pytest，查看“开发工具”组是否安装成功。
- `--plan` 只读取代码版本和配置。默认预算是 1,200 个基准回合、8,000 次 ACT 更新、16 个候选权重回放、60 个联调回合和 900 个正式对照回合。这个输出不表示已完成训练。
- 测试使用模拟设备和随仓库提交的记录。`test_reference.py` 核对文件摘要、两次回放和一个批量评测样本。无需下载示范、设置云端凭据或启动 MuJoCo。

想看真实运行样本，可按[两次抓取的回放示例](../project/control/baseline.md#replay)验证视频与动作轨迹。如果改变过输出目录，下面的代码可以核对每一种记录究竟会去哪里。在仓库根目录执行 `python` 进入解释器，粘贴以下代码。它只读取配置，不创建目录。

```python
from configs import paths

print("平台", paths.platform)
print("项目环境", paths.venv_dir)
print("单回合", paths.episodes_dir)
print("配置快照", paths.snapshots_dir)
print("批量评测", paths.archive_dir / "eval")
print("训练断点", paths.archive_dir / "training")
```

**只在本地开发时，到这里即可。** 需要改训练代码时，先读[工程架构](../project/control/architecture.md)，在本地完成测试，再将已提交的版本部署至 GPU 主机。

## 4　在 GPU 上核对资源 {#resources}

完成 [Linux 单卡或 AutoDL 安装](./local-gpu.md) 或 [Colab 安装](./colab.md) 后，在 `download --training` 最后一段 JSON 中检查下表。该命令执行一次单回合推理，**不会启动 ACT 参数更新或整批评测**。

| 执行顺序 | 实际检查 | 成功时关注的字段 |
| --- | --- | --- |
| 设备 | CUDA 可用且只有一张卡。运行一次张量求和，创建 256 × 256 离屏渲染上下文，核对 OpenGL 厂商为 NVIDIA | `device.gpu`、`device.renderer`、`device.torch`、`device.cuda`、`device.mujoco` |
| 策略与仿真 | 从预留初态 0 执行 `eval`，保存双相机回放并回读视频，检查 SmolVLA 与处理器文件 | `run` 是单回合编号，`reason` 是终止原因，`smolvla` 是文件摘要 |
| 示范 | 先检查现有示范，遇到缺失文件才准备数据并再次验证。清单摘要必须与 `configs/training.yaml` 一致 | `dataset.episodes` 为 165，`dataset.frames` 为 26,944，另有 `dataset.sha256` |
| 检索与视觉骨干 | 开发集正例全部命中且负例没有误替换，预取并校验 ACT 的 ResNet18 初始权重 | `language.correct` 等于 `language.positives`、`language.false_replacements` 为 0、`backbone` 为文件摘要 |

检查顺序由 [`validate_resources()`](https://github.com/NayukiChiba/VLA-Manipulation/blob/main/src/vla_manipulation/application/use_cases/execution/preflight.py) 决定。底层 [`probe()` 和 `prepare_backbone()`](https://github.com/NayukiChiba/VLA-Manipulation/blob/main/src/vla_manipulation/infrastructure/runtime/preflight.py) 分别处理设备和权重。若在中途失败，先解决最后一个报错再重试，不能只凭前面的“设备与离屏渲染通过”判定全部就绪。

## 5　跑通基线 {#baseline}

如果只想测试首帧，可以在环境准备完成后单独运行 `setup`。要比较两次独立回合，在相同版本和配置下依次运行下面三条命令。

```bash
python main.py baseline setup
python main.py baseline eval
python main.py baseline eval
```

1. 打开 `setup` 对应的 `outputs/runs/episodes/<run_id>/initial.png`，确认外部与腕部相机都有图像。`setup` 的运行编号不能拿来比较完整轨迹。
2. 分别记下两个 `eval` 的 `run_id`。默认执行 Spatial 任务 0、种子 42、初态 0，最多 280 步。打开各自的 `episode.mp4`，对照 `result.json`、`steps.jsonl` 和 `configs/snapshots/<run_id>/config.json`。
3. 用 `python main.py baseline verify FIRST SECOND` 核对两个回合。将 `FIRST`、`SECOND` 换成编号，不含目录。命令会检查输入条件、步号和视频摘要，再报告首次差异步。终止原因 `timeout` 是一次有效的任务失败。程序写出 `error.json` 时，按 [GPU 排错表](./local-gpu.md#troubleshooting) 查找出错阶段。

下一步可读[基线评测](../project/control/baseline.md)、[训练数据](../project/control/dataset.md)、[ACT 训练](../project/control/act.md)和[批量复跑](../project/usage/reproduction.md)。需要在线曲线时先按 [SwanLab 记录说明](./tracking.md) 配置项目环境，同时保留原始回合和训练状态。
