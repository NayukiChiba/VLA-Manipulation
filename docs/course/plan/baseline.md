---
search: false
---

# 复现基线与提出改进

**2027 年 1 月 2 日前**交付基线结果和 **1–2 页改进方案书**，写清改进动机与预期收益。[课程进度表](../requirements/schedule.md#milestones)没有规定这一天要交消融结果。下文的四套件规模、ACT 训练预算和举证方式是本项目的实施安排。

## 已复算的基准和对照权重 {#measured}

同卡清单 `benchmark_b6ca1929ef97b1f5` 对应提交 `db4129c`，1,200 份回合包均通过校验。下表每套件每种子的分母为 100，超时计失败。成功率方差以 0–1 比例为单位，使用三个种子的样本方差。推理时间先在各个种子内取中位数，再等权平均。

| 套件 | 种子 42 | 种子 43 | 种子 44 | 成功率 | 方差 | 推理时间 (ms) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Spatial | 84 | 86 | 83 | 84.33% | 0.000233 | 165.39 |
| Object | 92 | 92 | 91 | 91.67% | 0.000033 | 170.96 |
| Goal | 85 | 91 | 90 | 88.67% | 0.001033 | 166.42 |
| Long | 62 | 69 | 68 | 66.33% | 0.001433 | 159.85 |
| 合计 | 323 | 338 | 332 | 82.75% | 0.000356 | 163.60 |

完整基准成功 993 次。207 次失败中，101 次出现在 Long。Long 的任务 0 成功 11/30，任务 1 成功 27/30。受控实验只使用每套件任务 0，基座和 ACT 的差值必须从相同初态的四任务记录计算。

ACT 运行 `act_0cd7513d71a8e9e0` 对应提交 `600a844`。单卡、14 个加载进程、批量 16。第 1,000 步保存后恢复，第 8,000 步结束。每次使用同样 512 个验证窗口、156,401 个有效动作元素。

| 更新步 | 验证 L1 | 开发回放成功数（每次 4 条） |
| ---: | ---: | ---: |
| 2,000 | 0.411558 | 1 |
| 4,000 | 0.409677 | 3 |
| 6,000 | 0.415557 | 3 |
| 8,000 | 0.409508 | 3 |

按最低验证 L1 选第 8,000 步，权重摘要前缀为 `2a5646a4daaa`。开发初态 46 的回放不参加选模。另有 60 条联调记录 `pilot_2ee41a32d1a8a0d5`。Spatial 任务 0 在种子 42 的同初态下，原句第 76 步成功，等义改写第 280 步超时。该实例用于提出问题，正式效应按[配对设计](./experiments.md#pairs)计算。

## 1　从单回合转入正式基准 {#benchmark}

先用[单回合记录](./environment.md)确认基座能加载、两路图像正确、环境可重置。初态 0 的重复验证只能说明管道是否跑通。正式批次应在同一张卡上从头评测，先前其他设备的回放独立保存。

在仓库根目录、已激活的环境中查看计划。第一条只读当前代码和配置。第二条实际启动仿真，只在已按[部署指南](../../deployment/index.md)准备好的 GPU 上运行。

```bash
python main.py reproduce --plan
python main.py reproduce --through benchmark
```

已有正在运行的批次时，直接查进度，避免启动第二个进程。先核对执行提交、设备、权重版本和 `study=benchmark_…`。旧批次在原检出继续，切换版本前阅读[复跑与恢复](../../project/usage/reproduction.md)。换版本产生的新清单单独统计。

1. 对照[初态表](../../project/experiments/protocol.md#初态怎样分配)核对种子 42、43、44。每套件 10 个任务，每任务每种子 10 个初态，每套件共 300 个回合。
2. 在 `paths.archive_dir/studies/benchmark_…/` 找到 `plan.json` 和以回合键命名的 ZIP。按[归档与异常](../../project/experiments/protocol.md#归档与异常)检查缺项和异常尝试。保留 `errors/` 便于解释补跑。
3. 抽查一个成功和一个失败样本。在 `config.json` 的 `case` 中确认任务、种子与初态，查看 `result.json` 的 `language.input`、`success`、`reason` 和 `steps`，再对照 `steps.jsonl` 与 `episode.mp4`。若某类样本没有出现，按实际记录。

## 2　把归档变成基线表 {#table}

下例在仓库根目录读取当前平台的归档，不推理。逐批打印进度，只复算已收齐的完整清单。若目录下存在多次运行，按第一步登记的编号取一份。仅有仓库内的单个参考包时，先做[单条回放练习](../../project/experiments/protocol.md#独立复算)。

```python
from configs import paths
from src.vla_manipulation.api import audit

for folder in sorted((paths.archive_dir / "studies").glob("benchmark_*")):
    progress = audit(folder, progress=True)
    print(folder.name, progress)
    if progress["verified"] != progress["total"]:
        continue
    metrics = audit(folder)["metrics"]
    for label, table in metrics.items():
        if "/task_" in label:
            continue
        for seed, row in table["per_seed"].items():
            print(
                label, seed, row["successes"], row["episodes"], row["successful_steps"]
            )
            print(
                row["inference_median_ms"], row["inference_p95_ms"], row["effective_hz"]
            )
        print(label, table["aggregate"]["success_rate"])
```

| 写进表格的列 | 从哪里取、怎样复核 |
| --- | --- |
| 套件、种子、成功数 / 总数 | 每种子每套件分母为 100，`all` 为 400。逐任务排查时查看 `metrics["libero_spatial/task_0"]` 等条目 |
| 成功率、种子间波动 | 每种子先用成功数除以总数。`aggregate.success_rate` 给出三个比例的均值和样本方差。改写成百分比时同步标明方差单位 |
| 成功所需步数 | `successful_steps` 只含成功回合。没有成功时写缺失，并保留该组成功数 0 |
| 延迟与吞吐 | 上例第二行分别为每次动作块调用的中位数和 P95（ms）、端到端控制频率（Hz）。另列仿真设定 20 Hz。见[计时口径](../../project/experiments/protocol.md#统计口径) |

`reproduce` 完成核验后还会在 `paths.audits_dir/<清单名>.json` 保存汇总。报告底表保留未舍入值和清单编号。引用[上游来源](../../project/experiments/references.md)时并列说明权重、任务、初态、步数上限、预热和动作执行长度的差异，协议不一致时避免计算相对提升。

## 3　准备无语言对照与失败证据 {#evidence}

本项目采用 ACT 满足[非 VLA 对照](../requirements/technical.md#ablation)。若继续使用上面的顺序流程，在同一环境运行下一条。它会先检查完整基准，再准备数据、训练或恢复并核验所选权重。

```bash
python main.py reproduce --through training
```

- **示范。** 按[数据核验](../../project/control/dataset.md#check)登记数据来源、清单摘要及每任务轨迹数。四套件各取任务 0，按完整轨迹划分，共 131 条训练、34 条验证。对照范围仅限这四个任务。
- **训练。** 按[训练归档](../../project/control/act.md#run-id)记录 `act_…`、8,000 步预算、实际完成步数、训练耗时、损失、验证集 L1 和所选权重摘要。区分 ACT 更新与使用公开权重的 SmolVLA 推理。尚未完成的项写明进度。
- **失败。** 先从正式基准取原句失败回合，注明最早能判断偏差的帧、仿真时间和可见动作。可标记选错物体、接近失败、夹取失败、放置错误或无法判定。超时只说明用完预算。
- **措辞假设。** 若要在方案中举改写实例，完成训练后可用 `python main.py reproduce --through pilot` 跑开发曲线与小规模联调。在 `pilot_…` 内固定 SmolVLA、任务与初态 46，对照 `standard` 和 `paraphrase` 的首帧、指令和轨迹。标注开发样本，不提前引用[正式 60 对措辞诊断](../reports.md#wording)。

## 方案书

建议按下表安排两页。只交一页时压缩图表，保留基线分母、失败证据、改动理由和预期收益。

| 位置 | 需要回答的问题 | 可复核材料 |
| --- | --- | --- |
| 第 1 页上半 | 用哪份模型、在哪些任务和预算下复现 | 基座来源、执行提交、清单编号、四套件结果表与文献边界 |
| 第 1 页下半 | 哪一个现象值得改 | 一条失败轨迹的回合键、指令、关键帧、时间和不确定之处 |
| 第 2 页上半 | 为什么改指令处理与调度 | [文献依据](../requirements/references.md)、[组件位置](../../project/experiments/improvement.md#两个组件接在哪里)、预期改善的指标与可能代价 |
| 第 2 页下半 | 如何检验，什么结果会否定假设 | [五组对照](../../project/experiments/protocol.md#五组对照)、三类条件、固定种子与初态、900 个正式回合的计算预算 |

在[论文仓库编译方案](../reports.md#独立编译)，核对正文和基线表中的实验编号。进入[消融与冻结](./experiments.md)前固定改写、光照、任务、指标、预算和停止规则。如开发证据不支持原假设，先记录修订依据。

[返回课程目录](../index.md)
