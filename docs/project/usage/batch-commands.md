# 批量实验命令

单回合的 `baseline eval` 用来观察一次动作。批量命令会预先列出要做的每一项，写出一个带版本号的计划，再把每一回合分别存成 ZIP。要从一半继续，先找原计划和归档，再决定运行哪一条命令。

## 先选要完成的工作 {#choose}

| 起点 | 运行入口 | 默认新增工作量上限 | 确认位置 |
| --- | --- | ---: | --- |
| 新机器直接运行到基准完成 | `uv run --no-project main.py reproduce --setup --through benchmark` | 自检与 1,200 个正式回合 | 自动准备环境和资源，结束时核验四套件 |
| 只想核对实验设计 | `python main.py reproduce --plan` | 0 | 终端打印各阶段预算和执行版本 |
| 只想验证四个场景 | `python main.py baseline dev` | 4 | `dev_…`，任务 0、初态 46 |
| 要测完整 SmolVLA 基座 | `python main.py baseline run` | 1,200 | `benchmark_…`，每套件 300 个包 |
| 已有训练结果，想看各候选实际控制效果 | `python main.py act curve ACT_RUN` | 16 | `curve_步号_…`，4 份计划各 4 个包 |
| 先检查策略、文本和光照能否组成完整对照 | `python main.py ablate pilot ACT_RUN` | 60 | `pilot_…`，4 个配对块 |
| 已确认联调正常，开始正式对照 | `python main.py ablate run ACT_RUN` | 900 | `controlled_…`，60 个配对块 |
| 希望按顺序自动执行以上正式流程 | `python main.py reproduce` | 2,100 个正式回合、76 个开发回合、8,000 次更新 | 依次核验基准、训练、候选、联调、正式对照，单独的 `baseline dev` 不在自动流程里 |

