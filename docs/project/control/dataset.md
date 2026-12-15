# ACT 示范下载与数据划分 {#四任务示范与划分}

训练 ACT 需要能逐帧读取的示范。每条示范包含同一回合的两路视频、机械臂状态和专家动作。程序从上游 40 个任务中找出 4 个任务，按整条轨迹分出训练与验证集，再写出 330 份相机数组和 165 份状态与动作数组。**完成标志是 `act data check` 输出 165 条轨迹、26,944 帧，且清单摘要与训练配置一致。**

| 目前有哪些文件 | 从哪里开始 |
| --- | --- |
| 刚克隆仓库，想知道训练集里有什么 | [离线核对随仓库的清单](#reference)，无需 GPU 或下载数据 |
| 已在训练机完成 `download --training` | 直接运行 [`act data check`](#check)，自检已经准备了示范 |
| 只安装了依赖，或换机器后发现示范缺失 | [准备与核查](#准备与核查)，核对磁盘、平台初始化及路径后再准备 |
| 准备好的数组已经复制到新盘 | 先设置 [`dataset_dir`](../usage/reproduction.md)，再核验，避免重复解码 |

## 离线核对示范清单 {#reference}

仓库内的 [`tests/fixtures/reference/dataset.json`](https://github.com/NayukiChiba/VLA-Manipulation/blob/main/tests/fixtures/reference/dataset.json) 是一份已生成的清单。它足够复算划分和样本数。训练还需相应的图像、状态和动作数组。

在仓库根目录激活[项目环境](../../deployment/index.md)，打开 `python`，粘贴以下代码。它只读随仓库的文件，适合在开发机检查。

```python
import json
from hashlib import sha256

from configs import dataset_config, paths, training_config

raw = (paths.root / "tests/fixtures/reference/dataset.json").read_bytes()
manifest = json.loads(raw)
assert sha256(raw).hexdigest() == training_config["dataset_sha256"]
assert manifest["settings"] == dict(dataset_config)

seen = set()
for split in ("train", "validation"):
    ids = [eid for group in manifest["groups"].values() for eid in group[split]]
    assert len(ids) == len(set(ids)) and seen.isdisjoint(ids)
    seen.update(ids)
    frames = sum(manifest["lengths"][str(eid)] for eid in ids)
    print(split, len(ids), frames)
assert seen == {int(eid) for eid in manifest["lengths"]}
```

默认配置下的输出依次为分区、轨迹数和帧数。

```text
train 131 21197
validation 34 5747
```

## 映射与分层

来源为 [LeRobot LIBERO 的锁定版本](https://huggingface.co/datasets/lerobot/libero/tree/a1aaacb7f6cd6ee5fb43120f673cebb0cfea7dd4)，数据卡标注 Apache-2.0。v3.0 元数据记录 40 个任务、1,693 条示范、273,465 帧。视频时间戳按 10 fps 换算帧号，闭环评测的 20 Hz 是仿真控制频率。

**套件中的任务 0 与数据表中的任务编号是两套编号。** 例如 Goal 套件的任务 0 是“打开中间抽屉”。程序在 `meta/tasks.parquet` 中查找 `open the middle drawer of the cabinet`，得到全局 `task_index=19`，再定位该任务的 43 条示范。下表按同一规则从清单的 `groups` 和 `sizes` 读出。

| 套件中的任务 0 | 数据任务编号 | 操作 | 训练轨迹 / 帧 | 验证轨迹 / 帧 |
| --- | ---: | --- | ---: | ---: |
| Spatial | 34 | 将指定黑碗放到盘子上 | 36 / 3,566 | 9 / 921 |
| Object | 24 | 将字母汤罐放入篮子 | 35 / 5,435 | 9 / 1,432 |
| Goal | 19 | 拉开柜子中间抽屉 | 34 / 4,722 | 9 / 1,297 |
| Long（`libero_10`） | 5 | 将字母汤和番茄酱都放进篮子 | 26 / 7,474 | 7 / 2,097 |
| 合计 | | | 131 / 21,197 | 34 / 5,747 |

[`configs/dataset.yaml`](https://github.com/NayukiChiba/VLA-Manipulation/blob/main/configs/dataset.yaml) 固定 `repo`、`revision`、`instructions`、划分种子 `split_seed: 42` 和比例 `validation_fraction: 0.2`。[分区函数 `split_demos`](https://github.com/NayukiChiba/VLA-Manipulation/blob/main/src/vla_manipulation/domain/learning/dataset.py) 按以下顺序处理每个任务。

1. 原始指令必须全文匹配且唯一。相同任务不能重复分配给其他套件。每个任务至少有两条轨迹。
2. 对轨迹编号 `eid`，计算字符串 `42/<eid>` 的 UTF-8 字节的 SHA-256，按摘要升序排列。在 Goal 的 43 条轨迹里，取前 `round(43 × 0.2) = 9` 条作验证，余下 34 条训练。验证条数最少 1 条，最多总数减 1。
3. 对两个分区分别按轨迹号升序写入清单。每条轨迹的全部帧归入同一分区。训练、验证共享任务，不能把验证误差解释为未见任务上的泛化表现。

这些原始指令还会进入[指令检索](../experiments/improvement.md)的候选库。开发表达和正式改写不进入库。ACT 输入只包含相机和机器人状态。

## 准备与核查

### 1. 确认环境和磁盘 {#paths}

以下命令在目标机器的项目根目录执行。先完成[安装与平台选择](../../deployment/index.md)，激活 `download` 打印的环境。两个数据命令都需要 NumPy、PyArrow、PyAV 和 Hugging Face Hub。命令本身不训练模型。普通 local 主机只需数据依赖。Colab 先[挂载 Drive](../../deployment/colab.md#storage)。AutoDL 首次在空归档上必须用 [`download --training`](../../deployment/local-gpu.md#reproduce) 初始化设备标记并准备示范，只装依赖会导致两个数据命令在设备检查时停止。

```bash
python -c "from configs import paths; print(paths.platform, paths.dataset_dir)"
python -c "import av, huggingface_hub, numpy, pyarrow; print('data imports OK')"
```

默认 `dataset_dir` 是工作区的 `data/libero/`。**光解码后的数组就约 9.87 GiB**。每帧两幅 256 × 256 × 3 的 8 位 RGB 图像，另加 15 个 32 位浮点数，共 `26,944 × (2 × 256 × 256 × 3 + 15 × 4)` 字节。还要为下载的上游分片、临时文件、环境和训练断点留出空间。Colab 上这批数组默认留在临时磁盘，会话结束后可重建。

### 2. 下载与解码 {#prepare}

首次准备需能访问上游仓库。若 `download --training` 已通过，跳到下一步即可。资源自检先查现有数据，遇到缺失文件时才准备示范。显式执行下列命令会重新生成数组，避免与正在读取同一目录的训练进程并发。

```bash
python main.py act data prepare
```

从 [`prepare_data`](https://github.com/NayukiChiba/VLA-Manipulation/blob/main/src/vla_manipulation/infrastructure/datasets/prepare.py) 进入 [`demonstrations.py`](https://github.com/NayukiChiba/VLA-Manipulation/blob/main/src/vla_manipulation/infrastructure/datasets/demonstrations.py)，可以沿终端输出定位进度。

| 阶段 | 代码与输入 | 做完了什么 |
| --- | --- | --- |
| 读取索引 | `_download` 先取 `data/*` 和 `meta/*`，`_load_tables` 按全局 `index` 排序 | 核对总帧数和轨迹数，每条轨迹的 `frame_index` 从 0 连续递增，轨迹归属唯一 |
| 导出数值 | `prepare` 读取选中的 `observation.state`、`action` | 检查形状和有限值，逐轨迹保存 15 列。仅将训练帧转成 float64 计算逐列均值、总体标准差、最小值和最大值。标准差下限为 `1e-6` |
| 定位视频 | `prepare` 对每台相机独立计算 `round(timestamp × fps)` | 分片内的终点减起点必须等于轨迹长度。此时先打印 `sizes`，视频还未全部解码 |
| 写入图片 | `_download` 只取所需视频分片，`_decode` 按分片顺序读取 | 将帧转为 `rgb24`，核对尺寸和像素取值跨度。单条轨迹的相机文件写完后将 `.part` 改名为 `.npy` |
| 发布清单 | `prepare` 最后写 `manifest.json` | 终端返回 `cache`、`sha256`、`sizes`、`fps` 和 `video_files`。最后一项是视频分片数 |

### 3. 只读检查 {#check}

```bash
python main.py act data check
```

以下是默认配置与随仓库清单对应的预期结果。可用本页开头的代码核对轨迹数、帧数与文件摘要。

```json
{
  "cache": "9351c75956afdefb",
  "sha256": "aea898da314617bd4eb1551bfc54809db00eb8a3480499d02b589ef29b5fa212",
  "episodes": 165,
  "frames": 26944
}
```

- `cache` 是保留的返回字段，取数据配置序列化后 SHA-256 的前 16 位，标识 `dataset_dir` 下的子目录。默认完整路径为 `data/libero/9351c75956afdefb/`。配置 `dataset_dir` 时只指定上一级。
- `sha256` 来自 `manifest.json` **原始文件字节**。直接读取 JSON 再保存可能改变键顺序或空白，导致摘要变化。
- `verify_dataset` 检查清单与当前数据配置、分区互斥性、轨迹长度，以及每个数组的数据类型和形状。它不重新解码视频，也不逐字节核验每个数组。跨机器迁移时应另核对文件校验值。
- `act data check` 只报告摘要。`download --training` 与 `act train`、`act resume` 才会比对 `configs/training.yaml` 中的 `dataset_sha256`。任何不一致都应先追查来源。

### 4. 查看一条示范 {#arrays}

默认清单中，Long 训练轨迹 8 共 259 帧。它与另外 164 条示范按同一规则保存，每条三份文件。清单中的 `lengths` 以字符串轨迹号为键。

| 文件 | 数据类型与形状 | 内容 |
| --- | --- | --- |
| `8.npy` | float32，`[259, 15]` | 前 8 列为状态，后 7 列为控制动作 |
| `8_0.npy` | uint8，`[259, 256, 256, 3]` | 外部相机 RGB，按时间、高、宽、通道排列 |
| `8_1.npy` | uint8，`[259, 256, 256, 3]` | 腕部相机 RGB，与外部相机和状态逐帧对齐 |

准备好数据后，在项目 Python 解释器中按只读方式查看。下面调用与 `act data check` 相同的数据接口，假设已按目标平台准备好目录。

```python
import numpy as np

from configs import paths, training_config
from src.vla_manipulation.api import prepare_data

info = prepare_data(check=True)
assert info["sha256"] == training_config["dataset_sha256"]
root = paths.dataset_dir / info["cache"]
values, front, wrist = [
    np.load(root / name, mmap_mode="r", allow_pickle=False)
    for name in ("8.npy", "8_0.npy", "8_1.npy")
]
print(values.shape, front.shape, wrist.shape)
print("state", values[0, :8], "action", values[0, 8:])
```

## 故障定位 {#errors}

| 现象 | 检查与处理 |
| --- | --- |
| 找不到 `manifest.json` 或只有 `.part` | 核对 `dataset_dir`、配置目录键和前一次解码是否完成。缺文件时停止使用该目录的任务，再执行 `act data prepare` |
| 指令缺失、歧义或重复 | 比较 `configs/dataset.yaml` 的原句与锁定任务表，检查大小写、标点和对应套件 |
| 示范帧不连续、视频提前终止 | 检查上游修订、分片和磁盘余量。先保留异常副本，重新取得对应分片后重建，禁止手工补帧 |
| 示范数组损坏 | 按报错中的轨迹号与相机后缀定位文件。若从别处复制，先核验源文件和传输是否完整 |
| 清单摘要不匹配 | 用参考清单对照 `settings`、`groups`、`lengths` 和 `stats`，保留原始字节。自定义数据要另行登记新实验，避免直接覆盖原协议的摘要 |

检查通过后进入[无语言 ACT 训练](./act.md)。要改动分区算法，先运行 `python -m pytest -q tests/test_dataset.py tests/test_reference.py`，分别核对划分规则和已提交记录。
