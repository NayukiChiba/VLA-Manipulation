# 实验输出

`outputs/` 保存本机生成的文件。Git 只跟踪这份说明。新克隆的工程没有历史运行，命令执行到相应步骤才会创建目录。

## 按任务查找

| 任务 | 默认位置 | 先看什么 |
| --- | --- | --- |
| 单次抓取、首帧检查、模型试跑 | `runs/episodes/<运行编号>/` | `initial.png` 看初态，`result.json` 看结果，`steps.jsonl` 和 `episode.mp4` 对照动作与画面。失败时看 `error.json` |
| 批量评测 | `runs/eval/<批次>/` | `plan.json` 列出任务，每个完成的回合保存一个 ZIP。执行中的散文件在批次内部的 `runs/` |
| ACT 训练与续训 | `runs/training/act_<编号>/` | `result.json` 记录入选权重。恢复训练要保留原计划、`step_*.json`、`state_*.pt` 和权重 |
| ACT 数据加载测速 | `runs/benchmarks/` | 各组加载进程数、吞吐与设备采样 |
| 全流程核验 | `runs/audits/` | 每批已验证的回合数与异常统计 |
| 指令与动作调度诊断 | `runs/diagnostics/` | `instructions/` 和 `action_chunks/` 的开发记录 |
| SwanLab 实验记录 | `runs/swanlab/` | 复算的指标、上传回执和外置训练归档对应的 SDK 日志。工作区内的训练日志随训练目录保存 |
| 图表与对比视频 | `figures/` | [分析接口](https://nayukichiba.github.io/VLA-Manipulation/project/control/architecture.html#artifacts)生成的统计表、图、关键帧和视频 |

单回合的 `smolvla_…` 与 `smoke_…` 都是运行编号。批量评测的 `benchmark_…` 是完整基准，`controlled_…` 是五组配对实验，`curve_…` 和 `pilot_…` 用于开发验证。数据加载测速不计入评测成绩。

## 切换平台

单回合位置由 `episodes_dir` 决定。批量评测、训练和测速以 `archive_dir` 为根。本机默认是 `outputs/runs/`，AutoDL 和 Colab 将归档根放在持久化磁盘上。平台之间保留同一层次，无需添加平台名或日期目录。

```bash
python -c "from configs import paths; print(paths.episodes_dir, paths.archive_dir, sep='\n')"
```

- **换机开发**　[匿名回放和清单](../tests/fixtures/reference/README.md)随 Git 提供，运行 `uv run --locked pytest -q tests/test_reference.py` 即可验证。
- **查看已有结果**　从 [GitHub Releases](https://github.com/NayukiChiba/VLA-Manipulation/releases) 下载 ACT 推理包和实验复核包。上游文件由 `download` 从[原站](../README.md#第三方来源与许可)获取。
- **续跑**　先备份完整归档、设备标记、配置快照和代码版本。按[迁移说明](https://nayukichiba.github.io/VLA-Manipulation/project/usage/reproduction.html#move)核对签名后恢复。仅有推理权重或 SwanLab 曲线无法恢复优化器状态。
