# SmolVLA 基线，从第一帧到第 77 步

基线回答一个具体问题。给定 **同一条语言指令、相同的物体位置和机器人姿态**，公开权重能否让仿真器报告成功？这里加载已经在 LIBERO 上训练的 `lerobot/smolvla_libero`，没有梯度更新。训练自己的对照策略见 [ACT](./act.md)。

只读代码或日志时，可以直接到[复算真实回合](#replay)。要产生新的记录，先按[部署说明](../deployment/index.md)在目标 GPU 上设置平台和激活环境。`download --training` 已经执行一次预留回合。下列步骤用于分开调试各环节或做两次独立复跑。

## 1　先单独检查相机 {#setup}

```bash
python main.py baseline setup
```

终端会先打印 `run_id=smolvla_libero_spatial_s42_…Z`。后缀使用 UTC 时间，换一次进程就会产生一个新编号。记下它。以下两个根目录可以用这条命令查到。

```bash
python -c "from configs import paths; print(paths.runs_dir, paths.snapshots_dir)"
```

1. 打开 `snapshots_dir/<run_id>/config.json`，核对提交、设备、Python、依赖版本和 `evaluation`。默认测试 Spatial 任务 0，种子 42、初态 0，20 Hz 相对控制。单回合入口只接受 Spatial 套件中编号 0–9 的任务。
2. 查看 `runs_dir/<run_id>/initial.png`。左半是外部相机，右半是腕部相机，各 256 × 256 像素。确认两幅都能看清场景，视角有区别，目标物体在合理位置。
3. 打开同目录的 `initial.json`，读 `task`、`state`、`initial_sha256`。这里的哈希取自拼接后的原始像素，直接给压缩后的 PNG 算摘要会得到另一个值。
4. 确认 `result.json` 中 `command` 为 `setup`。这一步到首帧就结束，目录里没有逐步日志或视频是正常的。后续 `verify` 要用两个 `eval` 编号。

定位源码时，从 [baseline.run](https://github.com/NayukiChiba/VLA-Manipulation/blob/main/src/vla_manipulation/infrastructure/simulation/baseline.py) 进入 [libero.environment](https://github.com/NayukiChiba/VLA-Manipulation/blob/main/src/vla_manipulation/infrastructure/simulation/libero.py)。环境按 `initial_state` 取初态、按 `seed` 重置，检查两路图像非空、状态有 8 个有限值、控制器接受 7 维增量。退出上下文时释放仿真器。

## 2　加载权重并跑一个回合 {#eval}

```bash
python main.py baseline eval
```

命令会重新创建场景，从新编号开始。首次获取模型需要联网。模型修订和视觉语言骨干修订分别由 `configs/model.yaml` 的 `revision` 和 `vlm_revision` 指定。

- [load_policy](https://github.com/NayukiChiba/VLA-Manipulation/blob/main/src/vla_manipulation/infrastructure/policies/smolvla.py) 从同一快照装配策略、输入和输出处理器。每个新回合先重置三者。图像从 HWC 转成 CHW 并除以 255，与 8 维状态、原始任务文本一起交给输入处理器。
- 模型一次给出形状为 `[1, 50, 7]` 的动作块。基线只把前 10 步送给输出处理器，恢复到控制量尺度，再逐步执行。控制过程中每一步保存新状态，但直到当前执行段结束才根据新观测重新推理。详见[策略接口](./policy.md)。
- `run_episode` 逐维将有限动作限制在 `[-1, 1]`，每执行一步就读取 `info["is_success"]`。判定顺序是成功、环境终止、截断或达到步数上限。即使成功发生在最后允许的一步，也优先记成功。空动作块、非有限值和错误维数会抛出异常。
- 结束后拼接首帧与每步新观测，编码 MP4，再解码检查分辨率和帧数。最后看 `result.json` 的 `success` 和 `reason`。`timeout` 表示已完成一次失败评测，进程本身可以正常退出。

::: details 展开实际控制循环，逐行对应 predict、advance 与 record

以下代码随站点从 `application/use_cases/evaluation/episode.py` 读取。`predict` 接收观测，`advance` 向环境提交一个动作，`record` 保存动作执行后的状态。批量与单回合共用这段实现。

<<< ../../src/vla_manipulation/application/use_cases/evaluation/episode.py

:::

### 检查本地权重

```bash
python main.py baseline describe
```

该命令以 `local_files_only=True` 查找锁定快照，检查处理器、状态和动作的统计量，列出张量分组与文件 SHA-256。用 `sha256["model.safetensors"]` 对照[仓库的模型记录](https://github.com/NayukiChiba/VLA-Manipulation/blob/main/outputs/runs/reference/smolvla.json)。`serialized_elements` 按磁盘张量统计，不能直接当成独立可训练参数量。

`describe` 跳过平台绑定。如果在 AutoDL 上刚跑通评测，另开进程却找不到模型，先确认宿主的 `HF_HOME` 是否与评测进程一致。可以在已激活的训练机解释器中先绑定当前平台，再检查文件。以下代码不调用模型推理。

```python
from src.vla_manipulation.launchers.download import configure_runtime

configure_runtime()
from src.vla_manipulation.api import describe_model

print(describe_model()["sha256"]["model.safetensors"])
```

## 3　复算真实回合 {#replay}

下面的代码只读 Git 中的[两次回放](./quickstart.md#offline)，不需要本地安装 Torch。它分别从逐步日志和汇总中取数，遇到步号断裂、视频改变或首末帧数量不符会在断言处停止。适合在根目录的项目 Python 解释器里执行。

```python
import json
from hashlib import sha256
from statistics import median

from configs import paths

for stamp in ("153544449552", "153657015265"):
    name = f"smolvla_libero_spatial_s42_20261214T{stamp}Z"
    folder = paths.root / "outputs/runs" / name
    result = json.loads((folder / "result.json").read_bytes())
    rows = [json.loads(line) for line in (folder / "steps.jsonl").read_bytes().splitlines()]
    video = (folder / "episode.mp4").read_bytes()
    assert sha256(video).hexdigest() == result["video_sha256"]
    assert [r["step"] for r in rows] == list(range(1, result["steps"] + 1))
    assert len(rows) + 1 == result["frames"]
    assert rows[-1]["reason"] == result["reason"]
    clipped = sum(r["raw"] != r["action"] for r in rows)
    calls = len({r["chunk"] for r in rows})
    assert clipped == result["clipped_steps"]
    assert calls == result["chunks"] == len(result["inference_ms"])
    print(stamp, len(rows), calls, clipped, result["frames"], result["reason"])
    print(round(result["loop_seconds"], 2), round(median(result["inference_ms"][1:]), 2))
```

预期先输出编号后缀、步数、推理次数、发生限幅的步数、帧数和终止原因。第二行是控制循环秒数和去掉首次调用后的推理中位数（毫秒）。

```text
153544449552 77 8 69 78 success
16.51 922.82
153657015265 77 8 69 78 success
10.94 704.01
```

**第 1 步**，日志中 `raw[6]` 约为 −1.000526，执行时 `action[6]` 为 −1，计一次限幅。同一步多维超界也只计一次。`state` 记录执行后的状态，执行前的状态在 `result.json` 的顶层 `state`。

**第 77 步**，前七次推理各执行十步，第八次只执行七步就完成任务，余下三步丢弃。同一条记录有 78 帧，因为第 0 帧展示首个动作前的场景。仿真经过 77 ÷ 20 = 3.85 秒，第一次运行实际用了 16.51 秒进行控制，折合约 4.66 步/秒。`elapsed_seconds` 还含依赖、场景、模型准备和视频处理，第一次约 63.06 秒。三个时间回答的是不同问题。

这里手工略去首个动作块，以展示冷启动影响。正式批量流程在计时前单独预热并同步 CUDA，统计用批量日志中的全部有效块。不能把上面两个数字当作完整基准的延迟。

## 4　复跑，并定位第一处差异 {#verify}

在训练机的另一进程再执行一次 `python main.py baseline eval`。把两个 `eval` 编号依次传给 `verify`，省略父目录和斜杠。使用本页的现成样本时可直接运行下例。

```bash
python main.py baseline verify smolvla_libero_spatial_s42_20261214T153544449552Z smolvla_libero_spatial_s42_20261214T153657015265Z
```

[compare](https://github.com/NayukiChiba/VLA-Manipulation/blob/main/src/vla_manipulation/infrastructure/storage/compare.py) 先检查两套目录不同、运行编号正确、步号连续、终止标记与摘要一致，再比较提交、模型、环境参数、任务和运行时。条件不同会直接报错。条件相同后还要读返回值，命令成功退出并不保证轨迹相同。

| 现象 | 下一步 |
| --- | --- |
| `same_initial_state=false` | 比较初态编号、重置种子和初始状态向量，再查场景版本 |
| `same_initial_images=false` | 比较相机顺序、场景、渲染器和图像摘要 |
| `first_different_step=N` | 从 1 计数，比较两份 `steps.jsonl` 的第 N 行。先看前一行的状态，再看本步 `chunk`、`raw`、`action` 和新状态 |
| 轨迹一致而 `same_video=false` | 分别检查画面与编码器。该字段比较文件字节摘要，视频压缩差异也会改变结果 |

如果只有 `setup` 的摘要，直接按上文复算会因缺少 `steps` 而失败。挑选记录时按 `command` 过滤，避免按目录时间猜测。

```python
import json

from configs import paths

for path in sorted(paths.runs_dir.glob("smolvla_*/result.json")):
    row = json.loads(path.read_bytes())
    if row["command"] == "eval":
        print(row["run_id"], row["steps"], row["reason"])
```

## 5　从一个回合扩到四套件 {#batch}

先打印计划，随后在目标 GPU 任选开发样本或正式样本。`--limit 1` 限制本次新增数，重复执行会取下一项。

```bash
python main.py baseline plan
python main.py baseline dev --limit 1
python main.py baseline run --limit 1
```

`dev` 用每套任务 0 的保留初态 46。`run` 默认从 Spatial 任务 0 的初态 1 开始，接着是初态 2。两条命令各自产生 `study=… commit=…`，这时找 `archive_dir/studies/<批次>/` 内的 ZIP。单回合的 `verify` 不能读取 ZIP。用[批量核验示例](./protocol.md#独立复算)读取基准，查看 `verified` 和 `next`，再决定是否执行剩余回合。

## 出错停在哪一步 {#errors}

已打印 `run_id` 后，优先读 `runs_dir/<run_id>/error.json` 中的 `stage` 和异常类型。尚未创建编号就报错时，先看 CLI 参数、配置和平台检查。

| stage | 保留的线索与重试条件 |
| --- | --- |
| `dependencies` | 核对当前解释器、仿真依赖组与安装日志，确认在正确的虚拟环境内 |
| `device` | 对照驱动、Torch CUDA 构建和可见设备。请求 CUDA 失败会停止 |
| `environment` | 检查 EGL、资产、控制模式、初态编号和图像，先让 `setup` 通过 |
| `model` | 用 `describe` 核对本地快照和处理器，检查视觉语言骨干修订和可用显存 |
| `episode` | 读最后一条完整 JSON 行。检查动作维数、非有限值和最后的观测 |
| `video` | 逐步日志可能已写完，仍需检查磁盘、FFmpeg 与回读帧数。修复后重跑，保留故障目录 |

单回合重试生成新编号。已有批量记录按[恢复规则](./reproduction.md)处理，两种目录不能互换。
