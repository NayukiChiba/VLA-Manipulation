# 实验与评价协议

改写指令后，组合策略比基座多成功 10 次。逐初态核对可见 16 次改善和 6 次退步。要判断收益来自哪里，还应分开检查只处理指令和只调整动作调度的策略。

完整基准按 [Issue #4](https://github.com/NayukiChiba/VLA-Manipulation/issues/4) 预登记。受控比较的改写文本、光照和执行规则见 [Issue #16](https://github.com/NayukiChiba/VLA-Manipulation/issues/16) 与 [改进实现](./improvement.md)。下表列出本项目实测，后文给出抽样方法、执行步骤和复算示例。

## 单卡实测与下载 {#measured}

同一张 RTX 4090 D 上，SmolVLA 在 40 个任务中成功 **993/1,200（82.75%）**。种子 42、43、44 各 400 回合，分别成功 323、338、332 次，种子成功率的样本方差为 0.00035625。

另取四套件各自的任务 0，在相同的 60 个初态上运行每种策略和条件。下表各格为成功数，分母均为 60。三列合计 900 个回合。ACT 不接收文本，因此标准和改写的动作输入相同。

| 策略 | 标准 | 指令改写 | 降光 |
| --- | ---: | ---: | ---: |
| ACT | 39 | 39 | 39 |
| SmolVLA | 49 | 26 | 50 |
| 仅指令处理 | 49 | 37 | 50 |
| 仅动作调度 | 47 | 25 | 47 |
| 组合 | 47 | 36 | 47 |

**收益集中在指令处理。** 改写条件下，组合相对基座的成功率从 43.33% 升至 60.00%，三个种子分别提高 15、20、15 个百分点，差值的样本方差为 0.000833。仅指令处理成功 37 次。叠加调度后少成功 1 次，三种子平均控制频率由 26.33 Hz 降到 21.84 Hz。标准与降光下组合比基座少成功 2 次和 3 次。结果限于这四个任务及固定改写模板，不能外推到其余任务或任意指令。

| 阶段 | 执行提交 | 运行编号与核对项 |
| --- | --- | --- |
| 四套件基准 | `db4129c` | `benchmark_b6ca1929ef97b1f5`，初态 1–30 |
| ACT 训练 | `600a844` | `act_0cd7513d71a8e9e0`，验证 L1 最小值 0.409508，选用第 8,000 步 |
| 五组受控评测 | `600a844` | `controlled_a60cf65e0bcb4f72`，初态 31–45，60 个配对块完整 |

从 [reproduction-v1](https://github.com/NayukiChiba/VLA-Manipulation/releases/tag/reproduction-v1) 下载 `vla-reproduction-v1.zip`，打开 `evaluation.md` 查看三种子原值，用 `evidence/episodes.csv` 按任务、种子和初态筛选。对应的策略触发记录、逐回合数据和视频索引分别在 `interventions.csv`、`paired.jsonl` 和 `media.json`。图与视频在 `figures/` 和 `videos/`。已有权重的试跑步骤见 `vla-act-v1.zip` 中的 `model/README.md`。上游模型和示范从原站获取，固定版本见 `downloads.csv`。

发布版本整理了目录与绘图代码。新检出将生成自己的运行编号。复算原始归档时按[跨版本复算说明](../usage/reproduction.md#paired-archive)选择已登记的两次提交。16 次候选回放、60 次联调及独立验证均排除在正式统计外。

## 两类评测

| 要回答的问题 | 取样方式 | 分母 |
| --- | --- | ---: |
| 公开 SmolVLA 权重在 LIBERO 四套件的表现如何 | 4 个套件 × 10 个任务 × 3 个种子 × 10 个初态 | 1,200 |
| 相同初态下换指令或改光照，各策略的差别有多大 | 4 个套件各取任务 0 × 3 个种子 × 5 个初态 × 3 个条件 × 5 个策略 | 900 |

**两个分母分别报告。** 基准每套件 300 回合，每任务 30 回合。受控实验每组每条件 60 回合，每种子 20 回合。两个实验中的 SmolVLA 使用不同的任务范围和初态，不能将其成功数直接相减。ACT 使用同一份训练结果做三种子评测，不能据此估计多次独立训练的波动。

### 初态怎样分配

`configs/study.yaml` 固定套件、种子和上限。`domain/evaluation/study.py` 中的 `benchmark` 检查配置。`domain/evaluation/controlled.py` 中的 `controlled` 使用独立的编号区间。下文源码路径均相对 `src/vla_manipulation/`。

| 每个任务内的初态编号 | 用途 | 种子 |
| --- | --- | --- |
| 0 | 环境自检、基线单回合 | 默认 42 |
| 1–10、11–20、21–30 | 完整基准 | 依次 42、43、44 |
| 31–35、36–40、41–45 | 五组配对，只用每套件任务 0 | 依次 42、43、44 |
| 46 | 默认开发回合、候选检查点回放和联调 | 42 |
| 47 | [导出包验证](../control/policy.md#推理包与最小验证) | 默认 42 |
| 48–49 | 预留，默认流程不使用 | — |

例如，`libero_goal` 的任务 0 在种子 43 下用 11–20 跑完整基准，用 36–40 跑对照。对照的第一个初态 36 先评测标准条件下的五组，再依次评测改写和降光下的五组。一个固定场景共 15 个回合，称为一个配对块。正式实验共有 60 个块。

每回合重新构建环境，按指定索引加载初态。LeRobot 重置后先执行 10 个空动作让物体稳定，再开始记录控制步。控制器使用 20 Hz 相对动作。Spatial、Object、Goal、Long（`libero_10`）的步数上限分别为 280、280、300、520。锁定资产中，Spatial 和 Long 每个任务有 100 个初态，Object 和 Goal 各有 50 个。适配器会在重置前检查索引范围，防止越界取模复用场景。

### 在 CPU 上核对预算和顺序

在仓库根目录激活[项目环境](../../deployment/index.md)。以下两条命令打印 JSON，不加载权重、不创建评测目录。

```bash
python main.py baseline plan
python main.py ablate plan
```

只想看总数和一个块，可以把下面的代码粘贴到同一环境的 Python 解释器中。`study` 是基准的 Python 函数，命令行入口为 `baseline`。

```python
from collections import Counter

from src.vla_manipulation.api import ablate, study

base = study(plan=True)["cases"]
cases = ablate(plan=True)["cases"]
assert len(base) == 1200
assert len(cases) == 900


def scene(case):
    return tuple(case[k] for k in ("suite", "task_id", "seed", "initial_state"))


blocks = Counter(map(scene, cases))
assert len(blocks) == 60 and set(blocks.values()) == {15}
assert set(map(scene, base)).isdisjoint(blocks)
cells = Counter((c["group"], c["condition"], c["seed"]) for c in cases)
assert len(cells) == 45 and set(cells.values()) == {20}
print(cases[0])
print([(c["condition"], c["group"]) for c in cases[:15]])
```

第一条受控记录应为 `libero_spatial`、任务 0、种子 42、初态 31、上限 280、`act`、`standard`。预览里的 `cases` 仅登记设计。实际运行时还要绑定代码提交、ACT 的权重引用与归一化统计，所以不要把预览 JSON 手动存成归档的 `plan.json`。

## 完整基准的复跑入口

准备好 [GPU 环境](../../deployment/local-gpu.md) 并跑通[基线](../control/baseline.md)后，在同一提交、同一设备和同一配置下执行。保持 Git 工作区干净，允许 `configs/platform.yaml`、`configs/parallel.yaml` 和 `configs/act_loader.yaml` 有未暂存的修改。这组命令面向新实验。接续已有 `db4129c` 实验用 [AutoDL 冻结版本说明](../../deployment/local-gpu.md#reproduce)。Colab `0f304fc` 只保留为预实验。

```bash
python main.py baseline dev
python main.py baseline dev
python main.py baseline run --limit 10
python main.py baseline run
```

1. 第一次 `dev` 在四个套件各跑一个开发回合，得到 `dev_…`。第二次重新检查同一批包，四个均完整时应看到 `completed=0`、`resumed=4`、`total=4`。
2. `--limit 10` 最多新增十个回合。若从空目录启动，只会跑 Spatial 任务 0 的十个初态，不能把这个结果当作四套件成绩。
3. 去掉 `--limit` 接续同一份 `benchmark_…` 计划。每个批次只启动一条命令。[并行评测](../control/configuration.md#parallel)时固定工作进程数，单独比较同一并发设置下的时延。
4. `completed` 是本进程新增数，`resumed` 是本次扫描时经过核对并跳过的包数，`total` 是计划总数。达到限额可以提前停止扫描，查全局进度用[独立复算](#独立复算)。

### 归档与异常

`application/use_cases/evaluation/study.py` 的 `assess` 要求 CUDA 和 20 Hz。`infrastructure/storage/eval.py` 的 `StudyArchive.open` 对规范序列化的完整计划求 SHA-256，目录名由阶段和摘要前 16 位组成。终端的 `study=… commit=…` 是找回这批实验的依据。

| 查什么 | 位置 | 读哪个字段 |
| --- | --- | --- |
| 实际批次 | `paths.archive_dir/eval/<批次>/plan.json` | `commit`、`cases`、`model`、`evaluation`，受控实验另有 `act`、`stats` 等 |
| 完整回合 | 同目录的 `<策略>_<条件>_<套件>_t<任务>_s<种子>_i<初态>.zip` | `config.json` 的 `case` 和 `evaluation`，`result.json` 的 `key`、`signature`、`reason` |
| 逐步输入与结果 | 包内 `steps.jsonl`、`initial.png`、`terminal.png`、`episode.mp4` | 每行的 `chunk`、`raw`、`action`、`state` 与结束标志 |
| 单次执行异常 | 同目录的 `errors/<回合键>_<会话>.json` | `session`、`case`、异常类型 `error` 和批次 `signature` |

`paths.runs_dir/eval/<批次>/runs/<会话>/<回合键>/` 保存本次执行的散文件。外置归档时，查看持久化 ZIP 要用 `paths.archive_dir`。前者的同名计划文件不能证明 ZIP 已写入。详见[迁移与恢复](../usage/reproduction.md)。

新回合在编码后先解码检查，再打包六个文件和 `manifest.json`。`study_store.unpack` 核对文件列表、摘要、步号和结束标志。`publish` 写入临时文件、回读后改名。进程中断后，未发布的 `.part` 不计入进度。已有 ZIP 损坏会停止续跑。先保留故障副本，确认损坏后将该包移出批次目录，再按原条件补测。禁止编辑结果或换初态。

## 五组对照

| `group` | 策略实际读取的文本 | 每次执行的动作 | 比较目的 |
| --- | --- | --- | --- |
| `act` | 不接收文本 | ACT 固定前 10 步 | 无语言、共享策略对照 |
| `smolvla` | 当前条件下的输入 | 固定前 10 步 | 原始基座 |
| `language` | 检索并校验，拒绝时保留输入 | 固定前 10 步 | 只改变语言处理 |
| `adaptive` | 当前条件下的输入 | 最早触发时缩短到 3–10 步 | 只改变执行长度 |
| `combined` | 检索并校验，拒绝时保留输入 | 同 `adaptive` | 同时使用两个组件 |

四组 VLA 共享同一套冻结模型与处理器。ACT 在四任务示范上训练一个共享策略，按整条轨迹留出验证集。模型结构、训练量和预训练经历都不同，不能把 SmolVLA 与 ACT 的差异全部归因于语言输入。每个动作块都可能因任务终止提前结束。

## 三类条件

- **标准 `standard`**。使用原指令和原始场景，作为换词和降光的参照。
- **改写 `paraphrase`**。只改输入文本。`configs/controlled.yaml` 每套件登记五个改写，按 `(initial_state - 31) % 5` 选取。初态 31、36、41 都用该套件第一条改写。联调状态 46 用 `configs/language_dev.yaml` 的第一条正例。ACT 看不到文本，这一列可检查重复执行的一致性。
- **光照 `lighting`**。保留原句。`infrastructure/simulation/libero.py` 的 `_light` 将场景光源和头灯的环境光、漫反射、镜面反射乘 0.55，再读取两路相机。比例作用于光源，最终像素还受材质、阴影影响。这是项目自定义扰动。

程序会比较降光前后的 `qpos`、`qvel` 摘要和八维本体状态，并要求两路相机画面都改变。回读时 `domain/evaluation/pairs.py` 的 `pair_rows` 按套件、任务、种子和初态分组。块内必须有相同的环境任务、物理摘要、本体状态和原始两路图像摘要。相同照明下，拼接首帧与两路实际输入摘要也必须相同。相同工况的五组共享输入文本。此处比较的是检索**之前**的 `language.input`。

## 受控实验的复跑入口

先按[训练说明](../control/act.md)完成 ACT 训练。将下面的 `ACT_RUN` 替换为训练返回的完整 `act_…` 目录名。需要同一份示范清单、四个候选权重、公开 VLA 与 MiniLM 文件。

```bash
python main.py act check ACT_RUN
python main.py act curve ACT_RUN
python main.py ablate pilot ACT_RUN --limit 15
python main.py ablate pilot ACT_RUN
python main.py ablate run ACT_RUN
```

| 顺序 | 产生的目录或输出 | 继续前核对 |
| --- | --- | --- |
| 1. 查权重 | 返回所选步号、文件和 SHA-256 | 选择依据为验证集动作 L1，权重摘要一致 |
| 2. 回放候选 | `curve_2000_…` 到 `curve_8000_…`，四份计划各 4 回合 | 每个候选只跑 ACT、标准条件、四套件开发初态。不能用曲线重选权重 |
| 3. 小范围联调 | `pilot_…` | 从空目录开始，前 15 条正好是 Spatial 一个完整块。接续时 `--limit` 只限制新增条数，不保证块完整 |
| 4. 完成联调 | 同一个 `pilot_…` | 共 60 个包、4 个完整块。检查检索、调度、光照和配对。开发成绩独立保存 |
| 5. 正式对照 | `controlled_…` | 每套件 15 个块 × 15 个包，合计 900 个包、60 个完整块 |

`ablate run ACT_RUN --limit 1` 可限制为只新增一个**正式**回合。联调请用 `pilot`。单步命令相互独立，`reproduce` 才会按顺序核验前一阶段并继续下一阶段。[完整流程](../usage/reproduction.md)与分步执行选一种即可。

## 统计口径

`domain/evaluation/metrics.py` 的 `seed_metrics` 先在一个种子内汇总。`summarize` 按总体、套件、任务分别检查三个种子的分母，再对各个种子的指标等权求均值和样本方差，方差分母为 2。

| 指标字段 | 算法与单位 |
| --- | --- |
| `episodes`、`successes`、`success_rate` | 有效回合数、成功数、成功数除以有效回合数。`timeout` 和未成功的 `terminated` 都计失败。异常尝试另计，清单缺项时不算总体成绩 |
| `successful_steps` | 只取成功回合的控制步数均值。某种子无成功时，其步数及三种子步数聚合为 `null` |
| `inference_median_ms`、`inference_p95_ms` | 合并该种子的所有动作块调用耗时，单位 ms。P95 取升序第 ⌈0.95n⌉ 项。包含输入处理、模型、后处理、设备同步和启用的调度。检索另记 |
| `effective_hz` | 总控制步数除以总控制循环墙钟秒数。批量流程将每回合一次的 `language.retrieval_ms` 换成秒后并入 `loop_seconds`，包括逐步记录，不含视频编码 |

仿真 20 Hz 表示每步推进 0.05 秒仿真时间。测得的墙钟吞吐量可以高于或低于 20 Hz。终端每行最后的秒数为 `elapsed_seconds`，包含环境创建和编码，不能代替 `loop_seconds`。批量计时见 `infrastructure/simulation/rollout.py`。

### 如何读配对差值

`pairs.compare` 在每种条件内单独计算。`groups` 给出五组各自指标，`contrasts` 把同一块中两组的成功标志相减。`combined_minus_smolvla` 的 `gained` 为仅联合策略成功次数，`lost` 为仅原始策略成功次数。同成同败都贡献 0，仍计入分母。

以假设数据为例，某种子的 20 个场景中仅联合成功 5 次、仅基座成功 2 次，则 `delta = (5 - 2) / 20 = 0.15`，即提升 15 个百分点。三个种子都算完才对差值求均值、方差。比较还包括仅语言和仅调度各自相对基座、组合分别相对两个单项、基座相对 ACT。`interaction` 对每个场景计算组合 − 仅语言 − 仅调度 + 基座，再按种子汇总。它衡量两组件同时启用的变化能否用两项独立增益相加解释。

## 独立复算

### 用仓库内的一条真实回合核对读法

以下代码可在 CPU 上执行。测试样本对应执行提交 `db4129c0707a7384407049fe6640235c7a4dad71`，清单签名 `b6ca1929ef97b1f5ef9ace9bbdb838061c1ba6ba72ed969e68c6126004e4d992`。随仓库附带的一个 ZIP 只验证读取方法。

```python
import json
from math import ceil
from statistics import median
from zipfile import ZipFile

from configs import paths
from src.vla_manipulation.api import audit

sample = paths.root / "tests/fixtures/reference/benchmark_b6ca1929ef97b1f5"
progress = audit(sample, progress=True)
print(progress["verified"], progress["total"], progress["errors"], progress["next"])
with ZipFile(sample / "smolvla_standard_libero_spatial_t0_s42_i1.zip") as packet:
    row = json.loads(packet.read("result.json"))
times = sorted(row["inference_ms"])
print(row["steps"], row["chunks"], row["frames"], row["reason"])
print(round(median(times), 2), round(times[ceil(0.95 * len(times)) - 1], 2))
print(round(row["steps"] / row["loop_seconds"], 2))
```

预期打印如下。首行表示核对了 1 个包、计划 1,200 个、异常记录 0 个，下一条为初态 2。余下三行仅对应 Spatial 任务 0、种子 42、初态 1 的一个回合，依次为步数与终止情况、延迟（ms）、实际控制吞吐量（Hz）。

```text
1 1200 0 smolvla_standard_libero_spatial_t0_s42_i2
83 9 84 success
157.9 167.47
25.21
```

### 读取自己的归档

下例遍历当前平台的已识别批次。`progress=True` 检查每个已有包，完整时才再次调用 `audit` 复算统计。大型归档会逐包读取视频字节、检查摘要，不重复解码视频。`dev_` 的四个基线开发回合由 [check_schedule](./improvement.md#开发回放与冻结判据) 读取，不能直接交给 `audit`。

```python
from configs import paths
from src.vla_manipulation.api import audit

for folder in sorted((paths.archive_dir / "eval").glob("*_*")):
    if not folder.name.startswith(("benchmark_", "curve_", "pilot_", "controlled_")):
        continue
    status = audit(folder, progress=True)
    print(folder.name, status)
    if status["verified"] != status["total"]:
        continue
    result = audit(folder)
    if folder.name.startswith("benchmark_"):
        print(result["metrics"]["all"]["per_seed"])
    elif folder.name.startswith("controlled_"):
        table = result["metrics"]["paraphrase"]
        print(table["groups"]["combined"]["all"]["aggregate"])
        print(table["contrasts"]["combined_minus_smolvla"])
    else:
        print(result["development"])
```

`application/use_cases/evaluation/audit.py` 的 `inspect_study` 会重建预期清单并逐包核对。若出现以下情况，保留原始文件，再追查相应阶段。

| 现象 | 核对方法 |
| --- | --- |
| `目录、清单或模型与已登记配置不一致` | 核对目录名、原始 `plan.json` 字节、当前 YAML 和生效的环境覆盖。不要重新缩进计划或改名 |
| `清单外归档` 或 `SHA-256 不一致` | 检查是否混入其他批次的 ZIP，重新校验传输前后的文件哈希 |
| `配对初态不同`、`配对首帧不同` | 比较物理状态、原始两路 RGB 摘要、驱动与渲染器，排查是否拼接了不同设备的结果 |
| `仅验证 … 条，不能导出总体统计` | 使用进度模式查看 `next`，按原命令补齐缺项，保留 `errors/` 中已有尝试 |

`reproduce` 在成功核验后还会将统计写入 `paths.audits_dir/<批次>.json`。单独调用 `audit` 只返回字典。Python 中 `per_seed` 使用整数键，例如 `[42]`，保存成 JSON 再读取时使用字符串键 `["42"]`。