`ACT_RUN` 代表训练输出的完整 `act_…` 目录名，不含路径。`benchmark_…` 等是评测编号，不能当成训练编号。查找方法见[编号对照](./commands.md#ids)。

## 1　不占用显卡，先看清将执行哪些回合 {#plan}

在仓库根目录激活[项目环境](./quickstart.md#offline)。下列命令只预览，第一条输出最短。后两条包含完整的 `cases` 数组，输出较长，可以只运行下面的 Python 示例。

```bash
python main.py reproduce --plan --through pilot
python main.py baseline plan
python main.py ablate plan
```

`through` 指定执行终点，预览仍会展示完整预算。`ablate plan` 在训练前就能检查条件排列。此时还没有把入选的 ACT 权重和归一化统计写进计划。以下代码定位**从一个初态跨到下一个初态**时哪些字段会改变。

```python
from src.vla_manipulation.api import ablate, study

baseline = study(plan=True)["cases"]
controlled = ablate(plan=True)["cases"]
for cases, positions in (
    (baseline, [0, 9, 10, 30]),
    (controlled, [0, 4, 5, 10, 14, 15]),
):
    print(len(cases))
    for i in positions:
        case = cases[i]
        print(
            i,
            case["task_id"],
            case["seed"],
            case["initial_state"],
            case["condition"],
            case["group"],
        )
```

```text
1200
0 0 42 1 standard smolvla
9 0 42 10 standard smolvla
10 0 43 11 standard smolvla
30 1 42 1 standard smolvla
900
0 0 42 31 standard act
4 0 42 31 standard combined
5 0 42 31 paraphrase act
10 0 42 31 lighting act
14 0 42 31 lighting combined
15 0 42 32 standard act
```

第一列是从零开始的数组下标。基准的前 30 项属于同一任务。受控实验的前 15 项属于同一初态，依次遍历标准、改写和降光三种条件，每种包含五个策略。由此可知，想验证一组完整对照时，需要的是连续的同一块，而非随意抽出 15 个 ZIP。

## 2　按阶段运行或一次运行 {#automatic}

下面开始需要[验收过的 GPU 环境](../../deployment/index.md#resources)。先记录 `git rev-parse HEAD`、`git status --short` 和归档位置。仅 `configs/platform.yaml`、`configs/parallel.yaml` 和 `configs/act_loader.yaml` 可保留未暂存的修改。同一批次只启动一条命令。要同时评测多个回合，按[单卡并行评测](../control/configuration.md#parallel)设置，默认串行。

**自动执行**时按本次预算选择一行。想先完成基准、训练和小规模联调就选第四行。下次直接运行最后一行，程序会复核前序工作再补齐正式评测。

```bash
python main.py reproduce --through benchmark
python main.py reproduce --through training
python main.py reproduce --through curve
python main.py reproduce --through pilot
python main.py reproduce
```

| 进入阶段 | 有什么前置工作 | 结束时核验什么 |
| --- | --- | --- |
| `benchmark` | 检查代码与清单。包数不足时启动基准执行器 | 所有包与 `plan.json` 的 SHA-256 和提交号一致 |
| `training` | 检查示范。缺失时执行 `act data prepare` 再核验。新训练先跑到 1,000 步，再恢复 | 读取入选权重，对照字节摘要和示范统计 |
| `curve` | 从已完成的训练记录按验证周期取 4 份候选 | 四个不同的批次，逐批核验对应训练编号与 4 个开发回合 |
| `pilot` | 绑定验证误差最低的 ACT，使用开发表达与初态 | 60 项完整，回合符合清单和配对条件 |
| `controlled` | 保持先前入选权重及相同统计，改用正式表达和正式初态 | 900 项完整、60 个块，再复算各条件和组间差值 |

自动流程在 `paths.audits_dir` 下写入核验 JSON。父进程的输出中，`>>>` 后面是新启动的子进程。任何一阶段抛错，后续阶段停止。源码从 [sequence](https://github.com/NayukiChiba/VLA-Manipulation/blob/main/src/vla_manipulation/application/use_cases/execution/reproduction.py) 进入 [run_pipeline](https://github.com/NayukiChiba/VLA-Manipulation/blob/main/src/vla_manipulation/infrastructure/runtime/pipeline.py)。既有历史批次沿用[原检出的执行入口](../../deployment/local-gpu.md#frozen)。

## 3　手动调试时怎样限制开销 {#manual}

以下步骤适合隔离某个问题。已选上面的自动流程时无需再跑一遍。单独执行的命令允许只跑某一阶段，比如只训练 ACT 或只跑联调。每条命令都从指定计划的第一项开始检查。

### 只增加一个基准回合 {#benchmark}

```bash
python main.py baseline dev --limit 1
```

从空开发目录启动时，先运行 Spatial 任务 0、初态 46。确认回合包里有视频和逐步记录后，再选是否进入正式清单。下一条命令会新增一条正式回合。

```bash
python main.py baseline run --limit 1
```

输出含 `study`、`completed`、`resumed`、`total`。从空批次启动、每次额度为 1，前两次成功写包时典型计数如下。

| 调用 | `completed` | `resumed` | `total` | 解释 |
| --- | ---: | ---: | ---: | --- |
| 第一次 | 1 | 0 | 1,200 | 写入初态 1 |
| 第二次 | 1 | 1 | 1,200 | 校验初态 1，新增初态 2 |
| 完整批次再次运行 | 0 | 1,200 | 1,200 | 所有包通过校验，无需再次推理 |

`completed` 计本次已写入的有效回合，包含超时。并行时所有工作进程共用同一个 `--limit` 额度。`resumed` 只计这一次扫描到并核验通过的已有包。如果目录中间缺包，程序达到上限后遇到下一个缺项就会停止，后面可能还有未扫描的包。全局数量用[归档核验](#audit)读取。

### 从一份训练结果进入五组比较 {#matrix}

先按[ACT 训练与选模](../control/act.md#train)得到 `ACT_RUN`。逐条执行，每一步确认输出再继续。

```bash
python main.py act check ACT_RUN
python main.py act curve ACT_RUN
python main.py ablate pilot ACT_RUN --limit 15
python main.py ablate pilot ACT_RUN
python main.py ablate run ACT_RUN
```

1. `act check` 报告入选步号和权重摘要。`act curve` 依次回放所有候选，只使用标准工况的 ACT。开发回放用于观察学习过程，不能替代留出集选模。
2. 首次联调从空目录增加 15 条时，会覆盖 Spatial 的一个完整块。中断恢复时额度按**新增回合数**计算。比如已有 8 条，想补齐第一块且没有其他缺项，应让本次增加 7 条。
3. 去掉 `--limit` 补齐其余联调项。核对 `complete_blocks` 为 4，再看[每组收到的文本和光照检查](../experiments/protocol.md#三类条件)。最后一行使用正式清单，开销最大。

`--until 2000` 用于 ACT 训练的**绝对更新终点**。`--limit 15` 用于评测的**本次新增额度**。`--through pilot` 用于全流程的**阶段终点**。`act curve` 和 `reproduce` 都不接受 `--limit`。

## 4　确认一次调用到底留下了什么 {#audit}

把终端的 `study=` 后的编号抄下来。先用仓库自带的小样本运行下例，随后可以用自己的 `paths.archive_dir / "studies" / "批次目录名"` 替换 `folder`。仅对 `benchmark_`、`curve_`、`pilot_`、`controlled_` 批次使用。`dev_` 走[开发轨迹诊断](../experiments/improvement.md#开发回放与冻结判据)。

```python
from configs import paths
from src.vla_manipulation.api import audit

folder = paths.root / "outputs/runs/reference/benchmark_b6ca1929ef97b1f5"
status = audit(folder, progress=True)
print(status["verified"], status["total"], status["errors"])
print(status["next"])
if "complete_blocks" in status:
    print("blocks", status["complete_blocks"])
if status["verified"] == status["total"]:
    print("ready", audit(folder)["commit"])
```

```text
1 1200 0
smolvla_standard_libero_spatial_t0_s42_i2
```

仓库只随附第 1 个原始包。即使[单任务复算示例](../experiments/sample.md)另附 30 条摘要，这个目录仍只有 1 个可按 ZIP 核验的回合。`next` 是清单中最早缺失的一项。`errors` 是异常尝试的记录数，不能用它从分母里扣掉任务失败。已损坏的 ZIP 会先抛出异常。

## 5　从异常定位到下一步 {#errors}

| 现象 | 先读 | 处理方式 |
| --- | --- | --- |
| 输出里只有 `cases` | 检查命令是否含 `plan` | 这是预览。确认预算后再执行相应的运行命令 |
| 训练目录已有文件，仍要从头训练 | `plan.json` 里的提交号、数据摘要与 `archive_dir` | 按[同版本恢复](./reproduction.md#resume)查找原计划。先确认上一个进程已退出 |
| 只有零散文件，没有完整包 | 批次内的 `errors/` 和单回合日志 | 保留故障证据。修复原因后用原命令重试，散文件不能计算为完成 |
| 联调够 15 条，完整块数仍为零 | 核对回合键、初态、条件和策略 | 补同一计划下缺失项。不同初态的片段无法组成一块 |
| 成功数差了几个，想知道具体场景 | 核对 `gained`、`lost` 和逐回合表 | 按[配对公式](../experiments/protocol.md#如何读配对差值)对照两组，再回到视频和动作记录 |
