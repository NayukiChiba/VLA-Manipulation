---
search: false
---

# 课程全流程 · 从选题到提交

《具身智能与机器人VLA模型》研究生综合作业选择**赛道 A · 桌面与通用操作**。复现对象是 SmolVLA。我们关心指令改写后，机器人能否选对物体、完成放置，以及更频繁地观察能否减少抓取失败。

[原始要求整理](./requirements/index.md) · [评分与日期](./requirements/schedule.md) · [阶段计划](./plan/index.md) · [论文索引](./reports.md) · [核对表](./checklist.md)

## 从课程要求找到项目材料

| 课程要求 | 本项目的安排 | 复核位置 |
| --- | --- | --- |
| [基座、改进与非 VLA 对照](./requirements/index.md#requirements) | 用官方权重复现 SmolVLA，自行训练无语言 ACT，比较语言处理与动作调度 | [模型与接口](../project/policy.md) · [来源与许可](../project/references.md) |
| [进阶技术](./requirements/technical.md#method) | 研究高层指令检索与低层动作执行的分工，单独检验每个组件 | [改进假设](../project/improvement.md) |
| [量化验证](./requirements/technical.md#experiments) | 四套标准任务复现与五组受控比较分别统计，区分测试种子与训练次数 | [分组与统计](../project/protocol.md) |
| [演示与归档](./requirements/submission.md#media) | 关联曲线、关键帧、视频、逐回合结果与实验编号 | [素材索引](./reports.md) · [核对表](./checklist.md) |

以下是本项目的实施顺序。课程原件的九章及实际页码见[原件导航](./requirements/index.md)。

## 1　先确定什么算成功

先读[三条赛道](./requirements/tracks.md)，再看[项目选型](../project/index.md)。固定一个仿真任务和初始状态，只替换保持原意的语言描述。成功以仿真环境给出的任务判定为准。查看视频可以定位失败原因，不能替代计分。

## 2　跑通 SmolVLA 基线

在 [Linux GPU 或 Colab](../deployment/index.md) 加载公开权重。记录模型看到的图像、指令与状态，保存首个回合的结果和视频。无论成功或失败，都要能从日志解释程序执行到了哪里。整理成[一页进展](./plan/environment.md)。

### 从单回合扩展到四套任务

先复核标准四套任务，再在预先选定的子集上训练 ACT，对比改写前后的表现。根据失败类型写出可验证的预期和代价，形成[基线与方案](./plan/baseline.md)。

## 3　将两项改进拆开验证

分别启用指令处理与动作调度，比较[相同条件下的五组策略](../project/protocol.md)。保留失败案例，检查各评测种子的均值、样本方差与延迟，再[锁定数据与视频](./plan/experiments.md)。

## 4　整理报告与归档

从图表反查实验编号，从实验编号找到权重、配置和原始日志。按[最终提交计划](./plan/submission.md)在干净目录复核整包，再按课程原件指定渠道提交。最终截止时间为 **2027 年 1 月 23 日 23:59（北京时间）**。
