---
search: false
---

# 2.2 赛道与可选方向

作业原件第 4 页。**三条赛道任选其一，评分标准一致。** 每个赛道列出五个建议方向，可以单选、组合，也可以说明动机后自选。课程将难度和工作量纳入评分考量，给出的复现风险从低到高依次为 A、B、C。

| 赛道 | 基线任务 | 原件给出的衡量方式 |
| --- | --- | --- |
| [A 桌面与通用操作](#a) | LIBERO 四套任务中的语言条件操作 | 任务成功率 |
| [B 四足与腿足](#b) | 语言指令驱动的室内导航与越障 | 成功率、路径长度 |
| [C 人形全身操作](#c) | 按语言指令走到目标位置并完成上肢操作 | 按[共同实验要求](./technical.md#experiments)选取适用指标 |

## A　桌面与通用操作 VLA {#a}

**参考平台与基座**　操作仿真可使用 LIBERO、SimplerEnv 或 RoboCasa。工程可采用 LeRobot，搭配 OpenVLA-7B、SmolVLA-0.45B 或 π0-FAST 等基座。

**基线任务**　在 LIBERO 四套任务中，模型根据视觉观测和自然语言指令完成操作，以任务成功率衡量表现。

| 方向 | 课程列出的技术选择 |
| --- | --- |
| 1. 动作表示 | 离散 token、FAST 分词、流匹配、动作块长度 |
| 2. 空间与轨迹提示 | 参考 SpatialVLA 注入空间信息，或按 TraceVLA 的思路提供视觉轨迹提示 |
| 3. 参数高效微调 | 设计 LoRA 变体，研究哪些参数需要更新 |
| 4. 指令鲁棒性 | 考察改写和歧义对指令跟随的影响 |
| 5. 推理与执行 | 加速推理或采用异步执行 |

[通用基座与数据](./references.md#general) · [架构与数据创新](./references.md#architecture)

## B　四足与腿足 VLA {#b}

**参考平台与基座**　在 Isaac Lab 或 MuJoCo 中使用 Go2 或 ANYmal 场景。可采用 NaVILA 式高层 VLM 加低层 RL 的分工，也可参考 LocoVLM、QUAR-VLA 的端到端路线。

**基线任务**　按语言指令完成室内导航与越障，同时关注能否抵达目标和实际路径长度。

| 方向 | 课程列出的技术选择 |
| --- | --- |
| 1. 高层动作的中层表示 | 比较语言子目标与潜动作 |
| 2. 上下层接口 | 研究 VLM 与运动策略的接口频率及延迟 |
| 3. 强化学习 | 参考 MoRE，用 RL 提升四足 VLA 的可扩展性 |
| 4. 视频与人类数据预训练 | 参考 DR-VLA 和 Being-H0 |
| 5. 开放世界长程任务 | 参考 Helpful DoggyBot，研究目标取回、爬障与长程任务 |

[腿足与四足论文](./references.md#legged) · [视频预训练与近期工作](./references.md#frontier)

## C　人形全身 VLA {#c}

**参考平台与基座**　采用 Isaac Lab，底层可使用 Humanoid-Gym 或 SONIC，参考 Holo-M、WholeBodyVLA、LeVERB 的公开实现或复现。

**基线任务**　在语言指令下先移动到目标位置，再用上肢完成操作，验证全身移动操作能力。

| 方向 | 课程列出的技术选择 |
| --- | --- |
| 1. 动作生成 | Holo-M 式离散动作 token 与分组扩散 |
| 2. 全身表示 | WholeBodyVLA 式全身统一潜空间 |
| 3. 动作翻译 | LeVERB 式潜动作 VLA 加 RL 翻译 |
| 4. 双系统分工 | GR00T N1 式 System 1 与 System 2 |
| 5. 跨本体迁移 | 在不同机器人本体之间迁移动作能力 |

[人形全身 VLA 与控制论文](./references.md#humanoid)

::: info 本项目选择
选择赛道 A，采用 SmolVLA 与 LIBERO。研究指令改写和动作调度，并加入无语言 ACT 对照。详见[项目选型](../../project/index.md)和[改进方案](../../project/experiments/improvement.md)。这些是本项目的实施选择。
:::

[返回基本要求](./index.md#requirements) · [继续阅读技术路线](./technical.md)

[返回课程目录](../index.md)
