# VLA Manipulation

在 LIBERO 中复现 [SmolVLA](https://huggingface.co/lerobot/smolvla_libero)，训练无语言 ACT，对比指令改写和动作调度对机械臂抓取的影响。完整评测进行中。

[项目文档](https://nayukichiba.github.io/VLA-Manipulation/project/) · [快速开始](./docs/project/usage/quickstart.md) · [命令速查](./docs/project/usage/commands.md) · [环境部署](docs/deployment/index.md) · [SwanLab](https://swanlab.cn/@NayukiChiba/VLA-Manipulation)

## 一键复现

准备好 Git 和 [uv](https://docs.astral.sh/uv/)，已有仓库直接进入根目录。

```bash
git clone https://github.com/NayukiChiba/VLA-Manipulation.git
cd VLA-Manipulation
```

使用 Linux 单张 NVIDIA GPU。普通服务器保留默认配置。[AutoDL](docs/deployment/autodl.md) 在数据盘上运行，[Colab](docs/deployment/colab.md) 先挂载 Drive，再将 [configs/platform.yaml](configs/platform.yaml) 中的 `platform` 分别设为 `autodl` 或 `colab`。

```bash
uv run --no-project main.py reproduce --setup
```

自动安装依赖、准备模型和示范、自检并执行实验。默认跑 1,200 个基准回合、8,000 步 ACT 训练和 900 个受控回合，会长时间占用 GPU。中断后在同一版本、设备和归档上重跑这条命令即可[续跑](./docs/project/usage/reproduction.md#resume)。

默认串行评测。要在单卡上并行跑回合，启动前把 [configs/parallel.yaml](configs/parallel.yaml) 的 `enabled` 改为 `true`，建议先用 [2 个进程试跑](./docs/project/control/configuration.md#parallel)。

**Mac 或无 GPU 电脑**只核对仓库样本。下列命令自动准备测试环境，使用 CPU，不启动仿真。

```bash
uv run --locked pytest -q tests/test_reference.py
```

<details>
<summary>分步运行与调试命令</summary>

只想分步操作时，执行 `uv run --no-project main.py download`，激活输出的 `venv`。完整复现会自动串联各阶段。`FIRST`、`SECOND` 是两次回放的编号，`ACT_RUN` 是训练编号。

| 用途 | 按需选用 |
| --- | --- |
| 单回合 | `python main.py baseline setup` · `python main.py baseline describe` · `python main.py baseline eval` |
| 对照回放 | `python main.py baseline verify FIRST SECOND` |
| 基准 | `python main.py baseline plan` · `python main.py baseline dev` · `python main.py baseline run` |
| 准备示范 | `python main.py act data prepare` · `python main.py act data check` |
| [ACT 数据加载测速](./docs/project/control/act.md#benchmark) | `python main.py act benchmark` |
| 训练与续训 | `python main.py act train` · `python main.py act resume` |
| 选模与保存 | `python main.py act check ACT_RUN` · `python main.py act curve ACT_RUN` · `python main.py act save ACT_RUN outputs/runs/model` |
| 五组对照 | `python main.py ablate plan` · `python main.py ablate pilot ACT_RUN` · `python main.py ablate run ACT_RUN` |
| 看预算或用现有环境复现 | `python main.py reproduce --plan` · `python main.py reproduce` |

ACT 默认在训练进程内读取示范。多进程预取可按测速建议设置 [configs/act_loader.yaml](configs/act_loader.yaml) 的 `workers`，一张卡始终只训练一份模型。

[分阶段操作](./docs/project/usage/batch-commands.md) · [输出目录与备份](./docs/project/usage/reproduction.md#storage) · [日志和曲线](docs/deployment/tracking.md) · [第三方来源](SOURCES.md)

</details>
