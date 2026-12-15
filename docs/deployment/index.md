# 环境与验收

[Linux GPU 与 AutoDL](./local-gpu.md) 用于安装依赖、训练 ACT、评测 SmolVLA 和执行五组对照。[Colab](./colab.md) 提供独立的仿真示例和 Drive 归档。普通电脑可以运行测试、检查实验计划或[复核已保存的结果](../project/reproduction.md)。

## 安装依赖

在仓库根目录修改 `configs/platform.yaml` 的唯一字段 `platform`。平台决定环境位置、批量归档和设备检查。默认路径由 `configs/paths.yaml` 集中管理。

| platform | 虚拟环境 | 批量归档 | 训练前检查 |
| --- | --- | --- | --- |
| `local` | `.venv` | `outputs/runs` | 普通电脑可离线开发，训练要求 Linux 单卡 |
| `autodl` | `.venv` | 数据盘的 `VLA-Manipulation-archive/outputs` | 仓库和归档分离，核对 GPU 标记 |
| `colab` | `/content/py-env/VLA-Manipulation` | Drive 中的 `MyDrive/VLA-Manipulation/outputs` | 核对挂载、目录和项目标志 |

所有平台从仓库根目录使用同一个安装入口。只做轻量开发可用 `uv sync --locked --inexact`。要安装本机支持的可选依赖，运行以下命令。

```bash
uv run --no-project --python 3.12 main.py download --deps-only
```

先安装包含 SwanLab 的核心依赖和开发工具，再尝试完整仿真组。失败时分别安装分析、数据、物理引擎和策略依赖，并打印各组状态。遇到失败时按 uv 报错检查目标平台的软件包、网络和磁盘。预览安装计划用 `--dry-run`。激活环境后运行 `python main.py reproduce --plan` 验证入口，完整复跑需先完成 GPU 资源准备。

## 第一次运行前

| 检查 | 留存证据 |
| --- | --- |
| Python 3.12 与 uv | 解释器、锁定的依赖和代码版本 |
| NVIDIA 与 PyTorch | GPU 型号、显存、驱动、CUDA 可用性与峰值显存 |
| MuJoCo 与 EGL | 无窗口渲染的两路非空图像，检查方向和颜色 |
| 模型与处理器 | 下载修订号、加载日志、动作维度和控制模式 |
| 存储与记录 | 逐步 JSONL、回放、配置快照能跨会话读取，日志无令牌 |

先以单环境、单任务、单回合验证，再依据耗时与显存决定并发。SwanLab 与训练使用同一个项目环境。按[实验记录说明](./tracking.md)配置在线记录，同时保留原始文件。

## 跑通基线 {#baseline}

按目标平台的步骤安装依赖，激活虚拟环境后，在仓库根目录执行。仅在接续旧归档时按原平台的冻结版本说明操作。

```bash
python main.py baseline setup
python main.py baseline eval
python main.py baseline eval
```

`setup` 检查设备与首帧。两个 `eval` 分别在新进程上运行 Spatial 任务 0，采用种子 42、预留初态 0，最多 280 步。分别记录两个 `run_id`，用 `python main.py baseline verify 首次编号 复跑编号` 核对初态、动作轨迹、首次差异步和视频摘要。视频在 `outputs/runs/<run_id>/episode.mp4`，实际配置在 `configs/snapshots/<run_id>/`。核对成功后再跑完整基准。

[仿真协议](../project/protocol.md) · [训练与恢复](./local-gpu.md#reproduce)
