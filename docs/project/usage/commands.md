# 命令速查

首次完整复现只需在仓库根目录执行 `uv run --no-project main.py reproduce --setup`，见[快速开始](./quickstart.md)。分步操作先运行 `uv run --no-project main.py download` 并激活安装器打印的环境。本页列全 20 个可执行入口。要了解命令之间的依赖、怎样限制开销和如何确认已经完成多少项，见[批量实验命令](./batch-commands.md)。

## 按手头的任务跳转 {#map}

| 手头有什么 | 从哪一组开始 | 确认点 |
| --- | --- | --- |
| 刚克隆的仓库 | [安装环境](#download) | 看 `venv` 和 `archive`，确认所用平台 |
| 一张能渲染的 GPU | [SmolVLA 单回合](#baseline) | 看首帧、成功标志、独立回合编号 |
| 两段独立运行的记录 | [定位首个动作分歧](../control/baseline.md#verify) | 用 `verify` 读取已有轨迹 |
| 四任务示范或未完成训练 | [ACT 数据、训练与恢复](#act) | 区分数据完整性、更新步和权重摘要 |
| 一次已完成的 ACT 训练 | [五组对照](#ablate) | 区分候选回放、联调和正式样本 |
| 若干已有批次 | [按阶段补齐](#reproduce) · [核对进度](./batch-commands.md#audit) | 检查批次签名和剩余回合 |

## 先分清输入的编号 {#ids}

| 看到的值 | 从哪里取得 | 用在哪里 |
| --- | --- | --- |
| `smolvla_libero_spatial_s42_…Z` | `baseline eval` 最初的 `run_id=` | `baseline verify` 需要两个不同的完整编号，不传文件路径 |
| `benchmark_…`、`controlled_…` | 批量命令的 `study=` 行，或 `eval/` 下的目录名 | 定位 `plan.json` 与回合 ZIP，交给 [audit](../experiments/protocol.md#独立复算) 复算 |
| `act_…` | 训练输出的 `run` 字段或 [训练目录扫描](../control/act.md#run-id) | 下文用 `ACT_RUN` 表示。传入 `training/` 下包含 `act_` 和 16 位摘要前缀的完整目录名。`benchmarks/` 下的测速编号不能用于选模 |
| `wok73vax` 这样的短编号 | SwanLab 网页地址末段，在线训练还可看 `swanlab/online.id` | [云端查询](../../deployment/tracking.md#核对云端)，不能代替训练编号 |

每个表格的第一列都省略了 `python main.py`。同一行有多种示例时按需选一条。查看选项要在最后一级后加 `--help`。

```bash
python main.py --help
python main.py baseline --help
python main.py act data --help
python main.py act train --help
python main.py ablate run --help
```

不带命令或缺少必填参数会显示用法并以状态码 2 退出。入口捕获的配置、运行、文件和子进程错误以状态码 1 退出。进程成功只表示命令完成，单回合还要看 `reason`，批量还要看 `verified` 和完整统计。

## download　安装与准备 {#download}

| 命令 | 默认值、适用条件与影响 |
| --- | --- |
| `download` | 分组同步依赖。单卡主机通过检查且完整仿真组可用时继续下载模型、准备示范、试跑一个回合 |
| `download --dry-run` | 用 uv 预览依赖并检查主机条件，不启动仿真或初始化归档。裸解释器仍可能需要 uv 临时准备配置读取依赖 |
| `download --deps-only` | 尝试安装可用依赖，到资源准备前停止。可用于无 GPU 开发机 |
| `download --training` | 要求 GPU 和完整自检成功。不满足训练条件时返回失败，成功后仍须另行启动 ACT 训练 |

后三个选项互斥。只需要看代码或核对仓库样本，走[轻量环境](../../deployment/index.md#offline)。逐组失败后的处理见[安装器执行顺序](../../deployment/index.md#installer)。参数由 `launchers/args/runtime.py` 注册。

## baseline　SmolVLA {#baseline}

| 命令 | 前置条件 | 行为与输出 |
| --- | --- | --- |
| `baseline describe` | 本机已有固定快照和读取依赖 | 读取处理器、分词、统计量和文件摘要，不调用策略 |
| `baseline setup` | 仿真和场景资源 | 重置一次，保存首帧、初态、配置与摘要。不生成控制轨迹 |
| `baseline eval` | 在 setup 条件上增加模型及骨干 | 额外执行一个预留回合，记录逐步动作和 MP4。每次生成新编号 |
| `baseline verify FIRST SECOND` | `episodes_dir` 下两份独立的 eval 记录 | 比较首次轨迹差异、初态和视频，不执行推理 |
| `baseline plan` | 核心配置 | 打印默认 1,200 项计划，未读取完成进度 |
| `baseline dev` | CUDA、20 Hz、[通过工作区检查](./batch-commands.md#automatic) | 独立开发批次，每套任务 0、初态 46 共 4 项 |
| `baseline run` | 同上 | 正式四套件基准，共 1,200 项。相同版本和设置下可接续 |

- `setup` 与 `eval` 支持 `--device cuda` 和 `--device cpu`。省略时用 `model.yaml` 的 `device`，默认 `cuda`。显式选 CPU 仍需要仿真、资产与适配的渲染环境。普通开发机直接用 `verify`。
- `dev` 和 `run` 支持 `--limit N`，N 为正整数，默认无上限。[并行评测](../control/configuration.md#parallel)时所有进程共享额度，设为 1 最多新增一个回合。单回合的控制步上限由配置决定。
- 选项与位置参数见 `launchers/args/evaluation/baseline.py`。先看[第一个回合](../control/baseline.md)，再看[初态与种子分配](../experiments/protocol.md#初态怎样分配)。

## act　示范、训练与选模 {#act}

训练前用 `act data check` 核查示范，无需提供训练编号。训练后用 `act check ACT_RUN` 核验指定运行的选模记录和权重。

| 命令 | 前置条件 | 行为与输出 |
| --- | --- | --- |
| `act data prepare` | 数据依赖、上游文件、充足磁盘 | 按冻结划分下载并解码，在 `dataset_dir` 生成相机和数值数组、清单。已有数据先用 `act data check` |
| `act data check` | 已有完整解码目录 | 校验数组和划分，返回目录键、清单 SHA-256、轨迹数及帧数。缺少文件时不会下载 |
| `act benchmark` | 已校验的示范、空闲 CUDA 设备、训练依赖和视觉骨干权重 | 比较同步读取和多个 CPU 预取进程的实际训练吞吐，输出[建议进程数](../control/act.md#benchmark)。单独保存测速记录，正式训练另行启动 |
| `act train` | 数据通过训练摘要检查、CUDA 和训练依赖就绪 | 新建训练计划，默认跑到 8,000 步。已有相同计划时拒绝重复启动 |
| `act resume` | 已有同一计划与对应训练状态 | 继续至指定或默认终点。若尚无首个索引则从头开始 |
| `act check ACT_RUN` | 训练已完成，选择记录和权重存在 | 读取选模记录并校验权重字节摘要，不执行仿真 |
| `act curve ACT_RUN` | 四次验证对应的候选权重与仿真环境 | 每个候选各跑四个独立开发初态，默认共 16 项 |
| `act save ACT_RUN DIRECTORY` | 已选权重、示范清单、基座快照 | 在指定目录写入推理包并回读。使用空目录，避免和旧包冲突 |

`train` 与 `resume` 可加 `--until N`，N 为绝对更新步，须大于 0、不超过训练预算、对齐保存周期且不回退。下例第一段执行 1,000 步，第二段只增加 1,000 步，最后一段继续到总预算。用同一版本和设备分段执行，保持 `configs/act_loader.yaml` 的 `workers` 或对应的进程变量一致。

```bash
python main.py act data check
python main.py act train --until 1000
python main.py act resume --until 2000
python main.py act resume
```

`launchers/args/training/act.py` 注册 ACT 子命令，并调用同目录 `data.py` 的 `register` 挂载 `act data` 下的 `prepare` 和 `check`。核对[示范目录](../control/dataset.md#check)、[恢复索引](../control/act.md#resume)和[推理包包含的文件](../control/policy.md#推理包与最小验证)。`act save` 的目录参数是显式路径，相对路径基于命令工作目录。

## ablate　五组配对比较 {#ablate}

| 命令 | 前置条件 | 行为与输出 |
| --- | --- | --- |
| `ablate plan` | 核心配置 | 查看预登记的 900 项清单，尚未绑定实际训练权重 |
| `ablate pilot ACT_RUN` | 完整 ACT 归档、基座、检索模型和仿真环境 | 开发初态 46，四个任务各 15 项，共 60 项 |
| `ablate run ACT_RUN` | 与 pilot 相同，已确认开发回放可用 | 正式初态 31–45，60 个配对块，每块 15 项，共 900 项 |

`pilot` 和 `run` 都接受 `--limit N`，默认处理所有剩余项。参数声明在 `launchers/args/evaluation/ablation.py`。例如 `python main.py ablate pilot ACT_RUN --limit 15` 在空的开发归档中会新增第一个配对块。续跑时已经存在的项不会占用新增额度，因此不能用一次命令的完成数推断完整块数。

## reproduce　按顺序执行到指定阶段 {#reproduce}

| 命令 | 具体范围 |
| --- | --- |
| `reproduce --setup` | 先执行严格安装和 GPU 自检，成功后自动在目标环境中复现 |
| `reproduce --plan` | 读取提交与配置，打印签名和各阶段预算，不查实际进度 |
| `reproduce --through benchmark` | 补齐四套件并核对基准签名 |
| `reproduce --through training` | 在基准完成后准备或校验示范，训练、恢复并检查选模权重 |
| `reproduce --through curve` | 继续回放开发检查点 |
| `reproduce --through pilot` | 继续联调五组、三种条件 |
| `reproduce --through controlled` | 继续正式配对评测并核验，等同于默认终点 |
| `reproduce` | 从头依次检查所有阶段，补齐缺失工作 |

`--setup` 和 `--plan` 互斥，两者都可搭配 `--through`。每次执行从第一阶段开始检查，指定终点包含在内。若只想单独训练一个新 ACT，用 `act train`。完整流程的作用域、进程锁和存储恢复见[复跑指南](./reproduction.md)。

## 入口如何分派 {#dispatch}

[参数注册](https://github.com/NayukiChiba/VLA-Manipulation/tree/main/src/vla_manipulation/launchers/args)只定义选项和帮助，下面是将这些参数送到公开函数的完整源码。读代码时先找 `args.command`，再找 `args.step`。离线核验、成图和推理集成走 [Python 接口](../control/architecture.md)。

::: details 展开 launchers/cli.py

<<< ../../../src/vla_manipulation/launchers/cli.py

:::
