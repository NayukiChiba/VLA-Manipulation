# M1　环境与首个回合

**2026 年 12 月 19 日前**提交一页进展说明。目标是用公开权重完成课程所称的零样本评测流程，注明权重已在 LIBERO 上训练。已取得双视角首帧，完整回合待 GPU 验证。[跟踪 Issue #1](https://github.com/NayukiChiba/VLA-Manipulation/issues/1)

| 顺序 | 操作 | 通过条件 |
| --- | --- | --- |
| 1 | 在 [Colab](../../deployment/colab.md) 或 [Linux](../../deployment/local-gpu.md) 验证 GPU、EGL 与写入目录 | 保存设备、版本、双视角首帧 |
| 2 | 固定 LeRobot、LIBERO、权重和处理器版本 | 图像方向、状态顺序、动作范围和控制模式通过检查 |
| 3 | 在 Spatial 任务 0、种子 42 上运行 1 个回合 | 环境返回终止或超时，日志有指令、步数、成功标记与耗时，视频可播放 |
| 4 | 在新进程加载同一版本并复跑 | 初始状态可核查，差异有记录，结果和视频可关联 |

## 进展说明

一页内列出环境、权重来源与适用范围，放一组真实关键帧或失败记录，写明下一步和待答疑问题。验证失败则报告最后通过的步骤、错误和复现条件。单回合不推断总体成功率。[编译入口](../reports.md)

## 12 月 14 日进展

- 首帧检查使用代码 `0e9ec34`，运行编号为 `smolvla_libero_spatial_s42_20261214T083734275422Z`。macOS CGL 完成环境重置，保存 256 × 256 的外部与腕部 RGB 画面及 8 维状态。任务要求把盘子和小瓷碗之间的黑碗放到盘子上。
- 后续在模型初始化时中止，未执行策略动作。无回合成功标记、延迟、显存或回放数据。M1 进展稿已附首帧，GPU 验收仍待完成。
- Mac 后续仅运行 单元测试（`uv run --locked pytest -q`）和静态检查。17 项测试使用合成记录和替身验证逻辑。默认设备为 `cuda`，不会自动回退到 CPU。

## Linux GPU 验收计划 {#gpu}

以下是待实机验证的命令。使用有 NVIDIA 驱动和 EGL 的 Linux 或 Colab GPU，在仓库根目录用 Python 3.12 和 uv 运行。首次需要访问 PyPI 和 Hugging Face。先核对 `nvidia-smi`，确保当前用户可以写入缓存和输出目录。若 LIBERO 首次询问是否自定义数据集路径，使用默认路径即可。

```bash
export MUJOCO_GL=egl MPLBACKEND=Agg
uv sync --locked --extra m1
uv run --locked --extra m1 python main.py setup
uv run --locked --extra m1 python main.py eval
uv run --locked --extra m1 python main.py eval
```

检查首帧后再做两次评测。记录两次 `eval` 打印的 `run_id`，按顺序代入 `uv run --locked --extra m1 python main.py verify 首次编号 复跑编号`。条件不一致或文件损坏时命令报错。条件相同也要查看首帧、初始状态、首次差异步、步数、终止原因和视频摘要。

| 文件 | 复核内容 |
| --- | --- |
| `configs/snapshots/<run_id>/config.json` | 代码、软件、模型与评测配置 |
| `outputs/runs/<run_id>/initial.json` 和 `initial.png` | 原指令、初始状态与左右排列的外部、腕部画面 |
| `steps.jsonl` | 每个动作的原值、限幅后值和执行后的状态 |
| `terminal.png`、`episode.mp4` | 末帧和双视角回放，解码帧数应为步数加一 |
| `result.json` 或 `error.json` | 完成摘要或出错阶段。中断后仅有首帧也不能算完成 |

默认值见 `configs/model.yaml` 和 `configs/evaluation.yaml`。Spatial 任务 0、初始状态 0、种子 42、上限 280 步。使用 `VLA_EXPERIMENT` 选择 `configs/experiments/<名称>.yaml`，顶层为 `model`、`evaluation`。同名字段再依次由 `.env`、进程环境（如 `VLA_EVALUATION_SEED`）和 CLI 的 `--device` 覆盖。每个动作块计时包含预处理、前向和后处理，保留首次冷启动，视频编码不计入控制循环。M1 数字不并入正式评测。
