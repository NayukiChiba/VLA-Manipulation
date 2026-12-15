# 挂载 Google Drive

先确认自己使用的是[目标 GPU 会话](./connect-gpu.md)。本页要验证三件事。Drive 已挂在该运行时的 `/content/drive`，`MyDrive` 下有本项目专用目录，当前会话能在其中写入并读回文件。三个条件都满足后才启动实验。

## 1　授权目标会话 {#authorize}

**CLI 用户在本机终端操作。** 先查会话名，将示例的 `vla-demo` 换成目标名称。执行挂载命令，在浏览器确认授权，按终端提示完成确认，等到挂载成功。已经完成这一步时直接[检查挂载点](#check)。

```bash
colab sessions
colab drivemount -s vla-demo /content/drive
```

**网页用户在 Colab 的 Python 单元格操作。** 同一运行时只需授权一次。CLI 已挂载时跳过该单元格。不同窗口可能各自连接了不同的运行时，务必在实际执行项目的窗口完成下一步检查。

```python
from google.colab import drive

drive.mount("/content/drive")
```

## 2　检查真实挂载和项目边界 {#check}

首次使用时，在 Google Drive 的“我的云端硬盘”里创建文件夹 `VLA-Manipulation`，上传一份普通文本文件 `README.txt` 到该文件夹。内容可写“LIBERO 回放、批次清单与 ACT 训练状态”。使用已有项目时保留原标志文件。

在 **Colab 终端**运行下面的只读检查，或在 notebook 单元首行加 `%%bash` 后粘贴。第一条失败时后面的命令不会继续。不要用 `mkdir` 在未挂载的 `/content/drive` 下创建同名目录。

```bash
set -e
mountpoint /content/drive
test -d /content/drive/MyDrive
project=/content/drive/MyDrive/VLA-Manipulation
test -d "$project"
test -f "$project/README.txt"
test ! -L "$project/README.txt"
test ! -L "$project/outputs"
df -h /content /content/drive
echo "Drive 项目标志已找到"
```

看到最后一行说明默认路径和标志文件存在。后续执行项目命令时，[平台脚本](https://github.com/NayukiChiba/VLA-Manipulation/blob/main/scripts/colab/__init__.py)还会检查完整路径。

- `drive_root(paths)` 用 `os.path.ismount` 判断挂载。专用目录必须在挂载点下方，实际解析出的路径要与配置一致。`README.txt` 必须是文件，它和 `outputs` 都不能是符号链接。
- `configure(paths)` 要求代码检出位于临时盘，且在 Drive 挂载点之外。`archive_dir` 必须位于专用目录下一级或更深的位置，路径中不能经链接转向其他位置。
- 帮助和计划预览会跳过运行时检查。在终端中看到 `archive=…` 只表示配置解析出了这条路径，写入仍要单独验证。

## 3　在项目内做一次读写测试 {#probe}

打开 [`tests/colab/test_drive_mount.ipynb`](https://github.com/NayukiChiba/VLA-Manipulation/blob/main/tests/colab/test_drive_mount.ipynb)，连接刚才的内核，执行唯一的代码单元。也可以在**本机仓库根目录**提交它的临时副本。下面的 `cp` 复制本机文件，`colab exec` 把单元交给指定远端会话执行。

```bash
set -e
probe_dir=$(mktemp -d)
cp tests/colab/test_drive_mount.ipynb "$probe_dir/"
colab exec -s vla-demo -f "$probe_dir/test_drive_mount.ipynb"
```

该单元先检查挂载与标志，再以独占创建方式写入 `probe-<随机编号>`，读回 `b"vla"`，最后删除该测试文件。看到 **项目目录读写通过** 才继续。CLI 可能在输入 notebook 旁生成 `*_output.ipynb`，使用临时副本可避免把执行记录写回仓库。

未通过时按报错位置排查。挂载失败先查会话和授权。找不到标志时检查账号、大小写和文件扩展名。能读取标志却无法创建文件时检查项目目录写权限和剩余容量。若会话在写入中断开，先核对原会话已停止，再处理本次留下的测试文件。

## 4　分清运行时与 Drive 的文件 {#layout}

下表使用 [`configs/paths.yaml`](https://github.com/NayukiChiba/VLA-Manipulation/blob/main/configs/paths.yaml) 中的 Colab 默认值。`仓库` 指 `/content/VLA-Manipulation`，`项目盘` 指 `/content/drive/MyDrive/VLA-Manipulation`。

| 默认位置 | 写入内容 | 运行时结束前如何处理 |
| --- | --- | --- |
| `/content/py-env/VLA-Manipulation/` | 项目 Python 3.12 与锁定依赖 | 新会话从锁文件重建 |
| `仓库/data/libero/`、`仓库/data/simulator/` | 解码示范、当前主机的仿真路径 | 保留数据版本与摘要，新会话重建 |
| `仓库/outputs/runs/<run_id>/` 和 `仓库/configs/snapshots/<run_id>/` | 单回合视频、动作、配置 | [显式同步两个完整回合](./resume-training.md#mirror) |
| `仓库/outputs/runs/studies/` | 清单副本和本次执行的散文件 | 按批次编号到项目盘复核 ZIP |
| `仓库/outputs/runs/audits/`、`仓库/outputs/runs/tracking/` | 流程核验结果、实验记录和默认外置归档下的 SDK 日志 | 保留需要的核验文件和日志，离线记录需另行备份 |
| `项目盘/outputs/studies/` | 按批次写入的计划、完整回合 ZIP 和异常记录 | 核对清单签名、已验证数和下一回合 |
| `项目盘/outputs/training/` | ACT 计划、状态、索引、候选权重和最终选模记录 | 按 `act_…` 编号核查最新一对索引与状态 |

只读写 Drive 中的项目目录。不要同步整个 `MyDrive`、检出目录、Python 环境、`.env`、授权文件或个人账号配置。

## 5　给另一张卡独立建档 {#isolate}

同一提交和配置可能在不同设备上生成相同的批次编号。Colab 不自动绑定物理 GPU。若更换了卡或无法确认原设备，保留原目录，在新运行时的仓库里设置被忽略的 `configs/paths.local.yaml`，给本次实验使用独立归档。下面是一个示例字段，已有该文件时合并到原配置，给每次独立实验选一个未用过的名字。

```yaml
archive_dir: "{colab_archive}/outputs/experiment-b"
```

重新启动 Python 进程，用 [`download --dry-run`](./robot-training.md#install) 确认 `archive` 指到 `…/outputs/experiment-b`。批量 ZIP 和 ACT 状态会写到该目录下的 `studies/` 和 `training/`。单回合[同步脚本](./resume-training.md#mirror)仍按运行编号保存到项目盘的 `outputs/runs/` 与 `configs/snapshots/`。接续同一实验时记得恢复相同路径覆盖。

完成挂载检查后，继续[在临时盘准备环境](./robot-training.md#install)。
