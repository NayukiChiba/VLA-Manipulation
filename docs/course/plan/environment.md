---
search: false
---

# 环境与首个回合

**2026 年 12 月 19 日前**提交一页进展说明。目标是用公开权重完成课程所称的零样本评测流程，注明权重已在 LIBERO 上训练。Colab T4 已完成两次独立评测。[跟踪 Issue #1](https://github.com/NayukiChiba/VLA-Manipulation/issues/1)

| 顺序 | 操作 | 通过条件 |
| --- | --- | --- |
| 1 | 在 [Colab](../../deployment/colab.md) 或 [Linux](../../deployment/local-gpu.md) 验证 GPU、EGL 与写入目录 | 保存设备、版本、双视角首帧 |
| 2 | 固定 LeRobot、LIBERO、权重和处理器版本 | 图像方向、状态顺序、动作范围和控制模式通过检查 |
| 3 | 在 Spatial 任务 0、种子 42 上运行 1 个回合 | 环境返回终止或超时，日志有指令、步数、成功标记与耗时，视频可播放 |
| 4 | 在新进程加载同一版本并复跑 | 初始状态可核查，差异有记录，结果和视频可关联 |

## 进展说明

一页内列出环境、权重来源与适用范围，放一组真实关键帧或失败记录，写明下一步和待答疑问题。验证失败则报告最后通过的步骤、错误和复现条件。单回合不推断总体成功率。[编译入口](../reports.md)

## 12 月 14 日进展

在 Colab 上使用代码 `085e6ef`、Python 3.12.3、Torch 2.15.0、MuJoCo 3.3.7 与 NVIDIA EGL。初始状态 0，种子 42，重置后等待 10 个空动作稳定场景。双视角各 256 × 256，状态 8 维。模型预测 50 步，执行前 10 步再规划，环境成功时立即停止。

> pick up the black bowl between the plate and the ramekin and place it on the plate

两次均选中盘子与小瓷碗之间的黑碗并移至盘上。成功标记取自环境。下表运行编号的公共前缀为 `smolvla_libero_spatial_s42_20261214T`。

| 运行后缀 | 终止 | 步数 | 控制循环 | 进程内总耗时 | 峰值分配显存 | 双视角视频 |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| `153544449552Z` | success | 77 | 16.51 s | 63.06 s | 1,022 MiB | 78 帧 |
| `153657015265Z` | success | 77 | 10.94 s | 74.09 s | 1,022 MiB | 78 帧 |

两次均调用 8 个动作块，69 步至少一维被限幅。排除首块后的 7 次耗时中位数分别为 922.82 和 704.01 ms。此时运行时还执行过软件渲染调试，未隔离负载。此处只验证功能，不用于正式性能比较。

`verify` 在 Colab 与下载后的归档上均通过。两个独立进程的初始图像、状态、逐步动作与状态一致，视频 SHA-256 均为 `2c51eac7c61b210b2f60bf13e28f89093eee54c91146af7e31caa74e8b873f38`。终止画面为控制步 77，对应 3.85 秒仿真时间。两次试跑不计入正式样本。

### 调试记录

- 早期 Mac 检查在模型初始化时停止。后续本地仅进行单元测试、证据与文档检查。
- 两次 Colab 导入失败归因为内核绘图后端，保留错误记录。默认 Mesa 渲染的两条调试轨迹均在第 80 步成功。切换 NVIDIA EGL 后画面改变，两种渲染器分开记录。见 [Colab 部署与探针](../../deployment/colab.md)。
- 首帧、调试与验收的 8 个运行目录及配置共 40 个文件，在项目隔离目录逐文件复核 SHA-256。

## Linux GPU 验收命令 {#gpu}

在 Colab 中先按部署指南设置 NVIDIA EGL 供应商。使用有 NVIDIA 驱动和 EGL 的 Linux 或 Colab GPU，在仓库根目录用 Python 3.12 和 uv 运行。首次需要访问 PyPI 和 Hugging Face。先核对 `nvidia-smi`，确保当前用户可以写入缓存和输出目录。若 LIBERO 首次询问是否自定义数据集路径，使用默认路径即可。

```bash
export MUJOCO_GL=egl MPLBACKEND=Agg
uv sync --locked --extra simulation
uv run --locked --extra simulation python main.py baseline setup
uv run --locked --extra simulation python main.py baseline eval
uv run --locked --extra simulation python main.py baseline eval
```

检查首帧后再做两次评测。记录两次 `eval` 打印的 `run_id`，按顺序代入 `uv run --locked --extra simulation python main.py baseline verify 首次编号 复跑编号`。条件不一致或文件损坏时命令报错。条件相同也要查看首帧、初始状态、首次差异步、步数、终止原因和视频摘要。

| 文件 | 复核内容 |
| --- | --- |
| `configs/snapshots/<run_id>/config.json` | 代码、软件、模型与评测配置 |
| `outputs/runs/<run_id>/initial.json` 和 `initial.png` | 原指令、初始状态与左右排列的外部、腕部画面 |
| `steps.jsonl` | 每个动作的原值、限幅后值和执行后的状态 |
| `terminal.png`、`episode.mp4` | 末帧和双视角回放，解码帧数应为步数加一 |
| `result.json` 或 `error.json` | 完成摘要或出错阶段。中断后仅有首帧也不能算完成 |

默认值见 `configs/model.yaml` 和 `configs/evaluation.yaml`。Spatial 任务 0、初始状态 0、种子 42、上限 280 步。使用 `VLA_EXPERIMENT` 选择 `configs/experiments/<名称>.yaml`，顶层为 `model`、`evaluation`。同名字段再依次由 `.env`、进程环境（如 `VLA_EVALUATION_SEED`）和 CLI 的 `--device` 覆盖。每个动作块计时包含预处理、前向和后处理，保留首次冷启动，视频编码不计入控制循环。单回合结果不并入正式评测。

[返回课程目录](../index.md)
