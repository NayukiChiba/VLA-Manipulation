# 桌面操作复现与实验指南

在 LIBERO Spatial 任务 0 的桌面上有两只黑碗。要按指令**把盘子与小瓷碗之间的那只黑碗放到盘子上**，机械臂需要先根据位置选对物体，再完成接近、夹取、移动和放置。这里用公开 SmolVLA 做基线，用不接收语言的 ACT 做对照。

![初态 1 的双视角观测，左侧为外部相机，右侧为腕部相机](./figures/initial.png)

*初态 1，种子 42，原始双视角首帧。这一次在第 83 步成功。相同原句和种子换到初态 2，机械臂在第 280 步超时。[并排播放两段原始记录](./experiments/sample.md#compare)。*

## 从一个任务开始看 {#example}

**完整评测进行中。** 这两段回放来自一个任务的标准工况。可以从[单任务示例](./experiments/sample.md#sample)学习如何统计超时，再跟着[第 42 步闭合的例子](./experiments/evidence.md#gripper)定位到模型做决定的观测帧。

**要检验的问题。** 只换说法，机械臂还能否选对碗？对照原句和 [`controlled.yaml`](https://github.com/NayukiChiba/VLA-Manipulation/blob/main/configs/controlled.yaml) 中的第一条改写。

| 条件 | 送给原始 SmolVLA 的文本 |
| --- | --- |
| 原句 | pick up the black bowl between the plate and the ramekin and place it on the plate |
| 改写 | Set the black bowl between the dish and the ramekin on the plate. |

如果找对了碗，夹爪却在靠近时错过目标，更快重新观察是否有用？[指令处理与动作调度](./experiments/improvement.md)分别检验这两个假设。上面的两段回放改变了初态。要判断改写或调度效果，必须在[相同初态的配对回合](./experiments/protocol.md#三类条件)中只改变需要检验的因素。

## 最小验证，从仓库里的记录重算 {#local}

在已有 Git 和 uv 的电脑上执行。首次安装依赖需联网，核对样本用 CPU 即可。已有检出从第三行开始。

```bash
git clone https://github.com/NayukiChiba/VLA-Manipulation.git
cd VLA-Manipulation
uv sync --locked --inexact
uv run --no-sync pytest -q tests/test_reference.py
uv run --no-sync python main.py reproduce --plan
```

第一项检查覆盖文件摘要、两次独立重放、一个完整基准包和 30 条任务摘要。第二项打印计划，默认正式规模为 1,200 和 900，训练预算为 8,000 步。想自己核对分母，继续执行[单任务的 Python 示例](./experiments/sample.md#recompute)。

## 按问题查阅文档 {#guide}

| 你想弄清什么 | 对应页面 | 阅读后可以做什么 |
| --- | --- | --- |
| 刚拿到项目，先跑哪一步 | [第一次运行](./usage/quickstart.md) · [安装与验收](../deployment/index.md) | 根据有没有 GPU 选择样本复核或新实验 |
| 一个操作和一批实验怎么启动 | [命令速查](./usage/commands.md) · [批量实验](./usage/batch-commands.md) | 查 19 个具体入口、参数含义、前置条件和预算 |
| 已经跑过的能否继续用 | [配置与路径](./control/configuration.md) · [恢复与迁移](./usage/reproduction.md) | 确认实际生效的路径、执行版本、计划签名与续跑位置 |
| 环境如何决定抓取成功 | [控制原理](./control/control.md) · [策略接口](./control/policy.md) | 看懂目标关系、两种训练目标、传感器与动作尺度 |
| 从一条指令到一次真实运行 | [SmolVLA 基线](./control/baseline.md) · [逐帧核对](./experiments/evidence.md) | 查相机、模型、限幅、夹爪命令、视频和终止标记 |
| 训练用哪些示范，如何选模型 | [数据划分](./control/dataset.md) · [ACT 训练](./control/act.md) | 核对数据，重建采样，恢复训练，加载入选权重 |
| 两项改进各自有什么作用 | [干预实现](./experiments/improvement.md) · [五组协议](./experiments/protocol.md) | 区分措辞、光照和动作前缀，核对同初态对照 |
| 已有记录能支持哪些结论 | [单任务复算示例](./experiments/sample.md) · [SwanLab 指标](../deployment/tracking.md) | 读懂分母，区分训练损失、累计进度与最终评测 |
| 我准备改代码 | [架构和 API](./control/architecture.md) · [配置生效顺序](./control/configuration.md#overrides) | 从用户命令定位函数，找到对应配置与测试 |
| 方法和数据从哪里来 | [论文对照](./experiments/reading.md) · [研究依据与版本](./experiments/references.md) | 区分上游方法与项目实现，查模型、仿真和数据修订 |

## 选择起点

- **手边没有 GPU**。完成[本地样本验证](./usage/quickstart.md#offline)。用两份真实回放核对动作、视频和成功步号，再用[单个基准包](./experiments/protocol.md#独立复算)计算控制频率。
- **准备在新机器上运行**。从[部署指南](../deployment/index.md)确认平台，按[配置与路径](./control/configuration.md)检查有效目录。准备好资源后，选择下方的分步流程，或使用[自动执行](./usage/reproduction.md#start)。
- **接手已经跑到一半的实验**。先查[原来的提交、设备和批次](./usage/reproduction.md#resume)。有 `act_…` 训练目录就按[训练索引](./control/act.md#run-id)找步号，有 `benchmark_…` 或 `controlled_…` 目录就按[回合包](./usage/reproduction.md#inspect)核查缺项。
- **准备修改代码**。从[一条命令的调用链](./control/architecture.md#walk)定位函数，查[公开 Python 接口](./control/architecture.md#api)、[观测与动作的定义](./control/policy.md)以及[回归测试](./control/architecture.md#tests)。

## 分步运行时，每一步看什么

以下命令从仓库根目录执行，已激活项目环境。`ACT_RUN` 需要替换成训练输出的完整目录名。表中列出各阶段的关键命令，点第一列可以查看前置步骤、参数和异常处理。首次调试先做第 1 步，批量执行会占用 GPU。

| 步骤 | 关键命令 | 进入下一步前检查 |
| --- | --- | --- |
| 1. [跑一条 SmolVLA 轨迹](./control/baseline.md#eval) | `python main.py baseline eval` | 从 `run_id` 找到两路画面、逐步动作与终止原因。进程结束后单独检查任务是否成功 |
| 2. [建立四套件基准](./control/baseline.md#batch) | `python main.py baseline run` | 按清单核对 1,200 个回合，按套件与种子汇总。预留初态 0 单独保留 |
| 3. [准备专家示范](./control/dataset.md#prepare) | `python main.py act data prepare` 再运行 `python main.py act data check` | 核对 165 条轨迹与 26,944 帧，训练和验证轨迹互斥，摘要匹配 |
| 4. [训练 ACT](./control/act.md#train) | `python main.py act train` | 在 [SwanLab](../deployment/tracking.md) 或本机索引核对 8,000 次更新和 4 次验证，保存 `run` |
| 5. [验证选中权重](./control/act.md#check) | `python main.py act check ACT_RUN` | 检查入选步号与权重摘要。用 `act curve` 回放四份候选，共 16 个开发回合 |
| 6. [联调五组策略](./experiments/protocol.md#受控实验的复跑入口) | `python main.py ablate pilot ACT_RUN` | 确认开发初态 46 的 4 个配对块完整，每块 3 个条件 × 5 组策略 |
| 7. [完成受控实验](./experiments/protocol.md#五组对照) | `python main.py ablate run ACT_RUN` | 900 个正式回合构成 60 个配对块。按[统计口径](./experiments/protocol.md#统计口径)核对每个分母 |

只研究 ACT 时，可以从准备示范开始。希望自动跑完整流程，使用 `python main.py reproduce --plan` 先看预算，再按[阶段说明](./usage/reproduction.md#start)选终点。查各命令支持哪些参数，见[命令速查](./usage/commands.md)。

## 为什么用这组模型和任务

| 选择 | 能检验什么 | 解释限制 |
| --- | --- | --- |
| LIBERO Spatial、Object、Goal、Long | 观察空间关系、物体、目标和长序列任务间的变化 | 仿真成绩不能直接外推真机 |
| LeRobot、MuJoCo 和冻结的 `lerobot/smolvla_libero` | 沿用公开权重，固定观测处理和动作接口，比较推理阶段的变化 | 对照上游成绩时要同时核对任务、种子、渲染与控制频率 |
| 在四任务示范上训练的无语言 ACT | 只用两路图像和本体状态完成同一组任务 | 两个模型的架构与训练数据不同，分差不能全部归因于语言 |
| 固定初态下的五组策略 | 分开估计指令处理、动作调度和组合后的变化 | 受控实验每套件只选一个任务，不能代替完整四套件基准 |

进一步阅读[论文四维对照](./experiments/reading.md)和[文献、权重与软件来源](./experiments/references.md)。文中的 1,200 和 900 是默认计划规模。复用结果前先检查对应归档的实际完成数、清单签名和执行版本。
