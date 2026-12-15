# 桌面抓取与闭环控制

桌上有两只黑碗。机械臂把其中一只放到盘子上，环境却一直没有报告成功。它可能拿错了碗，也可能只是把目标碗搭在盘沿上。要区分这两种情况，先弄清**语言指定了什么、策略能看到什么、环境怎样判分**。

## 从一句话得到一个可检查的目标 {#goal}

[第一次运行](../usage/quickstart.md#offline)里的 LIBERO Spatial 任务 0 使用这条指令。

> pick up the black bowl between the plate and the ramekin and place it on the plate

前半句里的 `between the plate and the ramekin` 用于定位**初始场景**中的目标碗。后半句里的 `on the plate` 指定**操作结束**时应当满足的关系。碗被拿起来之后，仍然要跟踪同一只碗。

[LIBERO](../experiments/references.md) 用 BDDL 文件描述场景和目标。在 `hf-libero 0.1.6` 随附的 `bddl_files/libero_spatial/pick_up_the_black_bowl_between_the_plate_and_the_ramekin_and_place_it_on_the_plate.bddl` 中，可以读到以下对象和关系。

| 任务定义 | 对操作的含义 |
| --- | --- |
| `akita_black_bowl_1` 初始位于 `main_table_between_plate_ramekin_region` | 这是要移动的目标碗 |
| `akita_black_bowl_2` 初始位于 `main_table_next_to_ramekin_region` | 这是另一只外观相近的碗。拿它完成相同动作仍无法满足目标 |
| `(On akita_black_bowl_1 plate_1)` | 环境逐步判断第一只碗和盘子是否满足指定关系 |

在这一个任务中，`On` 调用盘子对象的 `check_ontop`。它同时检查三件事。碗的物体坐标原点高度至少等于盘子原点高度，两物体有接触，并且两个原点投影到水平面后的距离**严格小于 0.03 m**。源码在该依赖的 `libero/libero/envs/predicates/base_predicates.py` 和 `object_states/base_object_states.py`。

假设目标碗高度和接触均符合条件。若水平偏移为 12 mm、16 mm，距离是 `√(12² + 16²) = 20 mm`，满足要求。改成 18 mm、24 mm，距离恰为 30 mm，边界点不通过。碗若悬在盘子正上方，即使水平距离为零，接触条件仍不成立。这是本任务的物体关系判据，打开抽屉等其他任务有自己的目标定义。

这个目标只检查当前的放置关系。它没有单列“先夹紧”“已松开”或“连续稳定若干步”的条件。解读录像时，任务成功和抓取过程是否平稳应分开记录。

## 策略如何根据有限观测做决定 {#observation}

仿真器维护机器人关节、物体位姿、速度和接触。策略只能从两路画面和本体状态推断碗在哪里、夹爪是否对准、碗是否随夹爪移动。遮挡或相似外观会让同一张图存在多种解释。这是一个部分可观测的控制问题。

| 信息 | 谁能使用 | 在抓取中的作用 |
| --- | --- | --- |
| 外部与腕部 RGB 图像，各 256 × 256 | 两种策略 | 外部视角提供桌面布局，腕部视角提供接近时的局部关系 |
| 8 维本体状态 | 两种策略 | 末端位置 3 维、轴角 3 维、两指关节位置 2 维，分别用米、弧度和米表示 |
| 本回合生效的英语指令 | SmolVLA | 把空间关系、目标物体和放置位置与图像对应起来 |
| 物体编号、目标谓词、接触真值 | 环境与判分逻辑 | 评测器通过 `info["is_success"]` 取得布尔结果。这些真值不进入策略 |

[指令处理](../experiments/improvement.md#假设一-先确认物体与空间关系)发生在回合开始时。环境任务始终由场景定义。受控实验中的改写只改变策略收到的文字。回合记录中的 `task` 是环境原句，`language.input` 是当前工况的表述，`language.instruction` 是实际送入策略的文本。ACT 的最后一项为 `null`。

如果把同一画面的两只碗分别指定为目标，视觉和本体状态可以完全相同。SmolVLA 还能用文本区分两次请求。无语言 ACT 只能根据画面和示范中学到的规律选择动作。它在熟悉布局中成功，可能说明布局已经提供足够的线索。两个模型的规模和训练数据也不同，因此要隔离措辞的影响，应在同一个冻结模型上比较[同初态的原句与改写](../experiments/protocol.md#三类条件)。

## 两个模型分别学什么 {#objectives}

两者都预测连续动作序列。这里用 `A` 表示按各自训练统计标准化后的专家动作块。训练时可以从示范读到未来动作，闭环推理时只提供当前观测和该模型允许的语言输入。

### SmolVLA 从噪声生成动作块

[SmolVLA](https://arxiv.org/abs/2506.01844) 的视觉语言模型编码图像、指令和状态，动作专家通过流匹配学习生成连续动作。下面按 LeRobot 0.7.1 的 `policies/smolvla/modeling_smolvla.py` 与 `policies/common/flow_matching.py` 说明上游目标。**本项目加载冻结权重，只执行推理。**

令 `ε` 为采样噪声，`τ` 为从 0 到 1 的插值参数，`c` 为观测和语言形成的上下文。LeRobot 采用噪声位于 `τ = 1` 的约定。

```text
带噪动作 X(τ) = (1 − τ) × A + τ × ε
目标速度 U    = ε − A
训练目标      = 对有效元素求 (vθ(X(τ), τ, c) − U)² 的均值
```

这里的速度描述动作数组沿插值路径的变化，单位与机械臂末端的运动速度不同。推理从 `X(1) = ε` 出发，按[冻结配置](./policy.md#预测与执行)做 10 次欧拉更新，每次把 `τ` 减少 0.1。

举一个单元素算例。设专家值为 0.2，噪声为 1.2，目标速度为 1。假设模型在整条路径上都能准确预测这个速度，第一次更新得到 `1.2 − 0.1 × 1 = 1.1`，十次后回到 0.2。实际推理会在每个新位置重新预测速度，整块动作一起更新。**这十次更新期间仿真时间保持不变。**

### ACT 从示范学习状态到动作的映射

[ACT](https://arxiv.org/abs/2304.13705) 用条件变分自编码器学习示范中的动作差异。训练时，编码器根据本体状态和有效示范动作估计潜变量分布，解码器结合采样的潜变量、相机特征和状态预测动作块。验证及闭环推理时潜变量取零。四个训练任务共用一套参数。

```text
动作误差 L1 = 未填充位置的绝对误差之和 ÷ 有效动作元素数
训练损失    = L1 + 10 × KL(潜变量分布 ‖ 标准正态分布)
```

例如，一个批次只有两个示范窗口，分别保留 50 和 4 个有效动作，每个动作有 7 维。有效分母是 `(50 + 4) × 7 = 378`。若绝对误差之和为 37.8，KL 项为 0.02，则动作误差为 0.1，训练损失为 0.3。填充出的 46 步没有贡献误差，也没有放大分母。这里使用假设值说明计算，默认批量大小为 16。

[选模](./act.md#选择规则)使用固定留出集上的动作误差。即便误差很小，少数关键步的夹爪时机偏差也可能导致抓空。随后机械臂会进入示范中很少出现的状态，下一块动作面临新的输入。只有把预测真的交给环境执行，才能观察这种偏差是否会累积。

## 一个控制步怎样推进 {#step}

从 [LIBERO 适配器](https://github.com/NayukiChiba/VLA-Manipulation/blob/main/src/vla_manipulation/infrastructure/simulation/libero.py) 到 [回合循环](https://github.com/NayukiChiba/VLA-Manipulation/blob/main/src/vla_manipulation/application/use_cases/evaluation/episode.py)，每次重置与执行遵循以下顺序。

1. **重置。** 选定套件、任务、初态和种子。LeRobot 在重置时执行 10 次空动作，让物体稳定。取稳定后的两路图像与本体状态作为初始观测。等待步不计入策略步数。
2. **产生一段计划。** 两种模型都预测 50 个七维动作，默认保留前 10 个。启用[动作调度](../experiments/improvement.md#阈值与边界)时，根据平移幅度和夹爪符号选择其中的 3 至 10 步。
3. **发送一步。** 取下一个解归一化动作 `raw`。检查七个分量均有限，再逐维限制到 `[−1, 1]`。环境接收限幅后的 `action`。当步有多个分量越界时，`clipped_steps` 只增加 1。
4. **推进物理状态。** 相对位姿控制器根据当前状态设置末端目标，底层控制器在物理子步中更新驱动。MuJoCo 求解运动与接触，环境返回新观测和结束标志。
5. **判断是否继续。** 每一步都记录新观测中的状态并检查目标。一旦结束，丢弃全部剩余动作。尚未结束且当前执行段耗尽时，用最新观测返回第 2 步。

例如，假设 `raw = [1.2, −0.4, 0, 0, 0, 0.3, −1.1]`，则 `action = [1, −0.4, 0, 0, 0, 0.3, −1]`。按默认 `OSC_POSE` 的[控制量缩放](./policy.md#七维动作怎样进入控制器)，平移目标增量是 `[50, −20, 0] mm`，轴角增量是 `[0, 0, 0.15] rad`，夹爪收到张开命令。正值表示闭合。实际末端位移取决于当前运动和物体接触，要从下一帧状态读取。

这段循环里有两层反馈。底层控制器在每个控制步内依据机械臂当前状态调整驱动。上层模型在一段动作执行完后，才根据新图像和状态重新规划。因此，日志中每一步都有新观测，模型仍可能接连执行几步基于较早画面的动作。

## 为什么 20 Hz 控制和每秒两次预测可以共存 {#clocks}

默认设置来自 `configs/evaluation.yaml`、`configs/study.yaml`、`configs/schedule.yaml` 和 robosuite 1.4.0 的 `macros.SIMULATION_TIMESTEP`。下表前三行都按仿真时间换算。

| 时间尺度 | 默认取值 | 对抓取的含义 |
| --- | --- | --- |
| MuJoCo 物理步 | 2 ms | 计算驱动、碰撞和接触响应 |
| LIBERO 控制步 | `1 / 20 = 50 ms` | 每次向环境提交一个七维动作，内部推进 `50 / 2 = 25` 个物理步 |
| 视觉策略更新 | 默认 `10 × 50 = 500 ms` | 连续执行完整前缀时，每秒重新预测 2 次。若每次都只执行 3 步，则间隔为 150 ms |
| 墙钟时间 | 由设备与负载决定 | 实际等待包括模型推理、仿真、图像处理和逐步记录。批量回合还将一次指令检索耗时计入控制循环 |

一次预测覆盖 `50 / 20 = 2.5` 秒的动作，但默认只执行前 0.5 秒。假设物体在执行第 2 步之后滑动，固定前缀要到第 10 步之后才用最新画面，期间仍有 8 步，即 0.40 秒。若同一块的调度规则选择只执行 3 步，则等待缩短到 1 步，即 0.05 秒。调度器只检查预测动作，它无法直接感知物体滑动。

以 Spatial 任务的 280 步上限为例，走满时共推进 14 秒仿真时间，对应 7,000 个物理步。固定 10 步执行段需要 28 次模型调用。若每块都在 3 步后重规划，则需 `⌈280 / 3⌉ = 94` 次，最后一块只执行 1 步。更新更勤会增加推理开销。实际吞吐量用[总控制步数除以控制循环墙钟秒数](../experiments/protocol.md#统计口径)衡量。

## 在开发机上验证反馈时机 {#example}

用一个一维算例复现上述延迟。假设夹爪从 0 mm 出发，每步最多向目标移动 5 mm。目标起初在 40 mm，第 2 步后滑到 5 mm。限时 6 步，位置对齐就结束。这个例子用项目的 `run_episode` 和 `adapt`，用整数位置代替物理仿真，用简单的直线动作代替模型预测。它只检查回合控制逻辑，不能作为策略成绩。

从仓库根目录进入[轻量环境](../usage/quickstart.md#offline)，在 Python 中执行下例。无需 GPU、模型权重或联网。

```python
from configs import schedule_config
from src.vla_manipulation.application.use_cases.evaluation.episode import run_episode
from src.vla_manipulation.application.use_cases.policy.control import adapt


def trial(adaptive):
    seen, positions, decisions = [], [], []

    def predict(obs):
        x, target = obs["x"], obs["target"]
        seen.append((x, target))
        direction = 0.1 if target > x else -0.1
        moving = abs(target - x) // 5
        return [[direction if i < moving else 0.0] + [0.0] * 6 for i in range(10)]

    def advance(action):
        step = len(positions) + 1
        x = positions[-1] if positions else 0
        x += round(50 * action[0])
        target = 40 if step < 2 else 5
        return {"x": x, "target": target}, x == target, False, False

    infer = adapt(predict, schedule_config, decisions) if adaptive else predict
    result = run_episode(
        {"x": 0, "target": 40},
        max_steps=6,
        predict=infer,
        advance=advance,
        record=lambda obs, row: positions.append(obs["x"]),
    )
    return seen, positions, result["reason"]


print(trial(False))
print(trial(True))
```

```text
([(0, 40)], [5, 10, 15, 20, 25, 30], 'timeout')
([(0, 40), (15, 5)], [5, 10, 15, 10, 5], 'success')
```

第一列是模型每次决策看到的 `(夹爪位置, 目标位置)`，第二列是每一步结束后的夹爪位置，单位均为毫米。两次执行的前三步完全一致。由于前三个动作平移幅度均为 0.1，低于默认阈值 0.12，开启调度时连续三步触发 `slow`。第二次预测看到了 `(15, 5)`，随即反向，在第 5 步到达目标。固定执行段在 6 步预算内只调用过一次预测。

可以把 `max_steps` 改为 5。自适应组恰好在预算的最后一步对齐，返回值仍为 `success`。把预算改成 4，两组都会返回 `timeout`。

## 终止判据与排查顺序 {#diagnosis}

[结束判定](https://github.com/NayukiChiba/VLA-Manipulation/blob/main/src/vla_manipulation/domain/policy/episode.py)按下表从上到下取第一项。环境返回的数值奖励不参与此处的比较。

| 本步结果 | `reason` | 如何计入实验 |
| --- | --- | --- |
| `is_success` 为真，包括同时到达上限 | `success` | 成功回合，计入成功步数统计 |
| 未成功且环境报告终止 | `terminated` | 有效失败回合 |
| 未成功、未终止，环境截断或用完预算 | `timeout` | 有效失败回合。Spatial、Object 各 280 步，Goal 300 步，Long 520 步 |
| 以上都未发生 | `null` | 继续执行 |

空动作块、非有限动作、错误维度或渲染失败会抛出异常。批量流程单独记录异常并停止。该项缺失时先按[恢复步骤](../usage/reproduction.md#resume)处理，不能把这次尝试补成一个超时失败。

排查时先确定回合编号、初态和首帧，再沿着第一次偏差的位置往后看。

| 看到的现象 | 先查哪项 | 还能得出什么结论 |
| --- | --- | --- |
| 一开始就朝另一只碗移动 | 对照环境原句、`language.input`、`language.instruction` 和外部相机 | 若文本被替换，核对目标与空间关系是否保留。文本未变时，还要检查视觉定位与策略输出 |
| 夹爪到达碗边却抓空 | 看腕部画面、动作第七维的符号和两指实际位置，定位前后两次 `chunk` 的边界 | 闭合命令只能说明控制器收到了请求。观察碗是否跟随抬升，才能判断是否完成抓取 |
| 碗看起来已经在盘中却超时 | 确认目标碗身份、终止原因和最后几步的画面 | 常规日志缺少物体间接触及完整物体坐标，仅凭录像无法精确复算 3 cm 判据 |
| 动作方向正确却进展很慢 | 检查实际位移、限幅分量、推理次数与 `loop_seconds` | 同一控制预算内动作推进不足，和模型生成一块动作花费过长，需要分别定位 |

可以先[核对两次相同指令的轨迹](./baseline.md#replay)，再从[真实回合的第 42 步](../experiments/evidence.md#gripper)回查策略作出闭合决定时看到的画面。想比较调度的净效果，使用[五组对照](../experiments/protocol.md#五组对照)中同一条件、同一初态的 `adaptive` 与 `smolvla` 两项。
