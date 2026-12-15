# 快速开始

## 获取代码 {#checkout}

先安装 [Git](https://git-scm.com/downloads) 和 [uv](https://docs.astral.sh/uv/getting-started/installation/)。已有仓库直接进入根目录。Mac 或无 GPU 电脑跳到[本地验证](#offline)。

```bash
git clone https://github.com/NayukiChiba/VLA-Manipulation.git
cd VLA-Manipulation
```

## 一键复现 {#gpu}

在 [Linux 单卡主机](../../deployment/local-gpu.md#preflight)上运行。普通服务器保留 `platform: local`。[AutoDL](../../deployment/autodl.md) 在数据盘上使用 `platform: autodl`。[Colab](../../deployment/colab.md) 先挂载 Drive，使用 `platform: colab`。平台在 `configs/platform.yaml` 中选择。默认串行，按需开启[单卡并行评测](../control/configuration.md#parallel)。

<span id="run"></span>

```bash
uv run --no-project main.py reproduce --setup
```

程序安装依赖、准备权重和示范，在配置的环境中自检。自检失败时停止。通过后自动执行全流程，无需手动激活环境或传入训练编号。

<span id="plan"></span>

默认计划为 **1,200 个基准回合 → 8,000 步 ACT 训练 → 候选验证与联调 → 900 个受控回合**。这会长时间占用 GPU。[只跑部分阶段](./batch-commands.md#choose)或[预览预算](./batch-commands.md#plan)时另选相应命令。

**中断后**，确认原进程已退出，在相同提交、设备、配置和归档目录重跑同一命令。程序重新自检，跳过已核验的回合，从完整检查点恢复训练。跨机器接手先读[迁移说明](./reproduction.md#move)。

## 本地验证 {#offline}

```bash
uv run --locked pytest -q tests/test_reference.py
```

出现 `4 passed` 表示仓库中的[两次开发回放](../control/baseline.md#replay)、基准样本和[单任务摘要](../experiments/sample.md)通过核验。首次安装依赖需要联网。验证只读现有记录，不下载模型、不训练。

如需运行其他页面的 Python 示例，用 `source .venv/bin/activate` 激活本地环境。查看[命令速查](./commands.md)或返回[项目目录](../index.md#guide)。
