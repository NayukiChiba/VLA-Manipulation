# 桌面操作复现与实验指南

用同一条指令让机械臂从两只黑碗中选对目标。SmolVLA 能读到指令，ACT 只看相机和机械臂状态。我们想检验换一种说法、调整观察时机，是否会改变抓取表现。

<span id="guide"></span>
<span id="选择起点"></span>

**[一键复现](./usage/quickstart.md)** · [Mac 本地验证](./usage/quickstart.md#offline) · [部署环境](../deployment/index.md) · [查看训练日志](../deployment/tracking.md)

## 运行与查阅 {#usage}

<span id="local"></span>
<span id="分步运行时-每一步看什么"></span>

| 页面 | 适用场景 |
| --- | --- |
| [快速开始](./usage/quickstart.md) | 新机器一次准备环境并启动全流程，或在无卡电脑上核对样本 |
| [命令速查](./usage/commands.md) | 查 20 个入口的参数、默认值、输入编号和输出位置 |
| [批量实验](./usage/batch-commands.md) | 指定阶段、限制新增回合、确认剩余工作量 |
| [续跑与迁移](./usage/reproduction.md) | 根据提交、设备和归档识别原有批次，恢复训练和评测 |

## 控制原理与实现 {#control}

| 页面 | 能查到什么 |
| --- | --- |
| [桌面抓取与闭环控制](./control/control.md) | 怎样确定目标碗、判断成功，何时重新观察 |
| [策略输入输出](./control/policy.md) | 两路图像、状态、动作尺度和模型加载 |
| [SmolVLA 基线](./control/baseline.md) | 从第一帧跟到单回合结束，比较两次重放 |
| [ACT 示范与数据划分](./control/dataset.md) | 如何下载示范、隔离训练和验证轨迹、核对清单 |
| [ACT 训练与选模](./control/act.md) | 如何看损失、恢复检查点、用验证误差选择权重 |
| [代码结构与 API](./control/architecture.md) | 顺着命令定位参数、用例、环境实现和测试 |
| [配置与路径](./control/configuration.md) | 平台、配置覆盖顺序和运行目录 |

## 实验与证据 {#experiments}

<span id="为什么用这组模型和任务"></span>

SmolVLA 在四套件基准中成功 **993/1,200**。另有 900 个受控回合。指令改写时，仅做指令处理比基座多成功 11 次，叠加动作调度后多成功 10 次。完整分母和其他工况见[配对实测](./experiments/protocol.md#measured)。下方回放用于演示单任务复算。

| 页面 | 能核对什么 |
| --- | --- |
| [实验协议](./experiments/protocol.md) | 任务、种子、初态、五组对照和统计分母 |
| [指令处理与动作调度](./experiments/improvement.md) | 如何约束改写，何时缩短动作块的执行长度 |
| [单任务回放示例](./experiments/sample.md) | 比较不同初态的成功和超时录像，从 30 条记录复算计数 |
| [逐帧复算](./experiments/evidence.md) | 从第 42 步的闭合命令查回模型使用的观测帧 |
| [论文对照](./experiments/reading.md) | 对比视觉、语言、动作生成和推理频率 |
| [研究依据与软件来源](./experiments/references.md) | 追踪模型、数据、软件版本及上游许可 |

### 从一个任务开始看 {#example}

![初态 1，左侧为外部相机，右侧为腕部相机](./figures/initial.png)

Spatial 任务 0 要求把盘子与小瓷碗之间的黑碗放到盘上。下面两句话指向同一只碗。

| 条件 | 送给 SmolVLA 的文本 |
| --- | --- |
| 原句 | pick up the black bowl between the plate and the ramekin and place it on the plate |
| 改写 | Set the black bowl between the dish and the ramekin on the plate. |

要检验措辞影响，应在相同初态上分别执行两句指令，再核对[配对差值](./experiments/protocol.md#如何读配对差值)。[示例视频](./experiments/sample.md#compare)采用同一句原文、两个不同初态，适合观察夹爪闭合时机。
