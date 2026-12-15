---
search: false
---

# 课程全流程 · 从选题到提交

**[课程要求 · 按原件九章查阅](./requirements/index.md)** · [评分与日期](./requirements/schedule.md) · [阶段计划](./plan/index.md) · [论文与素材](./reports.md) · [提交核对表](./checklist.md)

《具身智能与机器人VLA模型》研究生综合作业选择**赛道 A · 桌面与通用操作**。复现对象是 SmolVLA。我们关心指令改写后，机器人能否选对物体、完成放置，以及更频繁地观察能否减少抓取失败。

## 从课程要求找到项目材料

| 课程要求 | 本项目的安排 | 复核位置 |
| --- | --- | --- |
| [基座、改进与非 VLA 对照](./requirements/index.md#requirements) | 用官方权重复现 SmolVLA，自行训练无语言 ACT，比较语言处理与动作调度 | [模型与接口](../project/control/policy.md) · [来源与许可](../project/experiments/references.md) |
| [进阶技术](./requirements/technical.md#method) | 研究高层指令检索与低层动作执行的分工，单独检验每个组件 | [改进假设](../project/experiments/improvement.md) |
| [量化验证](./requirements/technical.md#experiments) | 四套标准任务复现与五组受控比较分别统计，区分测试种子与训练次数 | [分组与统计](../project/experiments/protocol.md) |
| [演示与归档](./requirements/submission.md#media) | 关联曲线、关键帧、视频、逐回合结果与实验编号 | [素材索引](./reports.md) · [核对表](./checklist.md) |

以下是本项目的实施顺序。课程原件的九章及实际页码见[原件导航](./requirements/index.md)。

## 按评分项找到证据 {#evidence}

本表把[六项评分](./requirements/schedule.md#grading)对应到可复核的文件。分值是各项上限。进度和未完成项见[阶段路线图](./plan/index.md)和[自查清单](./checklist.md)。

| 评分项 | 复核动作 | 写入报告前还要检查 |
| --- | --- | --- |
| 环境与基线复现 15 分 | 从[环境验证](./plan/environment.md)找 T4 的两次独立重放，再看[单任务复算示例](../project/experiments/sample.md)与[完整基准表](./plan/baseline.md#table) | [单卡基准](../project/experiments/protocol.md#measured)成功 993/1,200。复算示例只覆盖一个任务。T4 开发记录不并入正式结果 |
| 改进方法 25 分 | 从[论文索引](./requirements/references.md)定位依据，按[控制原理](../project/control/control.md)和[指令、动作两个组件](../project/experiments/improvement.md)逐项核对源码及参数 | 为何设置约束、何时拒绝改写、何时缩短前缀。说明权重是否更新，并核对[只改推理的条款](./requirements/faq.md#finetune) |
| 实验验证 25 分 | [检查点选择](../project/control/act.md#选择规则) → [五组配对](../project/experiments/protocol.md#五组对照) → [消融与冻结](./plan/experiments.md#pairs) | 保存各个种子的分母、正向与反向变化、均值和样本方差。校验 60 个完整配对块 |
| 演示材料 10 分 | 从[原始回合](../project/experiments/evidence.md)找到首末帧和夹爪时刻，再按[素材索引](./reports.md#verify)核验选取的图表与短片 | [网页并排回放](../project/experiments/sample.md#compare)使用两个不同初态，不能作为同初态改进证据。原始回放也没有交付用的字幕和时间戳 |
| 代码与可复现性 15 分 | 从[批量命令](../project/usage/batch-commands.md)查启动依赖，再按[权重导出和重载](./plan/submission.md#model)复测 | 记录每个阶段的执行提交。用独立目录核对模型接口、依赖与清单摘要 |
| 报告质量 10 分 | 依照[报告结构](./requirements/submission.md#report)和[论文与素材索引](./reports.md)定位每个数字、图号、原文和附件 | 逐项核对失败分析、引用、AI 使用声明、个人信息和组队分工，最后按[原件八项自查](./checklist.md#self-check)验收 |

## 1　先确定什么算成功

先读[三条赛道](./requirements/tracks.md)，再看[项目选型](../project/index.md)。固定一个仿真任务和初始状态，只替换保持原意的语言描述。成功以仿真环境给出的任务判定为准。查看视频可以定位失败原因，不能替代计分。

## 2　跑通 SmolVLA 基线

在 [Linux GPU 或 Colab](../deployment/index.md) 加载公开权重。记录模型看到的图像、指令与状态，保存首个回合的结果和视频。无论成功或失败，都要能从日志解释程序执行到了哪里。整理成[一页进展](./plan/environment.md)。

### 从单回合扩展到四套任务

先复核标准四套任务，再在预先选定的子集上训练 ACT，对比改写前后的表现。根据失败类型写出可验证的预期和代价，形成[基线与方案](./plan/baseline.md)。

## 3　将两项改进拆开验证

分别启用指令处理与动作调度，比较[相同条件下的五组策略](../project/experiments/protocol.md)。保留失败案例，检查各评测种子的均值、样本方差与延迟，再[锁定数据与视频](./plan/experiments.md)。

## 4　整理报告与归档

从图表反查实验编号，从实验编号找到权重、配置和原始日志。按[最终提交计划](./plan/submission.md)在干净目录复核整包，再按课程原件指定渠道提交。最终截止时间为 **2027 年 1 月 23 日 23:59（北京时间）**。
