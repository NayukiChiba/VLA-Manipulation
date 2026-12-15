# 核验归档与断点续训

先判断上次停在哪一步。单回合按 `smolvla_…` 编号复制文件，批量评测按计划校验 ZIP，ACT 按训练计划恢复完整状态。三种编号分别对应三个目录，SwanLab 的运行编号只用来查曲线。

| 手上有什么 | 可以做什么 |
| --- | --- |
| 两个完整的 `baseline eval` 编号 | [离开前同步，重连后读回](#mirror) |
| `study=benchmark_…` 或 `controlled_…` | [只读核验进度，继续未完成的回合](#batch) |
| `act_…` 和 `checkpoint` 输出 | [核对状态摘要，恢复到下一保存步](#act) |
| 只有 `reproduce` 的执行记录 | [重连后](#reconnect)对照原签名，再用原命令继续 |

## 断线后先找原会话 {#reconnect}

1. 在本机运行 `colab sessions`。原会话仍在线时优先接回该会话，核对原进程是否还在写入，运行中的任务保持原样。只丢失终端连接时，先不要再次启动训练。
2. 运行时已被回收时，[重新连接 GPU](./connect-gpu.md) 并立即[挂载 Drive](./mount-drive.md#authorize)。核对项目标志和设备身份。正式批次要求同一张卡，设备不同或身份不明时仅做只读复核，新实验使用[独立归档](./mount-drive.md#isolate)。
3. 新运行时在 `/content` 下取得原始提交，恢复 `platform: colab` 和原来的路径、实验配置。确认是空闲设备后，按[安装步骤](./robot-training.md#install)重建 Python 环境、权重和训练示范。只想读回单回合时装齐依赖即可。
4. [激活项目环境](./robot-training.md#activate)，核对 `git rev-parse HEAD`、`python main.py reproduce --plan`、Drive 中的 `plan.json` 和上次记录。模型修订、配置、提交或目录有差异，先查明原因再写入。

下面的检出示例只在**全新的运行时**使用，将 `ORIGINAL_COMMIT` 替换为原计划的完整提交号。用过此示例后，跳过安装页的首次克隆命令。历史 T4 批次有独立的[冻结提交说明](./notebooks.md#reproduce)。

```bash
set -e
cd /content
git clone --no-checkout https://github.com/NayukiChiba/VLA-Manipulation.git
cd VLA-Manipulation
git switch --detach ORIGINAL_COMMIT
git rev-parse HEAD
```

**同一份归档同时只能由一条命令写入。** [`exclusive()`](https://github.com/NayukiChiba/VLA-Manipulation/blob/main/src/vla_manipulation/infrastructure/runtime/runner.py) 使用运行时临时盘上的 `/content/vla-manipulation.lock`，只约束本机的 `reproduce` 进程。另一台主机、手动 `baseline run` 或 `act resume` 不受这把锁约束。

## 同步和恢复两次单回合 {#mirror}

在**原 Colab 终端**运行，先确认 Drive 仍然挂载。把占位符替换为[两次独立评测](./robot-training.md#runs)得到的编号，不能传 `setup` 的编号或同一个编号两次。

```bash
set -e
cd /content/VLA-Manipulation
source /content/py-env/VLA-Manipulation/bin/activate
mountpoint /content/drive
first=FIRST_EVAL_RUN_ID
second=SECOND_EVAL_RUN_ID
python main.py baseline verify "$first" "$second"
python -m scripts.colab.archive "$first" "$second"
```

[`mirror()`](https://github.com/NayukiChiba/VLA-Manipulation/blob/main/scripts/colab/archive.py) 在仓库与 Drive 的 `MyDrive/VLA-Manipulation/` 之间保留相对路径。默认每个编号复制下列 7 个文件。若自定义了 `episodes_dir` 和 `snapshots_dir`，两者都要位于仓库内，恢复时使用相同的相对路径。

```text
outputs/runs/episodes/<run_id>/
├── initial.json
├── initial.png
├── result.json
├── steps.jsonl
├── episode.mp4
└── terminal.png
configs/snapshots/<run_id>/config.json
```

脚本逐个检查来源文件、链接和目标冲突，再核对配置快照中的 `run_id`、`model`、`evaluation`、`commit`。复制后从目标侧再次验证两次评测。确认 `verified_files=14`、`runs` 为保存的两个编号、`reasons` 对应原终止原因。有轨迹差异时查看 `first_different_step`。

### 从 Drive 恢复到新会话 {#restore}

先完成重连及环境准备，再执行下面的反向复制。把两处占位符换回上次的编号。`--restore` 令 Drive 成为来源，文件放回新检出，再由 `baseline verify` 在新检出中重读。

```bash
set -e
cd /content/VLA-Manipulation
source /content/py-env/VLA-Manipulation/bin/activate
first=FIRST_EVAL_RUN_ID
second=SECOND_EVAL_RUN_ID
python -m scripts.colab.archive "$first" "$second" --restore
python main.py baseline verify "$first" "$second"
```

- `缺少文件` 时先看复制方向和编号。Git 中附带的两次历史 T4 样例只保留结果、动作日志和视频，可练习 `baseline verify`，无法做 14 文件同步。
- `归档冲突` 时保留两边原件。检查运行编号、提交和文件摘要，确认来源前不要覆盖。已有同名且内容一致的文件可重复核验。
- 原运行时丢失且从未同步时，Drive 上的批量 ZIP 无法还原那两次独立的单回合。需要新的验证记录时重新执行两次 `eval`。

## 复核批量评测进度 {#batch}

本节适用于当前版本启动的四套件基准。激活项目环境，在仓库根目录运行。下面的只读代码从当前配置复算基准签名，在 Drive 中寻找对应计划并逐个读取已发布的包。读取大批视频包需要时间。

```bash
python - <<'PY'
from configs import paths
from scripts.colab import configure
from src.vla_manipulation.api import audit, reproduce

assert paths.platform == "colab"
configure(paths)
versions = reproduce(plan=True)["versions"]
signature = versions["benchmark_signature"]
batch = paths.archive_dir / "eval" / ("benchmark_" + signature[:16])
print(batch)
status = audit(batch, progress=True)
assert status["signature"] == signature
assert status["commit"] == versions["benchmark"]
print(status["verified"], status["total"], status["errors"], status["next"])
PY
```

`verified` 是通过核验的回合数，`total` 是清单预算，`errors` 统计保留的异常记录，`next` 指向清单中首个缺失的回合。补测后早先的异常记录仍可保留。核验受控、候选和联调批次时，按[对应的批次编号](../../project/experiments/protocol.md#读取自己的归档)读取。

| 上次执行到哪里 | 核对完成后采用的命令 |
| --- | --- |
| 手动运行四套件基准 | `python main.py baseline run --limit 10` 最多新增 10 条，可按需重复 |
| 五组对照 | `python main.py ablate run ACT_RUN --limit 15`，换成原训练编号。上限只限定新增数量，起点可能在配对块中间 |
| 自动流程 | 再次执行原来的 `python main.py reproduce` 或保留原来的 `--through` 终点 |

[`StudyArchive.existing()`](https://github.com/NayukiChiba/VLA-Manipulation/blob/main/src/vla_manipulation/infrastructure/storage/eval.py) 检查归档的 ZIP 与清单归属，缺失的回合从原初态重新执行。若包损坏，保留原件，按[归档与异常处理](../../project/experiments/protocol.md#归档与异常)查清问题后再补测。核对目标是 Drive 上的完整 ZIP，仅有临时盘里的 `plan.json` 或 `.part` 文件无法证明回合完成。

## 核对 ACT 状态并续训 {#act}

假设[首段训练](./robot-training.md#act)已打印 `checkpoint 1000`。在已激活环境的项目根目录运行下面的命令，将 `ACT_RUN` 替换为对应的 `act_…` 编号。代码读取最新的索引和对应状态，按原始字节核对摘要，不加载模型。

```bash
python - ACT_RUN <<'PY'
import json
import sys
from hashlib import file_digest, sha256

from configs import paths, training_config
from scripts.colab import configure

assert paths.platform == "colab"
configure(paths)
run = sys.argv[1]
assert run.isidentifier() and run.startswith("act_")
folder = paths.archive_dir / "training" / run
raw = (folder / "plan.json").read_bytes()
plan = json.loads(raw)
signature = sha256(raw).hexdigest()
assert run == "act_" + signature[:16]
assert plan["training"] == dict(training_config)
records = sorted(folder.glob("step_*.json"))
assert records, "尚无完整的训练索引"
last = json.loads(records[-1].read_bytes())
assert last["signature"] == signature
assert records[-1].name == f"step_{last['step']:05d}.json"
assert last["file"] == f"state_{last['step']:05d}_{last['sha256'][:16]}.pt"
with (folder / last["file"]).open("rb") as stream:
    assert file_digest(stream, "sha256").hexdigest() == last["sha256"]
print(plan["commit"], plan["dataset"]["sha256"])
print(run, last["step"], last["sha256"])
PY
```

比较打印的提交号、`python main.py act data check` 的清单摘要和上次的 `checkpoint` 行。只有最后完整步号为 1,000 时，才按这个例子恢复至 2,000。这里的 `--until` 是目标总步数。

```bash
python main.py act resume --until 2000
```

终端应显示同一 `act_…` 编号和 `start 1000 stop 2000`。第 2,000 步产生第一个验证候选，保存新的状态和索引。继续到全部 8,000 步时用 `python main.py act resume`。完成后用 `python main.py act check ACT_RUN` 核验最终选模，替换为同一训练编号。

- `act resume` 从生效配置、提交和示范摘要推导训练编号，不接收运行编号。只有完整匹配的计划且没有任何索引时，会从第 1 步重新更新。
- [`save_state` 与 `restore`](https://github.com/NayukiChiba/VLA-Manipulation/blob/main/src/vla_manipulation/infrastructure/training/checkpoints.py) 先写状态、后写索引。中断在第 1,450 步且最近完整索引是 1,000 时，从 1,001 重新计算。最新索引配套的文件损坏会报错，先保留现场并找回同一批次的备份。
- 候选 `.safetensors` 只含权重。恢复还要用到 `.pt` 中的优化器、随机数状态和历史记录。在线模式的 `swanlab/online.id` 供续接同一条曲线，训练恢复仍取决于完整状态。

## 离开运行时前 {#finish}

1. 确认写进程已经结束，保存提交号、路径覆盖、设备核对信息、运行编号和最新的已验证步号或回合数。
2. 单回合查 14 文件同步结果。批量任务核对项目盘中的计划与 ZIP，ACT 核对索引、状态及所有验证候选。保留失败回合和异常记录。
3. 若要保留临时盘的核验结果、图表或离线 SDK 日志，逐项检查后另行备份。查看[迁移清单](../../project/usage/reproduction.md#move)及 [SwanLab 记录说明](../tracking.md)。不要复制全部环境或密钥。
4. 确认需要的资料可以在项目盘读回后，再按使用计划决定是否保留运行时。
