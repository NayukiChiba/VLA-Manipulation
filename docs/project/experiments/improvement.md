# 改进假设与消融

有两种失败在终点画面里很难区分。一种是听懂了“放进篮子”却选错罐头，另一种是选对了罐头，但闭合夹爪时机械臂已经偏离。我们分别在**开始回合时处理一次指令**，在**每次预测后决定执行多少步**。两个组件都不更新 SmolVLA 权重。

本页用真实开发记录解释规则。是否改善任务成功率，要看[五组闭环评测](./protocol.md#五组对照)。规则测试通过、替换次数增多或动作段变短，都不能代替成功率。

## 两个组件接在哪里

以下路径相对 `src/vla_manipulation/`。从批量回合实现 [create_rollout](https://github.com/NayukiChiba/VLA-Manipulation/blob/main/src/vla_manipulation/infrastructure/simulation/rollout.py) 进入，可以按调用顺序跟踪数据。

| 时机 | 源码与函数 | 输入 → 输出 |
| --- | --- | --- |
| 创建评测计划 | `application/use_cases/evaluation/plans.py` 的 `design` | 正式改写、开发文本、策略参数 → 条件清单 |
| 每回合开始 | `application/use_cases/policy/instruction.py` 的 `policy_input` | 环境原句和工况 → 该组收到的文本与诊断记录 |
| 首次遇到检索组 | `infrastructure/policies/language.py` 的 `make_retriever` | 训练示范清单、固定模型修订 → 可重复使用的检索器 |
| 每个启用调度的回合 | `application/use_cases/policy/control.py` 的 `adapt` | 基座预测函数、调度参数、空历史 → 这个回合的预测函数 |
| 每次预测 | `domain/policy/schedule.py` 的 `schedule` | 动作前缀、上次夹爪符号 → 事件、执行长度、下一符号 |
| 每个控制步 | `application/use_cases/evaluation/episode.py` 的 `run_episode` | 限幅动作 → 新观测、成功标志、终止原因和逐步日志 |

只开语言模块时，策略仍执行默认长度。只开调度时，策略直接读取该条件给出的文本。二者都开时，检索器先确定本回合实际使用的指令，后续每次推理都沿用这一条。调度器只能查看预测动作和已保留的夹爪符号。

## 假设一　先确认物体与空间关系

参考 [Hi Robot](https://arxiv.org/abs/2502.19417) 的分层思路，这里自研了一个受限的英语指令检索器。目标是把等义表达还原成策略熟悉的句子，同时避免把“篮子旁边”改成“篮子里面”。

### 候选库与相似度

1. `training_texts` 读取 `paths.dataset_dir/<数据配置摘要前缀>/manifest.json`。默认子目录是 `9351c75956afdefb`，由数据配置生成。先将清单原始字节的摘要与 `configs/training.yaml` 的 `dataset_sha256` 比对，再检查轨迹划分。只保留存在训练轨迹的任务原句，去重检查后排序。默认有 [4 条候选](../control/dataset.md)，不使用正式改写、真实任务编号或相机画面挑选答案。
2. `infrastructure/policies/retrieval.py` 加载 `configs/language.yaml` 中固定的 [all-MiniLM-L6-v2 修订](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/tree/1110a243fdf4706b3f48f1d95db1a4f5529b4d41)（Apache-2.0）。在 CPU 上推理，最多 96 个 token。按注意力掩码排除填充位置后，对最后一层序列特征取平均，再按 L2 范数归一化。
3. 候选向量只在创建检索器时计算一次。每回合把输入编码为一个 384 维向量，`bank @ query` 产生四个余弦相似度。`score` 是第一名得分，`margin` 是第一名减第二名。`retrieval_ms` 从编码输入开始计时，包含排名与约束检查，不含加载模型和构造候选库。

### 为什么高分仍可能保留原句

`domain/policy/language.py` 的 [select_instruction](https://github.com/NayukiChiba/VLA-Manipulation/blob/main/src/vla_manipulation/domain/policy/language.py) 先校验候选与得分数量相同、至少有两项且得分有限。然后按表中顺序决定 `reason`。只有最后一行会替换文本。

| 首个满足的条件 | `reason` | 传给下层的 `instruction` |
| --- | --- | --- |
| 输入与候选中的原文逐字相同 | `original` | 用户输入 |
| `score < 0.65` | `score` | 用户输入 |
| `margin < 0.06` | `margin` | 用户输入 |
| 输入不能完整解析，或操作约束与首选不同 | `constraints` | 用户输入 |
| 分数、领先幅度和语义约束均通过 | `matched` | 首选候选原文 |

`constraints` 使用完整正则匹配。它会处理大小写、空格、特定礼貌前缀、`center/centre/middle`、`dish/plate`，并把 `in/into/inside` 同归为容器内部。抽屉任务要求打开中间抽屉。黑碗任务要求目标物位于盘子与小瓷碗之间。罐头任务则保留物体列表、放置关系和容器。缺少修饰、额外物体、否定、歧义指代或词表外表达都可能无法解析。

例如，开发记录里的 `Pull open the center drawer of the cabinet.` 得分 0.914、领先 0.581。两句均解析成 `("open", "drawer", "middle", "cabinet")`，遂采用 `open the middle drawer of the cabinet`。另一个开发输入 `Put both the alphabet soup and the tomato sauce beside the basket.` 得分更高，达到 0.977，领先 0.215。但 `beside` 不属于允许关系，规则保留用户原句。回退只阻止检索器改写含义，基座仍会看到完整输入。

### 指令开发验证

先看已保存的结果。在仓库根目录使用项目 Python，下面的例子只读 `tests/fixtures/reference/language.json`，不需要模型或示范。

```python
import json
from collections import Counter

from configs import paths

file = paths.root / "tests/fixtures/reference/language.json"
report = json.loads(file.read_bytes())
rows = report["records"]
print(Counter(r["reason"] for r in rows))
for row in rows:
    if "beside the basket" in row["input"]:
        print(row["input"], row["candidate"], row["instruction"], sep="\n")
        print(row["reason"], round(row["score"], 3), round(row["margin"], 3))
```

| 执行提交 `94f7299`，开发记录 `73211803` | 实际结果 |
| --- | --- |
| `configs/language_dev.yaml` 的 12 条正例 | 12 条命中相应原句，最低分 0.844，最小领先差 0.180 |
| 同文件的 16 条冲突或歧义输入 | 15 条因约束回退，1 条因低分回退，错误替换 0 条 |
| 28 次处理耗时 | Colab 单线程 CPU 中位数 23.60 ms。当时另有基准运行，仅记录开发环境开销 |

想查分数阈值和冲突规则，在开发机运行以下测试。测试注入手工得分，不下载模型。

```bash
python -m pytest -q tests/test_language.py
```

要重新计算句向量，在训练机准备好[示范](../control/dataset.md)和依赖。`download --training` 的资源自检已调用 `check_language`，会在正例未全部命中或负例发生误替换时停止。只需复查指令时，在独立 Python 进程中调用以下接口。平台配置要在加载模型前生效。

```python
from configs import paths
from src.vla_manipulation.api import check_language
from src.vla_manipulation.launchers.download import configure_runtime

configure_runtime()
report = check_language()
print(report)
print(paths.instructions_dir / f"{report['sha256']}.json")
```

新文件默认位于 `outputs/runs/diagnostics/instructions/`。文件内容含实际计时，重复运行时摘要可能不同。比较 `correct`、`positives`、`false_replacements` 和逐条 `records`，不要要求新文件与历史计时完全相同。

## 假设二　抓取时更快更新动作

基座预测 50 步，默认只把前 10 步交给控制循环。调度器在这 10 步里找出首个需要提前观察的时刻。它不读取目标坐标、接触真值、任务编号或成功判据。判断只依赖解归一化后的七维动作，最终传给环境时才逐轴限幅。详见[动作接口](../control/policy.md#预测与执行)。

### 阈值与边界

默认值来自 `configs/schedule.yaml`，与 [Issue #14](https://github.com/NayukiChiba/VLA-Manipulation/issues/14) 的初始设置一致。

| 字段 | 值 | 如何使用 |
| --- | ---: | --- |
| `execution_steps` | 10 | 最多检查并执行前 10 个动作 |
| `speed_threshold` | 0.12 | 平移前三维的欧氏范数严格小于该值才算低幅度，单位为相对控制命令幅度，不能读成 m/s |
| `slow_steps` | 3 | 块内连续三步低幅度触发 `slow`。任一步达到阈值便清零，新块也从零开始 |
| `gripper_threshold` | 0.2 | 大于 0.2 记正，小于 −0.2 记负，含边界的死区内保持原符号。由正变负或由负变正时触发 `gripper` |
| `minimum_steps` | 3 | 即使第 1 步触发，也先给出 3 步，若可用前缀不足 3 步则按实际长度给出 |

第一次调用的夹爪符号为 0。第一次出现稳定正负值只建立历史。两类事件同一步首次触发时，夹爪优先。记最早事件为 `event`，步号从 1 起算。令 `available` 为本次可检查的步数，有事件时 `steps = min(available, max(event, minimum_steps))`，没有事件时记 `fixed` 并保留整个前缀。只继承保留部分末尾的 `last_sign`，未执行的尾部不能改变新块历史。

### 用已保存的动作解释一次判断

`tests/fixtures/reference/schedule.json` 中，Object 开发回合的第 13 块有 10 步可用，第 1 步就遇到符号切换，计划执行 3 步，最后的稳定符号为 −1。以下代码打印原始判断并统计缩短的次数，无需仿真。

```python
import json
from collections import Counter

from configs import paths

file = paths.root / "tests/fixtures/reference/schedule.json"
report = json.loads(file.read_bytes())
blocks = report["records"]["smolvla_standard_libero_object_t0_s42_i46"]
print(next(r for r in blocks if r["chunk"] == 13))
all_blocks = [r for sequence in report["records"].values() for r in sequence]
print(len(all_blocks))
print(Counter(r["reason"] for r in all_blocks if r["steps"] < r["available"]))
```

低速也有边界。假设前六步幅度依次为 `0.01, 0.01, 0.12, 0.01, 0.01, 0.01`，夹爪始终不变。第 3 步刚好等于 0.12，连续计数依次为 `1, 2, 0, 1, 2, 3`，第 6 步触发低速。可在开发机运行 `python -m pytest -q tests/test_schedule.py` 验证这个例子、短块、死区以及被丢弃动作的处理。

### 开发回放与冻结判据

要检查自己的开发记录，先在 GPU 端执行 `python main.py baseline dev`，记下实际返回的 `dev_…` 名称。将下方 `DEV` 替换为该目录名，保留原始 `plan.json` 和四个 ZIP。回放本身可以在持有文件的开发机执行。

```python
from configs import paths
from src.vla_manipulation.api import check_schedule

study = paths.archive_dir / "eval" / "DEV"
result = check_schedule(study)
print(result["summary"])
print(paths.chunks_dir / f"{result['sha256']}.json")
```

`infrastructure/simulation/schedule.py` 的 `check_schedule` 只接受与默认开发清单匹配的归档。它从 `steps.jsonl` 中按块读取 `raw`，根据已执行的真实动作重建下一块的夹爪历史。只计 `steps < available` 的事件。新记录默认写入 `outputs/runs/diagnostics/action_chunks/`。

| 套件，任务 0、种子 42、初态 46 | 已执行块数 | 低速缩短 | 夹爪缩短 |
| --- | ---: | ---: | ---: |
| Spatial | 8 | 0 | 1 |
| Object | 28 | 13 | 2 |
| Goal | 12 | 0 | 0 |
| Long | 27 | 2 | 3 |

上述结果来自 `cb9a264` 的开发回放，批次 `dev_0b911c29adcd5d1a`，诊断记录 `ce5c8066`。75 段中有 21 段满足缩短条件。Object 的 13 次低速触发也可能来自机械臂停滞，Goal 一次都没有触发。回放能检查判断位置，不能预测更早观察后将出现的新图像。闭环执行时 `adapt` 会重新调用模型并丢弃旧动作的剩余部分。

## 如何归因

在 `controlled_…` 批次内选定相同任务、种子和初态。先看同一条件下 `smolvla`、`language`、`adaptive`、`combined` 四个包，再比较同一策略的 `standard` 和 `paraphrase`。可按以下顺序查明差别。

1. 先按[配对规则](./protocol.md#三类条件)核对初态。比较 `result.json` 中的 `task`、`language.input`、`language.instruction`，分清环境原句、实验输入和实际送给策略的句子。`language.reason=matched` 才表示检索命中。顶层 `reason` 表示回合如何结束。
2. 看 `decisions`。只有自适应和组合组记录调度，每次调用对应一项。第 `k` 次预测的记录在 `decisions[k - 1]`，实际执行的行满足 `steps.jsonl` 中 `chunk == k`。终止发生在动作段内部时，实际步数会少于该段计划长度。
3. 同一初态下，先比较第一步动作，再定位两组第一次采用不同长度或不同动作的时刻。观察 `episode.mp4` 前后帧，检查是否选错目标、夹空、错放或仅仅变慢。控制步 `k` 完成后的画面对应从 0 编号的第 `k` 帧。终止后不再对齐。
4. 汇总时同时列出成功和退步的场景。用[配对差值](./protocol.md#如何读配对差值)检查组合相对单项的净增益，另列检索耗时、动作块数与有效控制频率。若只有高分回退或缩短而没有成功率改善，应保留这一结果。

两份历史诊断的完整 SHA-256 可在 [参考文件清单](https://github.com/NayukiChiba/VLA-Manipulation/blob/main/tests/fixtures/reference/SHA256SUMS) 中核对。
