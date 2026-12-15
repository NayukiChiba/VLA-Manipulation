# VLA Manipulation

武汉大学《具身智能与机器人VLA模型》研究生课程项目，选择 **赛道 A · 桌面与通用操作**。在 LIBERO 中复现 SmolVLA，研究同一条指令换一种说法后，机械臂能否稳定完成任务。

**当前进度**　正式实验将统一在 AutoDL 单卡重跑，原 Colab 回合只作预实验。训练、消融和服务入口已实现，最终结果以全量验收为准。Colab T4 两次独立试跑均在第 77 步成功，轨迹和回放一致。见 [M1 进展与运行说明](docs/course/plan/m1-environment.md)。

| 阅读目的 | 入口 |
| --- | --- |
| 了解作业与截止时间 | [课程全流程](docs/course/index.md) · [评分标准](docs/course/requirements/schedule.md) · [阶段计划](docs/course/plan/index.md) |
| 理解复现与改进 | [选型](docs/project/index.md) · [策略接口](docs/project/policy.md) · [改进假设](docs/project/improvement.md) · [实验协议](docs/project/protocol.md) |
| 准备开发环境 | [工程架构](docs/project/architecture.md) · [环境部署](docs/deployment/index.md) · [开发约定](AGENTS.md) |
| 整理课程论文 | [论文索引](docs/course/reports.md) · [提交核对表](docs/course/checklist.md) |

## 在 AutoDL 准备训练资源

将完整仓库放在数据盘内，在仓库根目录运行下列命令。安装入口先检查单卡驱动，再用 uv 安装锁定环境并验证渲染、模型、示范与一条预留回放。详见 [Linux GPU 部署](docs/deployment/local-gpu.md)。

```bash
export VLA_EXPERIMENT=autodl
uv run --no-project --python 3.12 main.py download --training
```

安装检查通过且缓存完整后，在同一终端执行 `HF_HUB_OFFLINE=1 .venv/bin/python main.py reproduce`。命令会按 [单卡复跑清单](docs/deployment/local-gpu.md#reproduce) 顺序执行，支持原设备恢复。

普通 `download` 用于下载已发布的匿名复核包，见[复核说明](docs/project/reproduction.md)。正式结果尚待实验验收。

## 在 Colab 回读历史试跑

在 GPU 运行时的临时磁盘上完整克隆本仓库，进入仓库根目录。先按 [Colab 部署指南](docs/deployment/colab.md) 挂载 Drive，确认项目目录标志、剩余容量、CUDA 和 NVIDIA EGL。使用新的项目归档目录时首次运行需要联网。下列命令从完整历史取回原始基准提交并按锁文件安装依赖。

```bash
git fetch origin refs/pull/5/head
export VLA_EXPERIMENT=colab
export UV_PROJECT_ENVIRONMENT=/content/py-env/VLA-Manipulation
export MUJOCO_GL=egl MPLBACKEND=Agg TOKENIZERS_PARALLELISM=false
export __EGL_VENDOR_LIBRARY_FILENAMES=/content/vla-nvidia-egl.json
printf '%s\n' '{"file_format_version":"1.0.0","ICD":{"library_path":"libEGL_nvidia.so.0"}}' > "$__EGL_VENDOR_LIBRARY_FILENAMES"
uv sync --locked --extra m1 --no-dev --python 3.12
"$UV_PROJECT_ENVIRONMENT/bin/python" main.py reproduce --plan
```

计划应列出完整基准 1,200 条、ACT 训练 8,000 步、检查点回放 16 条、开发联调 60 条、正式配对 900 条。确认设备空闲后执行以下命令。需要多次会话时，在新会话重建相同环境，挂载同一项目 Drive 后重新执行。不要与单独启动的训练或评测进程并行运行。

```bash
"$UV_PROJECT_ENVIRONMENT/bin/python" main.py reproduce
```

可用 `--through benchmark`、`--through training` 或 `--through pilot` 在相应阶段完成后停下。参阅[版本与恢复](docs/deployment/colab.md#reproduce)、[训练配置](docs/project/act.md)、[独立模型加载和推理服务](docs/project/policy.md)以及 [SwanLab 记录](docs/deployment/tracking.md)。完整训练和受控矩阵仍需实际验收，离线计划不运行 GPU。

## 本地测试

在仓库根目录使用 Python 3.12 和 uv。Mac 只运行轻量测试，无需安装仿真依赖、下载模型或启动 MuJoCo。

```bash
uv sync --locked
uv run --locked pytest -q
uv run --locked ruff check .
uv run --locked ruff format --check .
```

## 本地阅读

安装 Node.js 22 或更新版本，在仓库根目录运行以下命令。

```bash
npm --prefix docs ci
npm --prefix docs run docs:dev
```

用 `npm --prefix docs run docs:build` 构建，`npm --prefix docs run docs:preview` 预览。GitHub Pages 工作流根据仓库名设置 `DOCS_BASE`，首次部署需在 Pages 中选择 GitHub Actions。

## 实验与论文

主仓库使用 Python 3.12、uv、Ruff 和 pytest。复现以 [LeRobot](https://github.com/huggingface/lerobot)、[SmolVLA 权重](https://huggingface.co/lerobot/smolvla_libero)和 [LIBERO](https://github.com/Lifelong-Robot-Learning/LIBERO) 为起点。版本和许可证在[来源页](docs/project/references.md)登记。正式结论以本项目原始日志为准。

课程论文由独立私有仓库维护。查看本站无需访问论文源码。请勿将个人署名、课程原件、模型缓存或私有论文目录加入主仓库。
