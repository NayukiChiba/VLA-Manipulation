---
search: false
---

# 改进、消融与数据冻结

**2027 年 1 月 16 日前**完成改进、对照与消融，**锁定全部实验数据和视频**。按[进度安排](../requirements/schedule.md#milestones)，本阶段不单独提交论文。项目训练无语言 ACT，SmolVLA 保持原权重，改动发生在指令输入和动作执行环节。报告中按[只改推理的要求](../requirements/faq.md#finetune)解释并量化收益。

| [课程实验要求](../requirements/technical.md#experiments) | 项目怎样落实 |
| --- | --- |
| 至少 3 项量化指标、3 类测试条件 | 按标准、改写、降光分别给出成功率、成功回合平均步数、推理延迟和控制频率 |
| 每组至少 3 个种子、至少 20 个回合，统一初始条件和脚本 | 每组每条件用 42、43、44 三个评测种子，每种子 20 回合，合计 60 个。报告种子均值和样本方差 |
| 原基座、非 VLA 对照、逐项消融 | SmolVLA、ACT、仅指令、仅调度、组合。五组共用四套件中各自的任务 0 和同一组初态 |

## 1　先检查开发证据 {#pilot}

从[基线与训练记录](./baseline.md#evidence)取得完整 `act_…` 目录名，查 `training/<运行编号>/result.json` 的 `selected`。选模以验证集 L1 为准。在本阶段开始前，确认这份权重、基座和四任务示范划分仍与登记值一致。

**顺序执行时**，在已激活训练环境的仓库根目录，使用原 GPU 和原检出执行第一条。检查下表之后再运行第二条。前面已经完成的阶段会重新核查。

```bash
python main.py reproduce --through pilot
python main.py reproduce --through controlled
```

**单独执行时**，用实际 `act_…` 替换下表的 `ACT_RUN`。按顺序运行到联调，核对通过后才跑最后一行。两套入口选一种，避免重复启动。执行范围、预算及中断恢复见[命令速查](../../project/usage/commands.md#ablate)与[复跑指南](../../project/usage/reproduction.md)。

| 命令 | 核对点 |
| --- | --- |
| `python main.py act check ACT_RUN` | 最终权重摘要与选模记录一致，见[核验与导出](../../project/control/act.md#check) |
| `python main.py act curve ACT_RUN` | 2,000、4,000、6,000、8,000 步各生成一个 `curve_步号_…` 批次，每次只评 4 个开发回合。用于画曲线，不能凭曲线改选权重 |
| `python main.py ablate plan` | 预览 900 项协议。计划本身不能证明评测已完成 |
| `python main.py ablate pilot ACT_RUN` | `pilot_…` 的每个套件各 15 项，共 60 项、4 个完整块。与曲线同用开发初态 46，排除在正式统计外 |
| `python main.py ablate run ACT_RUN` | `controlled_…` 使用正式初态 31–45。每块 3 类条件 × 5 组策略，共 60 个块、900 个回合 |

从联调包中选一个块检查下列行为。具体检查函数和阈值见[指令验证](../../project/experiments/improvement.md#指令开发验证)、[调度回放](../../project/experiments/improvement.md#开发回放与冻结判据)。

1. 展开 `result.json` 的 `language`，对照 `input`、`instruction` 和 `reason`。仅指令组和组合组另查 `candidate`，候选库只用训练指令。联调中的改写取每套件第一条开发正例，方位冲突、颜色、否定、近似物体和低置信度回退另查 `check_language()` 的开发记录。ACT 不接收指令。
2. 在仅调度与组合组核对 `decisions`、`chunks` 与 `steps.jsonl`。定位夹爪切换时执行了几步，确认块长与剩余预算匹配，重置后从新观测开始。
3. 同一块内比较物理状态、两路首帧与指令。标准和改写应共享画面，降光应改变两路画面，同一条件下五组应收到相同的任务文本。配对检查失败时先追查配置与渲染，再决定是否重新登记批次。

## 2　按初态复算消融 {#pairs}

先完成[完整基准核查](./baseline.md#table)，再运行以下只读代码。它按当前平台逐批复核受控清单，打印三个条件下五组的种子原始值和组合相对基座的胜负。若有多个清单，保留与本轮计划一致的编号，禁止合并分母。

```python
from configs import paths
from src.vla_manipulation.api import audit

for folder in sorted((paths.archive_dir / "eval").glob("controlled_*")):
    status = audit(folder, progress=True)
    print(folder.name, status)
    if status["verified"] != 900 or status["complete_blocks"] != 60:
        continue
    result = audit(folder)
    for condition, sheet in result["metrics"].items():
        for group, scores in sheet["groups"].items():
            print(condition, group, scores["all"]["per_seed"])
        diff = sheet["contrasts"]["combined_minus_smolvla"]
        for seed, row in diff["per_seed"].items():
            assert row["n"] == 20
            assert row["delta"] == (row["gained"] - row["lost"]) / row["n"]
            print(condition, seed, row)
        print(diff["mean"], diff["sample_variance"])
```

- **主比较。** 将同一条件下的 `combined_minus_smolvla` 与两个单项各自相对基座的变化并列。均值乘 100 后单位为百分点。另列改善数和退步数，避免净收益掩盖失败。
- **拆解贡献。** `combined_minus_adaptive` 检验加入指令处理的变化，`combined_minus_language` 检验加入调度的变化。按[配对差值](../../project/experiments/protocol.md#如何读配对差值)解释交互项，结合延迟变化讨论代价。
- **比较边界。** `smolvla_minus_act` 衡量两套策略的差异，架构与训练数据也在变化。不能用完整基准的 40 个任务去减 ACT 的四任务结果。三个评测种子共用同一份 ACT 权重。

## 3　锁定数据、图表与视频 {#freeze}

本次归档固定 `benchmark_b6ca1929ef97b1f5`、`act_0cd7513d71a8e9e0`、`controlled_a60cf65e0bcb4f72`。核对[三种工况实测](../../project/experiments/protocol.md#measured)时，从 [Release](https://github.com/NayukiChiba/VLA-Manipulation/releases/tag/reproduction-v1) 取得 `vla-reproduction-v1.zip`。在 `evidence/paired.jsonl` 按套件、任务、初态和种子配对。改写条件下有 16 次从基座失败变为组合成功，6 次从成功变为失败。另 38 次判定相同。复核反例时同时检查 `interventions.csv` 和 `media.json`，区分指令变化和动作执行长度变化。

建议在独立备份中按下表保留原始目录结构。`paths.archive_dir` 负责实验归档，图表目录和核验摘要可能位于另一块盘。先看[实际路径](../../project/usage/reproduction.md)，再按[论文素材导出](../reports.md#单页评测与统计图)生成文件。

| 保留对象 | 最少要能复查什么 |
| --- | --- |
| `eval/benchmark_…`、`eval/controlled_…` | 各自的 `plan.json`、完整 SHA-256、执行提交、设备和全部回合 ZIP。分别核对 1,200 与 900，保留异常记录与补跑说明 |
| `training/act_…`、示范清单 | 计划、原始损失、验证历史、检查点索引与状态、候选权重、选模结果及示范摘要。见[断点恢复](../../project/control/act.md#resume) |
| `eval/curve_…`、`eval/pilot_…` | 四份开发曲线清单和一份联调清单。开发回合另列。保留用于方案的开发素材 |
| `paths.figures_dir/<受控清单名>/` | `figures.json`、逐回合表、未舍入统计、训练日志、单页评测和统计图 |
| `paths.media_dir/<受控清单名>/` | `media.json`、候选表、关键帧、视频和[措辞诊断](../reports.md#wording)。核对同指令的失败与成功是否真实存在 |

从备份重做一次只读复核，比较原始与备份的摘要。各抽查一个成功和一个失败案例，按视频时间戳回到源回合。登记失败原因、反例和缺项。若没有同指令改善对，明确标记该项素材尚缺。冻结后若发现问题，保留原始结果并记录修订缘由、受影响的清单与图表。

[下一步，最终提交](./submission.md) · [返回课程目录](../index.md)
