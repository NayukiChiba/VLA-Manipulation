# 实验输出

想看一次抓取，打开[示例回放](runs/smolvla_libero_spatial_s42_20261214T153544449552Z/episode.mp4)。想看完整评测，去 [GitHub Releases](https://github.com/NayukiChiba/VLA-Manipulation/releases)。要接着训练，先找到原机器上的 `archive_dir`，保留整个训练目录。

## 目录速查

以下是本地默认布局。各目录会随对应步骤生成，刚克隆时只有说明和少量测试样本。

```text
outputs/
├── runs/
│   ├── smolvla_…/、smoke_…/  单次运行，按运行编号查找
│   ├── eval/                 批量评测的计划、逐回合 ZIP 和异常记录
│   ├── training/             ACT 训练状态、候选权重和选模结果
│   ├── benchmarks/           ACT 数据加载测速
│   ├── audits/               批次核验摘要
│   ├── diagnostics/          指令、动作调度和环境检查
│   ├── swanlab/              指标、同步进度和上传回执
│   ├── logs/                 手动备份的终端日志
│   ├── reference/            随 Git 分发的测试样本
│   ├── model/                按 README 示例用 act save 导出的模型
│   └── worktrees/            指定历史版本复跑时使用的 Git 工作树
└── figures/                  分析生成的图表、数据表和对比视频
```

找 SmolVLA 基准成绩看 `eval/benchmark_…/`，找五组对照看 `eval/controlled_…/`。两者都按回合记录任务成败。`benchmarks/` 只比较训练时读数据的速度。训练示范在项目的 `data/libero/`，不会复制到每个运行目录。

## 为什么刚克隆就有文件

Git 随代码保存 14 个匿名样本文件，共约 0.89 MiB。它们让没有 GPU 的电脑也能用真实记录运行回归测试。自己启动的新回合默认由 Git 忽略。

| 路径 | 内容 | 用途 |
| --- | --- | --- |
| [runs/reference/](runs/reference/README.md) | 模型配置、示范划分、语言和动作调度样本、说明与校验清单 | 核对版本和数据划分。`dataset.json` 只列示范编号与统计量，训练图像由 `act data prepare` 准备 |
| [runs/reference/benchmark_b6ca1929ef97b1f5/](runs/reference/benchmark_b6ca1929ef97b1f5/) | 1,200 个回合的计划和其中 1 个真实回合的 ZIP | 测试回合解包、摘要校验和未完成批次的处理。这里能验证 1 条，不能据此计算完整成功率 |
| [第一次](runs/smolvla_libero_spatial_s42_20261214T153544449552Z/) 和 [第二次](runs/smolvla_libero_spatial_s42_20261214T153657015265Z/) T4 回放 | 每次保留 `result.json`、`steps.jsonl`、`episode.mp4` | 对比同一初态的两次独立运行。两次均在第 77 步成功，不计入正式评测 |

在项目根目录运行以下测试。首次运行由 uv 安装依赖，无需下载模型和示范。

```bash
uv run --locked --inexact pytest -q tests/test_reference.py tests/test_parallel_rollouts.py
```

## 运行后去哪里找

| 想找什么 | 去哪里看 |
| --- | --- |
| 一次仿真 | `runs/smolvla_…/` 或 `runs/smoke_…/`。先看 `result.json`，逐步动作看 `steps.jsonl`，双相机回放看 `episode.mp4`。只做环境检查时可能仅有初始帧 |
| 一批评测 | 归档根下的 `eval/<批次>/`。计划是 `plan.json`，每个完成的回合对应一个 ZIP。前缀 `benchmark` 和 `controlled` 表示正式基准与配对评测，`curve` 和 `pilot` 表示开发回放 |
| ACT 权重与断点 | 归档根下的 `training/act_<编号>/`。`result.json` 指向入选的 `.safetensors`。恢复训练还需要原计划、`step_*.json` 和对应的 `state_*.pt` |
| 核验、测速和曲线 | `runs/audits/` 保存全流程核验结果，归档根下的 `benchmarks/` 保存数据加载测速，`runs/swanlab/` 保存 SwanLab 指标与上传回执。在线曲线见 [SwanLab](https://swanlab.cn/@NayukiChiba/VLA-Manipulation) |
| 分析图表和视频 | 用完整归档调用[分析接口](https://nayukichiba.github.io/VLA-Manipulation/project/control/architecture.html#artifacts)后生成 `figures/<批次>/` 和 `figures/media/<批次>/` |

默认本地配置的归档根是 `outputs/runs/`。AutoDL 和 Colab 将批量归档写到独立的持久化目录。在已安装依赖的工程根目录查看实际位置。

```bash
python -c "from configs import paths; print(paths.runs_dir, paths.archive_dir, sep='\n')"
```

## 不同平台怎样共用目录

本地、AutoDL 和 Colab 使用相同的批次名称和目录层次。平台只决定存放位置。比如把服务器上的配对评测拷到普通电脑时，按相对路径把 `archive_dir/eval/controlled_<摘要>/` 放到 `outputs/runs/eval/controlled_<摘要>/`，无需再套一层平台、日期或 `archive/`。先检查同名批次的计划摘要，避免覆盖另一份实验。

| 从运行机器带回的内容 | 本机默认位置 |
| --- | --- |
| 批次、训练状态、测速记录 | `outputs/runs/eval/`、`outputs/runs/training/`、`outputs/runs/benchmarks/` |
| 单回合、核验与指令检查 | `outputs/runs/<run_id>/`、`outputs/runs/audits/`、`outputs/runs/diagnostics/instructions/` |
| 配置快照 | `configs/snapshots/<run_id>/` |
| 手动备份的终端日志和指标同步进度 | `outputs/runs/logs/` 和 `outputs/runs/swanlab/sync/`。只有执行备份或同步时才有 |

早期安装日志保存在 `runs/diagnostics/setup/`，首帧与回放备份保存在 `runs/diagnostics/baseline/`。这些手动备份及本机私有交付目录由 Git 忽略。

## 换机时要带走什么

- **继续开发**　克隆工程即可，以上小样本已经随代码提供。
- **加载模型或复核结果**　从 Release 下载 `vla-act-v1.zip` 或 `vla-reproduction-v1.zip`，用同名 `.sha256` 校验。上游模型、示范与仿真资产由 `download` 从原站获取，固定来源见 [项目来源与许可](../README.md#第三方来源与许可)。
- **继续训练或补跑评测**　备份整个 `archive_dir`、配置快照与执行版本。先按[迁移与恢复说明](https://nayukichiba.github.io/VLA-Manipulation/project/usage/reproduction.html#move)核验副本，确认断点和回合包齐全后再清理原机。Release 的推理权重和 SwanLab 曲线都无法恢复优化器状态。
