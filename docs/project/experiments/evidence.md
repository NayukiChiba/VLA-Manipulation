# 从回合包逐帧复核一次抓取

机器人需要把盘子和小瓷碗之间的黑碗放到盘上。**第 42 步，夹爪第一次收到闭合命令。模型做这个决定时看到的是哪一帧？** 展开这条 83 步的 SmolVLA 轨迹，可以从动作块找到推理时的画面，再从两指位置和终止记录确认之后发生了什么。

| 第 0 帧 · 0.00 秒 | 第 83 帧 · 4.15 秒 |
| --- | --- |
| ![重置后，黑碗在盘子与小瓷碗之间。左侧为外部相机，右侧为腕部相机](../figures/initial.png) | ![环境报告成功时，左侧可见机械臂位于盘子上方，右侧可见碗和盘沿](../figures/terminal.png) |

两张图直接取自同一个 ZIP 的 `initial.png` 和 `terminal.png`。每张左半为外部相机，右半为腕部相机，各 256 × 256 像素。右侧画面会随机械臂一起移动。

[找到原始包](#files) · [对齐时间轴](#frames) · [查夹爪指令](#gripper) · [检查限幅](#clipping) · [逐帧读视频](#video) · [复算耗时](#timing)

## 1　找到原始包并确认身份 {#files}

从仓库根目录打开[已提交的参考目录](https://github.com/NayukiChiba/VLA-Manipulation/tree/main/tests/fixtures/reference/benchmark_b6ca1929ef97b1f5)。按[开发机离线步骤](../usage/quickstart.md#offline)准备 Python 3.12 环境。下列代码块均可独立运行，只读仓库内的样本。除视频解码外，全部使用项目基础依赖和 Python 标准库。

```text
tests/fixtures/reference/
├── SHA256SUMS
└── benchmark_b6ca1929ef97b1f5/
    ├── plan.json
    └── smolvla_standard_libero_spatial_t0_s42_i1.zip
```

文件名中的 `smolvla_standard` 表示原始策略与标准工况，`libero_spatial_t0` 表示 Spatial 套件任务 0，`s42_i1` 表示评测种子 42、初态 1。[两次 77 步的开发回放](../control/baseline.md#replay)用初态 0。找对应视频时要对齐完整回合名。

| 想查什么 | 打开哪个文件 | 读取位置 |
| --- | --- | --- |
| 这条记录属于哪批实验 | 包外 `plan.json`、包内 `result.json` | `plan.json` 原始字节的 SHA-256 对应 `signature`。前 16 位组成目录后缀 |
| 哪张卡、哪个模型、哪个初态 | `config.json` | `runtime`、`model`、`evaluation`、`case`。包内参数已覆盖到当前回合 |
| 实际给模型的指令是什么 | `result.json` | `task`、`language.input`、`language.instruction`。该样本三者相同 |
| 每步发送什么、收到什么 | `steps.jsonl` | 一行一个控制步，含动作块编号、限幅前后动作、执行后状态与终止标志 |
| 动作前后的画面 | `initial.png`、`episode.mp4`、`terminal.png` | 两张原始 RGB 截图与包含全过程的有损视频 |
| 文件字节是否一致 | 包外 `SHA256SUMS` 与包内 `manifest.json` | 前者登记清单和 ZIP 等文件，后者登记包内其余 6 个文件 |

下例先用 [audit](./protocol.md#独立复算) 按运行配置核验，再独立检查包内文件和清单首项。计算摘要时保留原始字节，重新格式化 JSON 会改变摘要。

```python
import json
from hashlib import sha256
from zipfile import ZipFile

from configs import paths
from src.vla_manipulation.api import audit

study = paths.root / "tests/fixtures/reference/benchmark_b6ca1929ef97b1f5"
packet = study / "smolvla_standard_libero_spatial_t0_s42_i1.zip"
status = audit(study, progress=True)
print(status["verified"], status["total"], status["errors"])

plan = (study / "plan.json").read_bytes()
with ZipFile(packet) as archive:
    manifest = json.loads(archive.read("manifest.json"))
    for name, expected in manifest.items():
        assert sha256(archive.read(name)).hexdigest() == expected, name
    cfg = json.loads(archive.read("config.json"))
    result = json.loads(archive.read("result.json"))

assert sha256(plan).hexdigest() == result["signature"] == status["signature"]
assert json.loads(plan)["cases"][0] == cfg["case"]
assert result["key"] == packet.stem
assert (
    result["task"] == result["language"]["input"] == result["language"]["instruction"]
)
print(cfg["commit"][:7], cfg["runtime"]["gpu"], cfg["model"]["revision"][:8])
print(result["language"]["input"])
```

```text
1 1200 0
db4129c NVIDIA GeForce RTX 4090 D 1611e7bf
pick up the black bowl between the plate and the ramekin and place it on the plate
```

第一行表示当前参考目录只附 1 个有效包，计划 1,200 个，目录内记录的异常尝试为 0。它无法说明远端完成进度或总体成功率。第二行依次给出执行提交、GPU 与基座修订。核对整个参考集的外层摘要时，运行 `uv run --no-sync pytest -q tests/test_reference.py`。

## 2　把动作、状态和帧放到同一条时间轴 {#frames}

[run_episode](https://github.com/NayukiChiba/VLA-Manipulation/blob/main/src/vla_manipulation/application/use_cases/evaluation/episode.py) 调用 `advance` 执行一个动作，再把新观测交给 [rollout.py](https://github.com/NayukiChiba/VLA-Manipulation/blob/main/src/vla_manipulation/infrastructure/simulation/rollout.py) 的 `record`。因此视频从第 0 帧开始，日志从第 1 步开始。每步推进 1 / 20 秒仿真时间。

| 时刻 | 状态在哪 | 怎样读这一刻 |
| --- | --- | --- |
| 第 0 帧 | `result.json` 顶层 `state` | 重置并稳定后的初始状态。策略从这里生成第 1 块 |
| 第 k 帧，k ≥ 1 | `steps.jsonl` 第 k 行，即列表 `rows[k - 1]` 的 `state` | 已执行该行的 `action`。执行前的状态对应第 k − 1 帧 |
| 第 40 帧，2.00 秒 | `rows[39]` | 第 4 块执行完毕，用当前两路图像与状态生成第 5 块 |
| 第 41、42 帧，2.05、2.10 秒 | `rows[40]`、`rows[41]` | 分别执行第 5 块的第 1、2 个动作。两帧之间没有新的模型调用 |
| 第 83 帧，4.15 秒 | `rows[82]` | 最后一个动作后的状态。环境报告成功，停止执行 |

`state` 有 8 维，依次为末端位置（米）、三维轴角（弧度）、两指各自的关节位置（米）。视频每帧都记录双路画面。模型只在取新动作块时读取当前观测，录像中相邻的两帧可能共用同一次预测。详见[观测字段](../control/policy.md#模型看到了什么)与[动作前缀](../control/policy.md#预测与执行)。

## 3　第 42 步的闭合命令来自哪一帧 {#gripper}

先找 `action[6]` 首次为正的记录，再向前找同一 `chunk` 的第一步。该步执行前一帧就是模型的输入。这里直接使用日志里的块号，这个方法也适用于执行长度会变化的[调度策略](./improvement.md#开发回放与冻结判据)。

下面先打印首次闭合步、块号和推理观测帧。其余各列依次为**步号、仿真秒数、块号、夹爪命令、末端 z、左指位置、右指位置**。最后三列统一换算成毫米。`peak` 找出首次闭合命令之后的末端最高点。

```python
import json
from zipfile import ZipFile

from configs import paths

study = paths.root / "tests/fixtures/reference/benchmark_b6ca1929ef97b1f5"
packet = study / "smolvla_standard_libero_spatial_t0_s42_i1.zip"
with ZipFile(packet) as archive:
    result = json.loads(archive.read("result.json"))
    rows = [json.loads(line) for line in archive.read("steps.jsonl").splitlines()]

hz = result["config"]["evaluation"]["control_hz"]
states = [result["state"]] + [r["state"] for r in rows]
assert [r["step"] for r in rows] == list(range(1, len(states)))
assert len(states) == result["frames"]
close = next(r for r in rows if r["action"][6] > 0)
start = next(r["step"] for r in rows if r["chunk"] == close["chunk"])
peak = max(rows[close["step"] - 1 :], key=lambda r: r["state"][2])
print(close["step"], close["chunk"], start - 1)
for k in (40, 41, 42, 50, peak["step"], len(rows)):
    record = rows[k - 1]
    z, left, right = (states[k][i] * 1000 for i in (2, 6, 7))
    grip = record["action"][6]
    print(
        f"{k:2} {k / hz:.2f} {record['chunk']} {grip:+.3f} {z:7.2f} {left:5.2f} {right:6.2f}"
    )
```

```text
42 5 40
40 2.00 4 -0.974  943.78 39.79 -39.80
41 2.05 5 -0.992  932.61 39.80 -39.80
42 2.10 5 +0.990  922.19 39.42 -39.41
50 2.50 5 +1.000  922.33  6.78 -11.55
68 3.40 7 +1.000 1057.73  2.22  -2.50
83 4.15 9 +1.000  943.21  3.11  -2.44
```

- **第 40 帧**提供了第 5 块的输入。第 41 步仍是负值，下一步切到正值。若想找模型决定闭合时能看到的物体位置，从 2.00 秒开始看。
- **第 42 到 50 步**，左指位置从 39.42 mm 减到 6.78 mm，右指从 −39.41 mm 变为 −11.55 mm。夹爪命令切换后，两指仍在运动。首次正值只能定位发出闭合命令的时刻，物体接触需要另外的观测。
- **第 68 步**，末端 z 达到闭合之后的最高点 1,057.73 mm。用外部视角看移动方向，再用腕部视角检查碗的位置。这里测量的是机械臂末端高度，包内没有碗的逐步三维坐标。

## 4　从第 26 步区分目标增量与实际位移 {#clipping}

`raw` 已经是输出处理器解归一化后的七维命令。[限幅逻辑](https://github.com/NayukiChiba/VLA-Manipulation/blob/main/src/vla_manipulation/domain/policy/episode.py)检查有限值并逐维截到 `[-1, 1]`，结果存入 `action`。下例独立重算每个分量，分别统计发生限幅的步数和各维越界次数。

```python
import json
from collections import Counter
from math import isfinite
from zipfile import ZipFile

from configs import paths

study = paths.root / "tests/fixtures/reference/benchmark_b6ca1929ef97b1f5"
packet = study / "smolvla_standard_libero_spatial_t0_s42_i1.zip"
with ZipFile(packet) as archive:
    result = json.loads(archive.read("result.json"))
    rows = [json.loads(line) for line in archive.read("steps.jsonl").splitlines()]

hits = Counter()
changed = []
for row in rows:
    raw = row["raw"]
    assert len(raw) == 7 and all(map(isfinite, raw))
    assert [max(-1.0, min(1.0, x)) for x in raw] == row["action"]
    hits.update(i for i, x in enumerate(raw) if abs(x) > 1)
    if raw != row["action"]:
        changed.append(row["step"])
assert len(changed) == result["clipped_steps"]
print(len(changed), sorted(hits.items()))
before, after = rows[24:26]
command_mm = 50 * after["action"][2]
moved_mm = 1000 * (after["state"][2] - before["state"][2])
print(after["step"], round(after["raw"][2], 4), command_mm, round(moved_mm, 2))
```

```text
48 [(2, 1), (6, 47)]
26 -1.0205 -50.0 -12.06
```

本回合有 48 步发生限幅。其中 47 次在索引 6 的夹爪命令上，另一次在索引 2 的 z 平移命令上。若同一步多维越界，`clipped_steps` 仍只加一。

第 26 步的 z 命令从 −1.0205 限到 −1。按[相对控制器的缩放](../control/policy.md#七维动作怎样进入控制器)，目标增量为 −50 mm。第 26 帧和第 25 帧的末端高度相减得到 −12.06 mm。统计实际运动距离应从相邻状态取差，直接累加命令会把目标增量误当成测量值。

## 5　逐帧查看原视频 {#video}

只想播放时，用系统归档工具打开[参考 ZIP](https://github.com/NayukiChiba/VLA-Manipulation/blob/main/tests/fixtures/reference/benchmark_b6ca1929ef97b1f5/smolvla_standard_libero_spatial_t0_s42_i1.zip)，把 `episode.mp4` 提取到单独的查看目录，按上表时间暂停。避免把额外文件写回原始清单。播放器若只显示整秒，可用下面的方法从头顺序解码，避免依赖拖动进度条的精度。

这一段需要 `pyproject.toml` 的 `data` 可选依赖组提供 PyAV。在使用仓库本地虚拟环境的开发机上，缺少 `av` 时先执行 `uv sync --locked --inexact --extra data`。代码在内存中读取 ZIP，逐帧检查显示时间戳 `pts × time_base`，最后输出解码帧数和流时长（秒）。

```python
from fractions import Fraction
from io import BytesIO
from zipfile import ZipFile

import av

from configs import paths

study = paths.root / "tests/fixtures/reference/benchmark_b6ca1929ef97b1f5"
packet = study / "smolvla_standard_libero_spatial_t0_s42_i1.zip"
with ZipFile(packet) as archive:
    video = archive.read("episode.mp4")

with av.open(BytesIO(video)) as stream:
    track = stream.streams.video[0]
    print(track.codec_context.name, track.width, track.height, track.average_rate)
    count = 0
    for k, frame in enumerate(stream.decode(video=0)):
        assert frame.pts * frame.time_base == Fraction(k, 20)
        if k in (0, 40, 41, 42, 50, 68, 83):
            print(k, frame.time)
        count += 1
    print(count, float(track.duration * track.time_base))
```

```text
h264 512 256 20
0 0.0
40 2.0
41 2.05
42 2.1
50 2.5
68 3.4
83 4.15
84 4.2
```

在已有 Pillow 的 Jupyter 环境中，可在 `print(k, frame.time)` 下方同级加一行 `display(frame.to_image())`，直接查看选中的 7 帧。`display` 可从 `IPython.display` 导入，Pillow 在 `analysis` 依赖组。解码后的画面适合定位动作。比对首帧像素应读取无损的 `initial.png`。

| 摘要 | 校验对象 | 本样本 SHA-256 前 12 位 |
| --- | --- | --- |
| `manifest.json` 的 `initial.png` | PNG 压缩文件的字节 | `cbdc159ac1e6` |
| `result.json` 的 `initial_sha256` | 初始双视角横向拼接为 512 × 256 后的 RGB 字节 | `4b50cc4597ec` |
| `result.json` 的 `rgb_sha256` | 按相机分别取原始 RGB 字节 | 外部 `79f7c7e0c49e`，腕部 `64d983c8bbd3` |
| `result.json` 的 `video_sha256` | 编码后的整份 `episode.mp4` | `a1357f9648d6` |

图像和视频的写入见 [evidence.py](https://github.com/NayukiChiba/VLA-Manipulation/blob/main/src/vla_manipulation/infrastructure/simulation/evidence.py)。首末截图来自编码前的数组。H.264 解码可能改变像素，不能把解码首帧的摘要直接与原始 RGB 比较。

## 6　复核成功时刻和耗时 {#timing}

[环境适配器](https://github.com/NayukiChiba/VLA-Manipulation/blob/main/src/vla_manipulation/infrastructure/simulation/libero.py)每步读取 `info["is_success"]`。控制循环优先判成功，然后检查环境终止、截断或达到步数上限。以下断言专用于这个成功样本，检查前 82 步均未结束，最后一行与回合汇总一致。

```python
import json
from math import ceil
from statistics import median
from zipfile import ZipFile

from configs import paths

study = paths.root / "tests/fixtures/reference/benchmark_b6ca1929ef97b1f5"
packet = study / "smolvla_standard_libero_spatial_t0_s42_i1.zip"
with ZipFile(packet) as archive:
    result = json.loads(archive.read("result.json"))
    rows = [json.loads(line) for line in archive.read("steps.jsonl").splitlines()]

assert all(not r["success"] and r["reason"] is None for r in rows[:-1])
last = rows[-1]
assert last["success"] == result["success"] is True
assert last["reason"] == result["reason"] == "success"
assert last["step"] == len(rows) == result["steps"]
print(last["step"], last["action"][6], last["reason"])

times = sorted(result["inference_ms"])
assert len(times) == last["chunk"] == result["chunks"]
p95 = times[ceil(0.95 * len(times)) - 1]
print(len(times), round(median(times), 2), round(p95, 2), round(sum(times), 2))
loop = result["loop_seconds"]
print(round(loop, 4), round(len(rows) / loop, 2), round(result["elapsed_seconds"], 2))
```

```text
83 1.0 success
9 157.9 167.47 1429.9
3.2923 25.21 14.51
```

第 83 步夹爪命令仍为 +1，环境已报告成功。第 9 块执行了 3 步，后续动作被丢弃。录像到这里结束，无法据此断言夹爪后来松开或物体持续稳定。归档可以复核日志与画面是否一致，没有保存完整物理轨迹供离线重新判定接触。

| 时间或频率 | 本回合读数 | 实际测量范围 |
| --- | --- | --- |
| 最后一个状态的仿真时刻 | 83 / 20 = 4.15 秒 | 从初态开始推进了 83 次 |
| 视频时长 | 84 / 20 = 4.20 秒 | 第 0 帧也占用一帧显示时长，最后一帧从 4.15 秒开始显示 |
| 模型调用 | 9 次，中位 157.90 ms，P95 为 167.47 ms | 每次生成一块，预热另计。9 个观测值按升序取第 9 个即本例 P95 |
| 块调用累计 | 1,429.90 ms | 对 `inference_ms` 求和，已包含在控制循环内 |
| 控制循环 | 3.2923 秒，25.21 步/秒 | `83 / loop_seconds` 是墙钟吞吐量。仿真仍按 20 Hz 推进 |
| 回合总耗时 | 14.51 秒 | `elapsed_seconds` 还覆盖环境创建、预热、关闭和视频处理等阶段。该回合的编码与回读耗时约 0.85 秒 |

**统计边界。** 这次核对只覆盖一个初态。复查自己的批次时，在 `paths.archive_dir/eval/<清单名>/` 找清单和 ZIP，先查 `audit(目录, progress=True)`。清单完整后再按[种子汇总与配对协议](./protocol.md#统计口径)计算总体指标。单次回放、批次进度和多种子成绩需要各自的分母。
