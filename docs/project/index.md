# 复现路线与选型

在 LIBERO Spatial 的第一个任务中，桌上有几只黑碗。目标是**把盘子与小瓷碗之间的那只黑碗放到盘子上**。先看[双视角回放](./quickstart.md#offline)，再读原句和 [`controlled.yaml`](https://github.com/NayukiChiba/VLA-Manipulation/blob/main/configs/controlled.yaml) 中的第一条改写。

| 条件 | 送给原始 SmolVLA 的文本 |
| --- | --- |
| 原句 | pick up the black bowl between the plate and the ramekin and place it on the plate |
| 改写 | Set the black bowl between the dish and the ramekin on the plate. |

固定同一初态，换个说法后是否还抓同一个碗？如果找对了碗，夹爪却在靠近时错过目标，更快重新观察是否有用？[指令处理与动作调度](./improvement.md)分别检验这两个假设。仓库里的两次示例使用相同原句，用于检查重复性。要判断改写效果，需要读[成对的正式回合](./protocol.md#三类条件)。

## 选择起点

- **手边没有 GPU**。完成[第一次运行的前 3 步](./quickstart.md)。用两份真实回放核对动作、视频和成功步号，再用[单个基准包](./protocol.md#独立复算)计算控制频率。
- **准备在新机器上运行**。从[部署指南](../deployment/index.md)确认平台，按[配置与路径](./configuration.md)检查有效目录。准备好资源后，选择下方的分步流程，或使用[自动执行](./reproduction.md#start)。
- **接手已经跑到一半的实验**。先查[原来的提交、设备和批次](./reproduction.md#resume)。有 `act_…` 训练目录就按[训练索引](./act.md#run-id)找步号，有 `benchmark_…` 或 `controlled_…` 目录就按[回合包](./reproduction.md#inspect)核查缺项。
- **准备修改代码**。从[一条命令的调用链](./architecture.md#walk)定位函数，查[公开 Python 接口](./architecture.md#api)、[观测与动作的定义](./policy.md)以及[回归测试](./architecture.md#tests)。

## 分步运行时，每一步看什么

以下命令从仓库根目录执行，已激活项目环境。`ACT_RUN` 需要替换成训练输出的完整目录名。表中列出各阶段的关键命令，点第一列可以查看前置步骤、参数和异常处理。首次调试先做第 1 步，批量执行会占用 GPU。

| 步骤 | 关键命令 | 进入下一步前检查 |
| --- | --- | --- |
| 1. [跑一条 SmolVLA 轨迹](./baseline.md#eval) | `python main.py baseline eval` | 从 `run_id` 找到两路画面、逐步动作与终止原因。进程结束后单独检查任务是否成功 |
| 2. [建立四套件基准](./baseline.md#batch) | `python main.py baseline run` | 按清单核对 1,200 个回合，按套件与种子汇总。预留初态 0 单独保留 |
| 3. [准备专家示范](./dataset.md#prepare) | `python main.py act data prepare` 再运行 `python main.py act data check` | 核对 165 条轨迹与 26,944 帧，训练和验证轨迹互斥，摘要匹配 |
| 4. [训练 ACT](./act.md#train) | `python main.py act train` | 在 [SwanLab](../deployment/tracking.md) 或本机索引核对 8,000 次更新和 4 次验证，保存 `run` |
| 5. [验证选中权重](./act.md#check) | `python main.py act check ACT_RUN` | 检查入选步号与权重摘要。用 `act curve` 回放四份候选，共 16 个开发回合 |
| 6. [联调五组策略](./protocol.md#受控实验的复跑入口) | `python main.py ablate pilot ACT_RUN` | 确认开发初态 46 的 4 个配对块完整，每块 3 个条件 × 5 组策略 |
| 7. [完成受控实验](./protocol.md#五组对照) | `python main.py ablate run ACT_RUN` | 900 个正式回合构成 60 个配对块。按[统计口径](./protocol.md#统计口径)核对每个分母 |

只研究 ACT 时，可以从准备示范开始。希望自动跑完整流程，使用 `python main.py reproduce --plan` 先看预算，再按[阶段说明](./reproduction.md#start)选终点。查各命令支持哪些参数，见[命令速查](./commands.md)。

## 为什么用这组模型和任务

| 选择 | 能检验什么 | 解释限制 |
| --- | --- | --- |
| LIBERO Spatial、Object、Goal、Long | 观察空间关系、物体、目标和长序列任务间的变化 | 仿真成绩不能直接外推真机 |
| LeRobot、MuJoCo 和冻结的 `lerobot/smolvla_libero` | 沿用公开权重，固定观测处理和动作接口，比较推理阶段的变化 | 对照上游成绩时要同时核对任务、种子、渲染与控制频率 |
| 在四任务示范上训练的无语言 ACT | 只用两路图像和本体状态完成同一组任务 | 两个模型的架构与训练数据不同，分差不能全部归因于语言 |
| 固定初态下的五组策略 | 分开估计指令处理、动作调度和组合后的变化 | 受控实验每套件只选一个任务，不能代替完整四套件基准 |

进一步阅读[论文四维对照](./reading.md)和[文献、权重与软件来源](./references.md)。文中的 1,200 和 900 是默认计划规模。复用结果前先检查对应归档的实际完成数、清单签名和执行版本。
