# 运行与复现

要接着跑，先确认**上一次的执行版本、归档目录、运行编号和设备**。从新检出开始，请用[一键复现](./quickstart.md#gpu)自动准备环境和训练资源。只在另一台电脑读数据时，可以直接从[迁移清单](#move)开始。

## 从头执行 {#start}

以下是手动分段操作。若已使用一键复现，无需重复执行。先激活 `download` 打印的解释器，确认 Git 工作区干净。`configs/platform.yaml`、`configs/parallel.yaml` 和 `configs/act_loader.yaml` 可单独或同时保留未暂存的修改。把当次实际配置、命令、终端日志与版本号一起保留。要分步执行，请按[批量实验命令](./batch-commands.md#manual)操作。本页重点说明同一批次如何保存、恢复和迁移。

```bash
git rev-parse HEAD
git status --short
python main.py reproduce --plan
```

查看 `versions.benchmark`、`versions.training`、`versions.controlled`。正常运行三个字段都是当前提交。`versions.benchmark_signature` 是含提交号的完整基准方案摘要。保留它，再根据这次能跑的预算选择**一条**命令。

| 目的 | 命令 | 结束前需要核验的结果 |
| --- | --- | --- |
| 先单独确认一个正式回合能写入 | `python main.py baseline run --limit 1` | 找到 `study=` 行和新包，按下节读取进度 |
| 完成四套件 | `python main.py reproduce --through benchmark` | 1,200 条 ZIP、清单签名、每个种子的统计 |
| 继续训练 | `python main.py reproduce --through training` | 基准已验收、训练完成、入选权重摘要和示范统计相符 |
| 检查候选随训练变化 | `python main.py reproduce --through curve` | 默认四份独立的开发回放清单，每份 4 条 |
| 联调全部组合 | `python main.py reproduce --through pilot` | 开发初态 46，60 条记录 |
| 完整执行或接续 | `python main.py reproduce` | 正式 900 条、60 个配对块，以及前面全部阶段 |

[sequence](https://github.com/NayukiChiba/VLA-Manipulation/blob/main/src/vla_manipulation/application/use_cases/execution/reproduction.py) 从基准开始按顺序执行至指定终点。一个阶段失败，后面的阶段不会先跑。若只做 ACT，不依赖四套件成绩，可直接按[分段训练](../control/act.md#train)执行。

### 终端输出怎么读

- `>>>` 后是即将启动的子进程所在目录名和参数。父进程使用自己的 Python 解释器，等待子进程退出后才进入下一项。
- `study=<批次> commit=<提交>` 是批次标识。批量命令每发布一个回合，打印回合键、终止原因、控制步数和本回合耗时秒数。它包含场景准备和视频编码，不能当成推理延迟。
- `batch_seconds` 是本次评测的实际耗时，`episodes_per_min` 是每分钟新增回合数。并行时多个回合的耗时会重叠，比较[并行效果](../control/configuration.md#parallel)时直接看这两个值。`act curve` 合计所有候选的新增量，完全复用归档时不输出吞吐量。
- 训练看到 `checkpoint 1000 …` 后，第一段已保存。默认完整流程会新开进程恢复到 8,000 步，便于验证真实断点链路。训练日志中 `start` 是已经完成的更新数。
- 阶段核验会写 `paths.audits_dir/<批次>.json`。最终控制台汇总按阶段分组。直接执行 `baseline run` 仅报告本次处理情况，全量核验需单独执行或交给 `reproduce`。

## 目录如何生效 {#storage}

先打印真实位置。`runs_dir` 是当前检出的工作目录，`archive_dir` 是批量实验证据的读取与写入位置。默认 local 下两者相同。AutoDL 和 Colab 通常不同，具体路径见[配置参考](../control/configuration.md#paths)。

```bash
python -c "from configs import paths; print(paths.runs_dir, paths.archive_dir, paths.audits_dir, sep='\n')"
```

以 AutoDL 数据盘的默认布局为例，若检出放在 `/root/autodl-tmp/VLA-Manipulation`，单回合视频和批量评测的散文件写在检出内的 `outputs/runs/`，可续跑的批量 ZIP 和 ACT 状态则在同级项目归档 `/root/autodl-tmp/VLA-Manipulation-archive/outputs/`。更换检出后应检查上面的实际输出。另存到本机的副本由备份流程产生，AutoDL 训练命令不会自动把文件同步到另一台电脑。

```text
runs_dir/
├── smolvla_…/                        单回合结果和回放
├── eval/<批次>/
│   ├── plan.json                     本机的计划副本
│   └── runs/<会话>/<回合键>/           执行期间写入的散文件
├── audits/                           全流程核验结果
├── diagnostics/                      指令和调度开发记录
└── swanlab/                          指标复算和部分外置归档的 SDK 日志

archive_dir/
├── benchmarks/act_<编号>/            ACT 数据加载测速和各组 GPU 采样
├── eval/<批次>/
│   ├── plan.json                     归档计划原始字节
│   ├── <回合键>.zip                  一个完整回合
│   └── errors/<回合键>_<会话>.json    发生异常时才有
└── training/act_<摘要>/
    ├── plan.json                     提交、训练参数和数据清单信息
    ├── loader.json                   ACT 数据加载进程数
    ├── step_01000.json               第一个已发布的状态索引
    ├── state_01000_<摘要>.pt          模型、优化器和随机数等训练状态
    ├── act_02000_<摘要>.safetensors   第一个验证候选
    ├── swanlab/online.id             当前版本在线训练的云端编号
    └── result.json                   全预算完成时的选模结果
```

上图省略后续检查点。单回合的 `config.json` 在 `snapshots_dir/<run_id>/`，示范在 `dataset_dir`，分析图在 `figures_dir`。在本机只看到 `plan.json` 时，先查 `archive_dir` 下的同名目录。只拿到平台上的训练曲线无法还原检查点。

### 迁移旧版评测目录

当前版本在工作区和归档根下都使用 `eval/<批次>/`。迁移旧归档前先结束写入，按批次复制到目标根的 `eval/`，保持批次名、清单字节、回合键和签名不变。已有同名文件时先比对摘要，禁止直接覆盖。训练目录仍为 `training/`。目录迁移不会改变执行版本或生成新成绩。

通过 `VLA_STORAGE_BACKEND` 调用历史检出时，旧进程仍在原位置读写。原设备接续时保持原有布局，结束后再迁移副本供当前版本分析。换提交重新启动会得到新签名，迁移目录本身不能让不同签名共用回合。

### 哪些目录会继续产生 {#generated}

下表以默认的 `outputs/runs/` 为起点。大多数运行文件由 Git 忽略。区分它们时先看生成方式和用途，不能只看名字或时间。

| 目录 | 来源和用途 | 后续行为 |
| --- | --- | --- |
| `smolvla_libero_spatial_s42_…Z/` | `baseline setup` 或 `baseline eval` 的一次独立运行。`s42` 为种子，末尾是 UTC 时间戳。看 `result.json` 的 `command` 区分首帧检查和完整回放，失败时查 `error.json` | 每次执行新建目录。`download` 在 GPU 上完成完整资源自检时也会运行一次 `eval`，所以 `reproduce --setup` 也可能新增。批量评测的每个回合写入 `eval/` |
| `…T153544449552Z/` 和 `…T153657015265Z/` 这两份单回合 | Git 保留两次 T4 的 `result.json`、`steps.jsonl` 和 `episode.mp4`，供[轨迹对比](../control/baseline.md#verify)与离线测试使用 | 克隆即有。`baseline verify` 只读，不会再生成同名目录 |
| `reference/` | Git 保留模型、示范、语言和调度样本，以及一份基准清单和一个完整回合包 | 手工筛选的[复核样本](#inspect)。正常运行不向这里追加数据 |
| `eval/`、`audits/` | 单批回合工作区、完整流程的核验结果 | 执行相应评测或核验时生成。续跑优先核对 `archive_dir/eval/` 中的清单与 ZIP |
| `diagnostics/`、`swanlab/` | 开发诊断、复算记录、部分外置归档的 SwanLab SDK 日志 | 按需生成。环境自检副本保存在 `diagnostics/preflight-…/` |
| `diagnostics/setup/`、`diagnostics/baseline/` | 早期环境检查日志和单回合证据副本 | 当前主程序不会按这两个固定名称创建目录 |
| `logs/`、`swanlab/sync/` | 手动同步的终端记录和上传进度 | 仅备份流程按需保留。批量归档按 [outputs 说明](https://github.com/NayukiChiba/VLA-Manipulation/blob/main/outputs/README.md) 直接放到目标归档根的同名目录，保留批次与运行编号 |

查看随仓库保留的文件，可在根目录运行 `git ls-files outputs/runs`。新开发机只需 Git 中的样本便可运行[离线测试](./quickstart.md#offline)。要接续正式任务，按[迁移清单](#move)核对原始归档，保留尚未备份的唯一记录。

## 只读核对一份归档 {#inspect}

先用随仓库的样本熟悉方法。脚本只读取本地文件，核对目录名、清单、回合内容和下一项。不要重新格式化 `plan.json`，即使 JSON 对象含义相同，空格变化也会改变摘要。

```python
import json
from hashlib import sha256

from configs import paths
from src.vla_manipulation.api import audit

batch = paths.root / "outputs/runs/reference/benchmark_b6ca1929ef97b1f5"
raw = (batch / "plan.json").read_bytes()
signature = sha256(raw).hexdigest()
assert batch.name == "benchmark_" + signature[:16]
plan = json.loads(raw)
status = audit(batch, progress=True)
assert status["commit"] == plan["commit"] and status["signature"] == signature
print(plan["commit"][:7], signature[:16])
print(status["verified"], status["total"], status["errors"], status["next"])
```

```text
db4129c b6ca1929ef97b1f5
1 1200 0 smolvla_standard_libero_spatial_t0_s42_i2
```

这里的 `1` 是 Git 样本中的完整回合数，与训练机进度无关。读取自己的基准时，将 `batch` 改为 `paths.archive_dir / "eval" / "实际的 benchmark_… 编号"`。受控、候选和联调批次用[逐批核验代码](../experiments/protocol.md#读取自己的归档)。完整归档上运行 `audit(batch)` 才能得到总体统计。

### 离线复算同卡的两次检出 {#paired-archive}

`benchmark_b6ca1929ef97b1f5` 由 `db4129c` 完成。随后切换到 `600a844`，训练 `act_0cd7513d71a8e9e0`，执行四个候选回放、开发联调及 `controlled_a60cf65e0bcb4f72`。两个版本都使用串行评测。训练的 14 个数据加载进程不改变评测并发度。

在完整归档所在的机器上，让 `paths.archive_dir` 指向包含 `training/` 和 `eval/` 的目录。在新 Python 进程中先选取归档登记，再导入配置。核对这批数据时保留原有目录及签名。

```python
import os

os.environ["VLA_EXPERIMENT"] = "paired_archive"

from configs import paths, reproduction_config
from src.vla_manipulation.api import audit, figures

name = "controlled_a60cf65e0bcb4f72"
print(dict(reproduction_config))
print(audit(paths.archive_dir / "eval" / name)["verified"])
print(figures(paths.archive_dir, name)["act"])
```

这份配置只给历史数据分析选择对应的基准和训练版本。普通 `reproduce` 在当前提交生成新清单。不要将这里的配置与旧版存储兼容选项混用，也不要重命名已有归档来绕过校验。

### 为什么换了提交就多出一个目录

预览清单时不需要生成结果目录。运行时 [StudyArchive.open](https://github.com/NayukiChiba/VLA-Manipulation/blob/main/src/vla_manipulation/infrastructure/storage/eval.py) 对包含执行提交的协议计算摘要，用前 16 个十六进制字符构成目录名。以下代码用当前检出复算，核对命令行预览里的签名。

```python
import json
from hashlib import sha256

from src.vla_manipulation.api import reproduce, study

versions = reproduce(plan=True)["versions"]
plan = {**study(plan=True), "commit": versions["benchmark"]}
raw = json.dumps(plan, sort_keys=True, ensure_ascii=False, allow_nan=False).encode()
digest = sha256(raw).hexdigest()
assert digest == versions["benchmark_signature"]
print("benchmark_" + digest[:16])
```

- 修改提交，即使只改了文档，也会改变新运行的基准编号。接续旧版时不要在运行目录直接拉取新代码。
- [并行评测](../control/configuration.md#parallel)的开关和启用中的工作进程数影响评测签名。接续时保持原设置，ACT 训练编号不受影响。
- [ACT 数据预取](../control/act.md#benchmark)使用独立的 `act_loader.yaml`。进程数在训练目录的 `loader.json` 中记录，恢复时保持一致。`act benchmark` 只产生测速记录，不能把它当作训练断点。
- `--limit` 控制扫描中允许新增的回合数，`--until` 控制本段训练停止的步号，均不进入计划签名。
- 训练另用 `commit`、`training` 和 `dataset` 组成计划。五组受控清单还要绑定已选 ACT、统计量、实际指令和调度设置。不能只凭任务、种子相同就合并实验。

## 恢复已有进度 {#resume}

先停止旧的写入进程，保留当前文件不动，查看最后一个明确完成的回合或训练索引。若最初执行的是 `reproduce`，优先用原命令及相同的覆盖参数恢复。若最初逐条执行，按下表操作。

| 中断处 | 看什么 | 在同一设备和配置下怎样继续 |
| --- | --- | --- |
| 单次 `baseline eval` | `result.json` 或 `error.json` 的阶段 | 原命令重跑，创建新编号。没有从中间一帧续跑的入口 |
| `baseline run` 或 `ablate run` | `audit(..., progress=True)` 的 `next`、`verified` 和异常数 | 原命令接续。已通过摘要与结构校验的 ZIP 跳过，缺包的回合从原初态跑 |
| ACT 只有计划、还未写出首个索引 | 确认 `plan.json` 完整且逐字节相符 | `python main.py act resume` 从第 1 步重新更新 |
| ACT 在第 3,450 步中断 | 最新索引 `step_03000.json` 指向的 `.pt` 存在且摘要正确 | `act resume` 首次更新是第 3,001 步。云端多出的曲线点不能代替本地状态 |
| ACT 已写 `result.json` | 核对 `selected`、验证记录和候选文件 | 先运行 `python main.py act check ACT_RUN`，然后继续 `curve` 或 `ablate` |
| 散文件存在，没有 ZIP | 先看对应错误记录和最后完成的动作 | 保留散文件供排错，修复后让同一批次重新执行缺失项 |

**损坏不能当作缺失跳过。** 已有 ZIP 校验失败，先对照原始备份查传输问题。最新训练索引存在但对应状态损坏时，读取器不会自动回退。先保留损坏副本，在独立目录用已验证的同批备份修复，再核对计划和摘要。不要自行编辑 `step_*.json`、伪造结果或从另一张卡拼接有效样本。

`exclusive` 在 `run_lock` 上用非阻塞文件锁保护当前 `reproduce`。进程退出后系统释放锁，锁文件仍可存在。该锁不能阻止单独执行的 `baseline run`、`act train`、`ablate run` 或另一台主机写入同一归档。出现“已有复跑进程占用该设备”时先核对进程，不要删除锁文件。

## 哪些文件需要带走 {#move}

1. **换电脑开发**。只需克隆代码和锁文件，按[离线示例](./quickstart.md#offline)重建环境。Git 中有两次回放、示范清单、模型与指令诊断和一份单包样本。无需复制旧的虚拟环境。
2. **只读复算**。从原始持久目录复制 `eval/<批次>/`，包含计划、全部 ZIP 和 `errors/`。要画训练曲线还需对应的 `training/<编号>/` 记录与四个 `curve_…` 批次。保留源文件，等待传输完成后再跑[核验](#inspect)。
3. **继续训练或评测**。保留整套 `training/`，包括恢复索引、状态、全部候选、统计和在线记录编号，备好对应的源码提交、锁文件与原始非敏感覆盖参数。解码示范可以从锁定版本重建，用 `act data check` 核对摘要。恢复前核对设备、驱动、渲染器和初态。
4. **还原单回合与素材**。另存 `runs_dir/<run_id>/` 和对应的配置快照、诊断文件、原始终端日志、SDK 日志和已生成图表视频。只同步批量 ZIP 不会带走这些文件。凭据通过目标环境单独配置。

[AutoDL](../../deployment/local-gpu.md#troubleshooting) 保留原始隐藏设备标记，只在原卡恢复。[Colab](../../deployment/colab.md#mirror) 需要在运行时结束前核对 Drive 中的文件。异机只读复核可以在 `local` 下向 `audit` 传副本的路径。换卡做新实验，使用独立目录和新的结果记录。

### 在另一块磁盘上读取

提前打印[生效路径](../control/configuration.md#inspect)。例如普通 Linux 有一份挂载在仓库同级目录的完整归档，`configs/paths.local.yaml` 可写为下例。

```yaml
archive_dir: "../shared experiments/runs"
dataset_dir: "../shared experiments/dataset"
```

`archive_dir` 指向含 `eval` 和 `training` 的上一级，`dataset_dir` 下直接放数据配置摘要目录。多套检出读取同一份数据时只允许一条命令写入。除核对上文的批次摘要外，按[示范步骤](../control/dataset.md#check)核对数组和清单，按[训练步骤](../control/act.md#run-id)核对实际状态。

## 旧入口迁移 {#legacy}

当前代码直接使用 `main.py`。新实验默认取当前 Git 提交。只有原始计划确实对应冻结版本时，才使用 [AutoDL 原批次](../../deployment/local-gpu.md#frozen)或 [Colab T4 预实验](../../deployment/colab.md#reproduce)的特殊参数。前者基准摘要前缀为 `b6ca1929`，后者为 `df9d2500`。两份记录分开保留。

| 目标 | 当前入口 |
| --- | --- |
| 安装及资源自检 | [download](./commands.md#download) |
| 准备和检查 ACT 示范 | 将旧脚本中的顶层 `data` 改为 `act data`，使用 [`act data prepare`](../control/dataset.md#prepare) 或 [`act data check`](../control/dataset.md#check)。已有示范可直接核验 |
| 训练现场记录、归档指标补传 | [SwanLab 与 track](../../deployment/tracking.md#从归档复算) |
| 指令与调度诊断 | [check_language、check_schedule](../experiments/improvement.md) |
| 推理包复测与标准流服务 | [smoke、serve](../control/policy.md#推理包与最小验证) |
| 从已归档的回合重建统计、图表和回放 | [Python 接口](../control/architecture.md) |
