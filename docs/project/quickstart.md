# 第一次运行，从回放到新实验

拿到代码后先选一个目标。**只想读懂程序**，做到第 3 步即可，整段不需要 GPU、模型或 SwanLab 账号。**要在训练机上跑**，读完第 1 步后可以直接到第 4 步。下文使用 Bash 或 zsh，每个命令都在仓库根目录执行。

## 1　确认拿到的是完整仓库 {#checkout}

```bash
git clone https://github.com/NayukiChiba/VLA-Manipulation.git
cd VLA-Manipulation
git rev-parse --short HEAD
git status --short
uv --version
```

已有检出就从第 3 行开始。记录提交号，确认最后一条能显示 uv 版本。缺少工具请先装 [Git](https://git-scm.com/downloads) 和 [uv](https://docs.astral.sh/uv/getting-started/installation/)。保留 `.git`，批量实验会把提交号写进清单。从网页只下载源码压缩包会丢失版本信息。

## 2　在开发机上核对两次抓取 {#offline}

保留 `configs/platform.yaml` 中的 `platform: local`。首次同步环境需要联网，复核使用仓库随附的文件。这里仅安装核心和开发依赖。`--inexact` 让已有的可选依赖留在环境里，后面的 `--no-sync` 直接用这个环境。

```bash
uv sync --locked --inexact
uv run --no-sync python main.py --help
uv run --no-sync pytest -q tests/test_reference.py
uv run --no-sync python main.py baseline verify smolvla_libero_spatial_s42_20261214T153544449552Z smolvla_libero_spatial_s42_20261214T153657015265Z
```

最后一行的两个参数是独立运行编号。按顺序在 `outputs/runs/` 下找同名目录，会看到 `result.json`、`steps.jsonl` 和 `episode.mp4`。这两份记录取自 Colab T4，执行版本 `085e6ef`，Spatial 任务 0，初态 0，种子 42。机器人需要把盘子与小瓷碗之间的黑碗放到盘上。

<video controls preload="metadata" playsinline aria-label="Spatial 任务 0 的双视角抓取回放" src="../../outputs/runs/smolvla_libero_spatial_s42_20261214T153544449552Z/episode.mp4" style="width:100%;max-width:640px"></video>

*第一次运行的原始回放。左侧是外部相机，右侧是腕部相机。若浏览器无法播放，可直接打开上述第一个目录的 MP4。*

`verify` 的关键输出如下，省略了两个运行编号。

```json
{
  "same_initial_images": true,
  "same_initial_state": true,
  "first_different_step": null,
  "steps": [77, 77],
  "reasons": ["success", "success"],
  "same_video": true
}
```

这说明初始图像摘要与状态相同，逐行动作记录未发现差异，两次都在第 77 步成功。没有比较加载和推理耗时。要从原始文件亲自算出步数、限幅次数和时延，可以对照[回合实现](https://github.com/NayukiChiba/VLA-Manipulation/blob/main/src/vla_manipulation/application/use_cases/evaluation/episode.py)。

::: tip 找不到示例文件
确认工作目录下有 `main.py`，并用 `git ls-files 'outputs/runs/*/result.json'` 确认记录随仓库检出。若改过 `runs_dir`，`verify` 会去改后的目录找编号。先在未覆盖路径的独立检出执行本例，不要把示例复制进正在写入的实验。
:::

## 3　读清实验预算 {#plan}

```bash
uv run --no-sync python main.py reproduce --plan
```

命令只打印计划。先看 `versions` 里的三个提交号，正常运行对应当前 HEAD。再看下表。`through` 默认为 `controlled`，表示执行到最后一阶段。计划会显示全部阶段的规模，即便选择提前结束。

| 字段 | 默认值 | 如何理解 |
| --- | ---: | --- |
| `benchmark` | 1,200 | 4 个套件 × 10 个任务 × 3 个种子 × 每个种子 10 个初态 |
| `training` | 8,000 | ACT 的参数更新步数，不计入评测回合 |
| `curve` | 16 | 4 个候选检查点各试 4 个开发回合 |
| `pilot` | 60 | 4 个任务 × 3 种条件 × 5 组策略，各用一个开发初态 |
| `controlled` | 900 | 4 个任务 × 15 个初态 × 3 种条件 × 5 组策略 |

正式评测共 **2,100 回合**。开发回合、环境自检和前面的两次回放都单独保存。想看具体的任务和初态分配，用 `baseline plan` 和 `ablate plan`。两者分别列出数百条记录，下面直接用公开接口只取首条。

激活开发环境，将 Python 示例粘贴到交互解释器或编辑器中运行。后续页面的 Python 示例也使用仓库根目录作为工作目录。

```bash
source .venv/bin/activate
python
```

```python
from src.vla_manipulation.api import ablate, study

for build in (study, ablate):
    cases = build(plan=True)["cases"]
    first = cases[0]
    print(len(cases), first["suite"], first["group"], first["initial_state"])
```

```text
1200 libero_spatial smolvla 1
900 libero_spatial act 31
```

输入 `exit()` 回到终端。若要进一步调试核验程序，仓库附带一份真正的[基准回合包](./protocol.md#独立复算)，可以检查打包与读取逻辑。这个样本只覆盖清单中的一项。

## 4　在训练机上准备资源 {#gpu}

在目标机器的独立检出内编辑 `configs/platform.yaml`。只选一行生效。AutoDL 要先把仓库克隆到数据盘，Colab 要先完成 Drive 授权与项目目录核验。

| 机器 | 文件内容 | 准备细节 |
| --- | --- | --- |
| 普通 Linux 单卡 | `platform: local` | [驱动、CUDA 与 EGL](../deployment/local-gpu.md) |
| AutoDL 单卡 | `platform: autodl` | [数据盘与设备绑定](../deployment/local-gpu.md#reproduce) |
| Colab GPU | `platform: colab` | [挂载与隔离](../deployment/colab.md) |

```bash
uv run --no-project --python 3.12 main.py download --dry-run
uv run --no-project --python 3.12 main.py download --training
```

第一条预览依赖，核对开头的 `platform`、`venv`、`archive`。第二条会安装依赖、准备模型和示范并实际执行预留回合。看到 GPU 不可用、仿真依赖不完整或数据摘要错误时，停在这一步，按[安装说明](../deployment/index.md)排查。`--training` 是严格的资源检查开关，ACT 参数更新从下一节的流程开始。

激活第 1 条打印的环境。普通 Linux 与 AutoDL 默认用 `source .venv/bin/activate`，Colab 默认用 `source /content/py-env/VLA-Manipulation/bin/activate`。重新登录后也要在当前终端激活。

## 5　选择执行方式 {#run}

### 按阶段自动执行

先配置好 [SwanLab](../deployment/tracking.md)，再检查 Git 差异。允许只有未暂存的 `configs/platform.yaml` 修改。下例只跑到完整基准结束，**会占用 GPU 执行最多 1,200 回合**。

```bash
git status --short
python main.py reproduce --plan --through benchmark
python main.py reproduce --through benchmark
```

检查阶段输出的 `verified`、`errors` 和归档编号。确认条件不变后，运行 `python main.py reproduce` 会重新核验已有阶段，再训练 ACT、回放候选、联调并完成受控实验。中断时先读[恢复步骤](./reproduction.md)，同一归档只用一个写入进程。

### 逐条调试

只调试一个任务时，从 `python main.py baseline setup` 和 `python main.py baseline eval` 开始。想看一条正式回合如何落盘，用 `python main.py baseline run --limit 1`。这次新回合会保留在正式清单，若只要开发样本请改用 `python main.py baseline dev --limit 1`。

随后按[准备示范](./dataset.md) → [训练与选模](./act.md) → [受控评测](./protocol.md) 执行。两种方式使用相同的归档约定。已经用自动流程完成的训练不要再发起 `act train`。
