# 运行与复现

## 换电脑继续开发

新检出带有代码、依赖锁、配置、两次独立回放、示范划分和一条真实基准记录。开发与离线复核无需账号。安装 Git 和 uv 后在仓库根目录运行以下命令。

```bash
uv sync --locked --inexact
uv run --no-sync pytest -q
uv run --no-sync python main.py baseline verify smolvla_libero_spatial_s42_20261214T153544449552Z smolvla_libero_spatial_s42_20261214T153657015265Z
uv run --no-sync pytest -q tests/test_reference.py
uv run --no-sync python main.py reproduce --plan
```

两次预实验都在第 77 步成功。随仓库的评测样本只含 1 个回合，测试会核对 `verified = 1` 和 `total = 1200`，并检查缺少回合时拒绝输出总体成绩。最后一条命令根据当前检出的版本计算计划。计划中的回合数与已经完成的数量分别核对。

## 哪些文件需要带走

| 目标 | 随 Git 提供 | 还需准备 |
| --- | --- | --- |
| 开发、测试、查看协议 | 代码、依赖锁、默认配置、参考记录与校验值 | 重新创建本机虚拟环境 |
| 重新训练 | 固定模型修订、数据划分和训练配置 | 在 [GPU 环境](../deployment/local-gpu.md)运行 `download` 获取外部资产 |
| 复算整批评测或续跑 | 读取和校验程序 | 复制对应 `studies/<编号>/`，保留原名、清单、所有回合包和异常记录 |
| 恢复 ACT 训练 | 训练协议与数据来源 | 复制完整 `training/act_<摘要>/`，含计划、索引、状态、候选权重和已有结果 |
| 保留已生成的图与实验日志 | 经核验选入 Git 的参考文件 | 备份 `outputs/figures/`、`outputs/runs/tracking/`、`outputs/runs/diagnostics/`、`configs/snapshots/` 与外部日志 |

单回合记录位于 `outputs/runs/<运行编号>/`。批量实验从 `archive_dir` 读取，默认为 `outputs/runs`。外置归档时请检查实际数据盘中的目录。本地同名目录可能只有清单。SwanLab 记录数值曲线，恢复所需的优化器、随机数状态、逐步动作和回放均依赖原始文件。

### 在另一块磁盘上读取

在 `configs/platform.yaml` 选择平台即会使用[对应默认目录](../deployment/index.md)。只有需要自定义磁盘位置时，才创建不提交的 `configs/paths.local.yaml`。只填需要覆盖的项，目录相对于仓库根目录，支持绝对路径和空格。以下示例让不同检出共享已有的只读归档与解码数据。

```yaml
archive_dir: "../shared experiments/runs"
dataset_dir: "../shared experiments/dataset"
```

`archive_dir` 指向含 `training` 与 `studies` 的目录，在 local 下默认跟随 `runs_dir`。训练示范由 `dataset_dir` 指定，默认 `data/libero/`。如果已有旧版示范，直接指向原来的示范目录，再执行 `python main.py data check` 核对[示范划分](./dataset.md)。新机器没有示范时执行 `python main.py data prepare`。不要复制虚拟环境或把密钥放入路径文件。

### 目录如何生效

`configs/paths.yaml` 提供默认值，`configs/paths.local.yaml` 只写本机差异。进程环境变量 `VLA_ARCHIVE_DIR` 等可以覆盖同名字段。引用会跟随上级目录移动，例如改动 `output_dir` 后，默认的 `runs_dir`、`figures_dir` 也会移动。只覆盖 `archive_dir` 时，单回合与批量记录会放在不同位置。

| 目录 | 保存内容 | 中断后的作用 |
| --- | --- | --- |
| `runs_dir/<运行编号>/` | 单回合首尾图、回放、逐步动作与结果 | 独立检查单回合 |
| `archive_dir/studies/<评测编号>/` | `plan.json`、每个已完成回合的 ZIP 与单独的错误记录 | 校验后跳过已完成的回合，未完成的回合从初态重跑 |
| `archive_dir/training/act_…/` | 计划、`step_*.json`、`state_*.pt` 和候选权重 | 以最后一份完整索引为准，恢复优化器、模型、随机数和步号 |
| `dataset_dir`、`libero_dir` | 训练示范和仿真器配置 | 按版本准备，不能替代回合包或训练断点 |

例如第 3,450 步中断且最后一份有效状态为 3,000 步，恢复后第一次更新是第 3,001 步。评测的超时是有效失败，不会在恢复时重新抽取。旧提交按原有文件格式读取数据。

### 恢复已有进度

1. 只读分析可以使用原始归档的副本。继续写入前停止旧进程，确认同步完毕，保留原件。核对 `plan.json` 中的提交、权重、数据与配置，使用原提交对应的命令。新提交会生成不同的运行编号。
2. 完整复跑逐阶段核验已有回合。只读检查见[独立复算](./protocol.md#独立复算)。异常尝试和超时分别统计。
3. 在相同实验条件下重新执行原来的 `baseline run` 或 `ablate run ACT_RUN`，逐包校验并跳过完成项。ACT 用 `act resume` 恢复最后一份完整状态。仅有推理用的 `.safetensors` 无法恢复训练。已结束的训练用 `act check ACT_RUN` 核对验证选模和权重。
4. 使用冻结提交启动的批次按 [AutoDL](../deployment/local-gpu.md#reproduce) 或 [Colab](../deployment/colab.md#reproduce) 的版本说明恢复。同一批次只允许一个写入进程，既有正式实验固定在同一设备。换卡后独立建档，避免把不同设备的画面摘要和延迟混入同一统计。

## 从头执行

激活准备好的训练环境，使用干净的完整 Git 检出。本机可保留未暂存的 `configs/platform.yaml` 平台选择。以下命令分别只查看预算、执行到基准结束、验证已有阶段并继续后续步骤。

```bash
python main.py reproduce --plan
python main.py reproduce --through benchmark
python main.py reproduce
```

依次执行 1,200 个基准回合、8,000 步 ACT 训练、16 个检查点回放、60 个联调回合和 900 个正式对照回合。训练先在 1,000 步保存状态，再从独立进程恢复。逐步运行见[实验协议](./protocol.md)与[训练说明](./act.md)。

## 旧入口迁移

`download --training` 包含原来的 GPU 资源自检。训练自动记录指标，`reproduce` 会核验每个阶段。分析与集成仅使用 `src.vla_manipulation.api` 的 Python 函数。

| 用途 | 接口 |
| --- | --- |
| 单独读取评测记录 | [audit](./protocol.md#独立复算) |
| 指令与调度诊断 | [check_language、check_schedule](./improvement.md) |
| 补传已完成的指标 | [track](../deployment/tracking.md#从归档复算) |
| 推理包复测与标准流服务 | [smoke、serve](./policy.md#推理包与最小验证) |
| 对已有归档绘图、选取回放 | `figures(root, study)`、`media(source)` |
