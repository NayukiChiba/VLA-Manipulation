# 连接 Colab GPU

目标是确定命令运行在哪个会话、这台机器有哪张 GPU，以及它是否通过本项目的主机检查。已有空闲 GPU 运行时可以直接接入。首次申请优先使用免费额度，可用机型与费用以账号显示为准。额度不足时先停在申请步骤。

| 在哪里操作 | 适合执行的动作 |
| --- | --- |
| 本机终端 | 安装 Colab CLI、查会话、申请 GPU、授权 Drive、连接终端 |
| Colab 终端 | 查看硬件、克隆仓库、执行 `uv` 与 `main.py` |
| 连接同一运行时的 notebook | Python 单元格检查挂载，Bash 单元格执行项目命令 |

## 方式一　在本机使用 CLI {#cli}

本机需要 [uv](https://docs.astral.sh/uv/getting-started/installation/)。已安装 CLI 时直接执行 `colab sessions`。首次连接按终端提示在浏览器登录。不要把授权码、凭据文件或会话状态发到聊天或提交到仓库。

```bash
uv tool install google-colab-cli
colab sessions
```

如果已有可用会话，记下名称，把下文的 `vla-demo` 都替换为该名称，跳过创建。确认没有可复用会话并且有可用额度时，在本机申请一张 T4。分配成功后立即执行下一行，按提示授权 Drive 并返回终端完成确认。

```bash
colab new -s vla-demo --gpu T4
colab drivemount -s vla-demo /content/drive
```

已有会话尚未挂载时，只执行第二行。看到挂载成功提示后，核对会话仍在列表中，再接入远端终端。交互式 SSH 需要本机有可用的 SSH 客户端与密钥。

```bash
colab sessions
colab ssh -s vla-demo
```

若本机没有交互式 SSH 条件，可用下面的命令把整个 Bash 单元交给**已有会话**执行。输入从第一行 `%%bash` 开始，最后一个 `BASH` 单独占一行。后文的远端命令也可以放在这两行之间。

```bash
colab exec -s vla-demo <<'BASH'
%%bash
set -e
pwd
mountpoint /content/drive
nvidia-smi --query-gpu=name,driver_version,memory.total --format=csv,noheader
BASH
```

## 方式二　使用 notebook {#notebook}

在 [Colab 网页](https://colab.research.google.com/)新建空白 notebook，选择 GPU 运行时并连接。也可以用装有 [Colab 扩展](https://marketplace.visualstudio.com/items?itemName=Google.colab) 与 Jupyter 的 VS Code，打开 `tests/colab/test_drive_mount.ipynb`，选择 Colab 提供的远端内核。连接后立即执行[授权单元格](./mount-drive.md#authorize)，再做项目目录检查。

在普通 Python 单元中写 Python 代码。运行下方检查时，新建代码单元，用 `%%bash` 作为首行，再粘贴 Bash 内容。每个 Bash 单元使用新的 shell，`cd`、`source` 和临时变量只在该单元内有效。需要跨单元调用项目时，重复进入仓库并激活项目环境。修改 Python 进程已导入的配置后重启内核，重新核对挂载。

本机编辑器打开的代码仍在本机。准备好 Drive 后，还需在 Colab 的 `/content` 下[取得对应提交](./robot-training.md#install)。仓库的 `notebooks/colab/main.ipynb` 专用于[历史预实验](./notebooks.md#frozen)，新实验使用空白 notebook 或终端运行当前命令。

## 确认硬件与执行位置 {#host}

在空闲的 **Colab 终端**执行。若刚刚断线重连，先确认原任务已停止，避免在计时中途再次启动 GPU 检查或安装。

```bash
set -e
uname -sm
nvidia-smi --query-gpu=name,driver_version,memory.total --format=csv,noheader
mountpoint /content/drive
df -h /content /content/drive
```

1. `uname` 应显示 Linux x86_64。`nvidia-smi` 应只输出一行设备信息，记录型号、驱动版本和显存。项目锁定的 CUDA 13.x 在 [`check_host()`](https://github.com/NayukiChiba/VLA-Manipulation/blob/main/src/vla_manipulation/launchers/download.py) 中要求驱动主版本至少 580。分到 T4 后也要看驱动。
2. `mountpoint` 失败时立即停下，按[挂载说明](./mount-drive.md#authorize)核对会话和授权。没有 GPU 时检查是否连到了本机内核、CPU 运行时或另一个会话。
3. 检查临时盘能否容纳 Python、模型、上游数据和约 9.87 GiB 的[解码示范](../../project/control/dataset.md#paths)。Drive 还要给多份训练状态与视频留出空间。两处可用容量分别检查。

若准备分段运行，可以在**原设备上**计算 GPU 身份摘要，私下保存输出。重连后再次执行并比较，避免把相同型号误当作同一块卡。以下代码只读取设备标识，终端只显示摘要。不要把设备标识或摘要提交到公开仓库。

```bash
python - <<'PY'
from hashlib import sha256
from subprocess import check_output

ids = check_output(
    ["nvidia-smi", "--query-gpu=uuid", "--format=csv,noheader"], text=True
).splitlines()
assert len(ids) == 1 and ids[0].startswith("GPU-")
print(sha256(ids[0].encode()).hexdigest())
PY
```

Colab 适配器只检查目录和挂载。若设备不同或无法确认，保留原归档，给新实验[另选归档目录](./mount-drive.md#isolate)。确认硬件后继续[验证 Drive 的项目目录](./mount-drive.md#check)。CUDA 张量与 MuJoCo 真实渲染需要安装环境后再验证。
