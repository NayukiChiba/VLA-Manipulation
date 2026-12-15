# 工程架构

从仓库根目录运行 `python main.py <命令>`。定位一个功能时，先看启动参数，再看应用用例，最后看具体的模型、环境和存储实现。

```text
main.py
configs/                           # 模块 YAML、路径与实验覆盖
src/vla_manipulation/
├── launchers/
│   ├── cli.py                     # 分派命令，显示结果和错误
│   ├── download.py                # 由 uv 引导依赖安装与资源检查
│   └── args/
│       ├── runtime.py             # download、reproduce
│       ├── evaluation/            # baseline、ablate
│       └── training/
│           ├── act.py             # act 命令组、训练与选模
│           └── data.py            # act data prepare、act data check
├── api/
│   ├── __init__.py                # 公开 Python 函数和 __all__
│   └── _wiring.py                 # 绑定配置与具体依赖
├── application/
│   ├── ports/                     # 训练、回合执行与归档读取接口
│   └── use_cases/
│       ├── execution/             # 资源自检和多阶段顺序
│       ├── training/              # 预算、训练分段、验证和选模
│       ├── evaluation/            # 评测设计、回合、对照与复算
│       ├── policy/                # 指令选择与动作执行
│       └── reporting/             # 结果组织和报告数据
├── domain/                        # 可独立测试的规则
│   ├── learning/                  # 示范划分和采样
│   ├── evaluation/                # 成功判定、配对、指标
│   ├── policy/                    # 观测和动作约定
│   └── reporting/                 # 曲线与图表数据规则
└── infrastructure/
    ├── datasets/                  # 读取视频与轨迹、构造批次
    ├── policies/                  # SmolVLA、ACT、指令检索
    ├── training/                  # Torch 更新、验证与检查点
    ├── simulation/                # LIBERO、双相机、回合记录
    ├── storage/                   # 归档、签名与完整性校验
    ├── reporting/                 # 绘图、媒体编码、SwanLab
    └── runtime/                   # 解释器、版本与进程锁
scripts/                           # 平台适配、设备校验和 Drive 同步
tests/                             # 单元测试、离线复核和设备检查
```

## 从命令定位代码

| 入口 | 应用层处理 | 外部实现 |
| --- | --- | --- |
| `baseline plan` | `evaluation/plans.py` 构造套件、任务、种子和初态组合 | 只读取配置 |
| `baseline run` | `evaluation/study.py` 校验协议，逐项跳过已验收的样本 | `simulation/rollout.py` 首次需要时加载策略，`storage/studies.py` 保存回合 |
| `act data prepare`、`act data check` | CLI 调用公开接口 `prepare_data`，校验时传入 `check=True` | `datasets/prepare.py` 选择下载解码或只读核验路径，详见[四任务示范](./dataset.md#prepare) |
| `act train`、`act resume` | `training/session.py` 核对预算与数据，`optimization.py` 安排更新、验证和保存 | `training/act_training.py` 管理模型和优化器，`reporting/training.py` 记录曲线 |
| `ablate run` | `evaluation/ablation.py` 绑定验证集选中的权重 | 五组共用场景、控制接口和存储 |
| `reproduce` 阶段核验 | `evaluation/audit.py` 核对清单后调用领域统计 | `storage/reader.py` 逐个读取回合，内存中无需保留整批视频 |

## 安装与平台配置

`launchers/download.py` 读取配置，调用 uv 按锁文件安装依赖，并在目标解释器中执行资源自检。`configs/platform.yaml` 选择平台，`configs/paths.yaml` 提供路径。安装器把解析结果传给 `scripts`，由 AutoDL 适配器绑定数据盘与 GPU，或由 Colab 适配器核验 Drive。后续运行时重新检查，避免跨进程丢失渲染设置。查看帮助、预览计划和只安装依赖都不会初始化归档。

## 依赖边界

领域层只处理数据与规则。应用层通过参数和 `ports` 接口使用外部能力。基础设施层实现接口。启动层只从公开 API 调用业务功能。离线统计、视频加工和外部服务只提供 Python 接口。新增训练命令时，在对应的 `launchers/args/` 子包注册参数，在 `cli.py` 转发，在应用层实现步骤。依赖方向与离线导入由 `tests/test_architecture.py` 检查。

`configs/paths.yaml` 管理目录。训练数据默认放在 `data/libero/`，仿真器配置放在 `data/simulator/`，实验记录放在 `outputs/runs/`，图表和选出的回放放在 `outputs/figures/`。详见[换机与恢复](../usage/reproduction.md)、[配置与部署](../../deployment/index.md)及[实验协议](../experiments/protocol.md)。

## 沿一条命令读代码 {#walk}

以 `python main.py baseline run --limit 1` 为例。想知道“为什么重跑时跳过了第一个回合”，从处理历史文件的第 4 步看起。下面的路径除了根入口与配置，都相对于 [src/vla_manipulation/](https://github.com/NayukiChiba/VLA-Manipulation/tree/main/src/vla_manipulation)。

| 顺序 | 文件和函数 | 本次调用发生了什么 |
| --- | --- | --- |
| 1 | `main.py` → `launchers/args/__init__.py:parser` → `args/evaluation/baseline.py:register` | 得到 `command="baseline"`、`step="run"`、`limit=1`，参数类型是整数 |
| 2 | `launchers/cli.py:main` → `api/_wiring.py:study` | CLI 先做运行时检查，再调用 `study(development=False, limit=1)`。若是 `plan` 则跳过设备，返回清单 |
| 3 | `application/use_cases/evaluation/plans.py:baseline` → `domain/evaluation/study.py:benchmark` | 产生按套件、任务、种子和初态排序的 `Case`，默认清单仍有 1,200 项 |
| 4 | `evaluation/study.py:assess` → `api/_wiring.py:_bind_rollout` → `infrastructure/storage/studies.py:StudyArchive.open` | 验证 CUDA、20 Hz、正预算及[工作区状态](../usage/batch-commands.md#automatic)。清单加入提交号，计算摘要，绑定已完成查询、执行、错误记录三个回调 |
| 5 | `application/use_cases/evaluation/study.py:execute` | 按清单依次调用 `existing(case)`。已有 ZIP 通过校验后计入 `resumed`。未达新增上限时，缺失项交给调度器执行 `evaluate(case)` |
| 6 | `infrastructure/simulation/rollout.py:create_rollout` 返回的 `evaluate` | 按需加载模型，创建回合环境，核对渲染器，准备本次策略、相机和文本，执行前预热 |
| 7 | `application/use_cases/evaluation/episode.py:run_episode` | 依次预测动作块、逐步限幅、推进环境与写记录。见[控制循环原文](./baseline.md#eval) |
| 8 | `StudyArchive.save` → `infrastructure/storage/study_store.py` | 编码回读视频，打包并在发布前核验，写入 `archive_dir`。成功才把 `completed` 加一。执行异常会记录类型并重新抛出 |

第 5 步先验证历史再检查是否达到本次预算。若第一项已有合格 ZIP，第二项缺失，程序把这次额度用在第二项。若第一项损坏，校验会抛错，不能把损坏当成“还没跑”。

默认由 `study.py:serial` 逐项执行。开启[单卡并行评测](./configuration.md#parallel)时，`api/_wiring.py:run_matrix` 改用 `infrastructure/runtime/parallel.py:parallel`。主进程按清单顺序校验和分配回合，派发时扣减总额度。`RolloutSession` 在各工作进程内首次接到回合时创建策略会话，后续复用模型并按回合重新设种子。完成和写入 ZIP 的顺序可能与清单不同。

`reproduce --setup` 自检成功后，`launchers/download.py` 用目标环境解释器接管当前进程。复现进程持有运行锁并逐阶段启动命令。并行评测时按一次 Ctrl+C，调度器停止补发并等待在途回合，复现进程继续读取输出，待阶段进程退出后释放锁。

::: details 查看定义这些回调的接口

<<< ../../../src/vla_manipulation/application/ports/evaluation.py

:::

::: details 查看批量执行、跳过和异常处理代码

<<< ../../../src/vla_manipulation/application/use_cases/evaluation/study.py

:::

### 用纯 Python 验证这条分支

这是针对内部实现的开发测试。用列表代替实际仿真，用集合代替已验证归档。它不会写入任何文件。面向外部的调用方式见下节。

```python
from configs import study_config
from src.vla_manipulation.application.use_cases.evaluation.study import execute
from src.vla_manipulation.domain.evaluation.study import benchmark

cases = benchmark(study_config)[:3]
available = {cases[0].key}
created, errors = [], []
counts = execute(
    cases,
    existing=lambda case: case.key in available,
    evaluate=lambda case: created.append(case.key),
    failure=lambda case, error: errors.append((case.key, error)),
    limit=1,
)
assert counts == {"completed": 1, "resumed": 1, "total": 3}
assert created == [cases[1].key] and errors == []
print(created[0])
```

预期输出 `smolvla_standard_libero_spatial_t0_s42_i2`。把 `available` 换成空集合重新执行，会选中 `i1`。在仓库的 `tests/test_study.py`、`tests/test_study_store.py` 中还能查看失败和损坏归档的测试。

## 从 Python 调用已有功能 {#api}

外部程序通过 `from src.vla_manipulation.api import …` 访问公开接口。导入不会自动解析 CLI 或初始化平台。直接调用 GPU 功能时，在同一进程先运行 `launchers.download.configure_runtime()`，资源安装仍走 `main.py download`。不要从 `_wiring` 导入私有组装函数。

以下代码在开发环境中可运行，用解释器直接查看当前导出的函数名和参数，不加载策略或发起训练。

```python
from inspect import signature

from src.vla_manipulation import api

for name in sorted(api.__all__):
    print(name, signature(getattr(api, name)))
```

| 函数 | 输入和返回值 | 限制与示例 |
| --- | --- | --- |
| `prepare_training()` | 返回设备、预留回合、模型、示范、检索和视觉骨干自检结果 | 环境已安装才可用。含下载、仿真和预测，[安装器](../../deployment/index.md#resources)会自动调用 |
| `run(command, device=None)`、`verify(first, second)` | `setup` 或 `eval` 返回单次运行摘要。`verify` 接受编号字符串，返回差异 | [单回合](./baseline.md#verify)，使用 `runs_dir` |
| `describe_model()` | 本地快照的文件摘要、处理器和张量分组 | 依赖现有快照，[核对版本](./policy.md#核对权重和处理器) |
| `study(development=False, limit=None, plan=False)` | 返回基准清单或执行计数 | 仅 `plan=True` 为预览，开发清单单独设 `development=True` |
| `prepare_data(check=False)` | 下载和解码，或检查清单与数组 | 只读须传 `check=True`，见[数据准备](./dataset.md#check) |
| `train(resume=False, until=None)`、`check_act(run)` | 训练到绝对更新步，返回训练摘要。`check_act` 校验最终权重，返回入选记录 | [训练与恢复](./act.md#resume) |
| `ablate(run=None, development=False, limit=None, plan=False, curve=False)` | 预览、候选回放、联调或正式对照 | 执行需训练编号。`curve=True` 同时要求开发模式且不能设 `limit` |
| `reproduce(through="controlled", plan=False)` | 返回预算或逐段核验结果 | [各阶段依赖](../usage/reproduction.md#start)，默认会执行实验 |
| `audit(directory, progress=False)` | 输入批次 `Path`。只读核验，返回完成量或完整统计 | 半成品用 `progress=True`，见[核验样本](../usage/reproduction.md#inspect) |
| `check_language()`、`check_schedule(directory)` | 分别检查训练指令候选库和已完成的四套件开发记录，返回诊断与摘要 | 前者需示范清单和编码器，后者读 `dev_…` 的完整回合包。见[两项改进](../experiments/improvement.md) |
| `export_model(run, folder)`、`smoke(folder, group)`、`serve(folder, group, source, sink)` | 导出包、回放预留回合或通过文本流收发动作 | 文件夹传 `Path`，流式请求逐行重置与预测。见[推理示例](./policy.md#推理包与最小验证) |
| `track(kind, source, online=False)` | 从已保存的实验来源生成标量与回执 | 受 `swanlab.yaml` 的 `mode` 控制。见[补传](../../deployment/tracking.md#从归档复算) |
| `figures(root, study)`、`media(source, development=False)` | 按实验编号生成图表及回放索引 | 需要完整归档及分析依赖，见[离线产物](#artifacts) |

## 从完整归档生成图表与回放 {#artifacts}

原始视频在每个回合结束时生成。跨策略关键帧、配对差值和训练曲线还需要其他回合及检查点。以下代码仅处理已有实验数据，使用配置指定的输出目录。请在拥有完整归档的环境中运行，先通过 [audit](../experiments/protocol.md#读取自己的归档) 确认批次完整。

```python
from configs import paths
from src.vla_manipulation.api import figures, media

root = paths.archive_dir
batches = sorted((root / "studies").glob("controlled_*/plan.json"))
for plan in batches:
    print(plan.parent.name)
```

在同一个解释器中将 `CONTROLLED_ID` 换成刚刚确认的完整 `controlled_…` 编号。根目录必须同时有 `studies/` 和 `training/`。如果只需要从完整受控批次导出视频，可以只调用 `media`。

```python
study_id = "CONTROLLED_ID"
source = root / "studies" / study_id
index = figures(root, study_id)
print(paths.figures_dir / study_id, sorted(index["files"]))
summary = media(source)
print(paths.media_dir / study_id, summary)
```

- `figures` 检查基准、受控计划、训练签名和最终验证选择，每个候选必须唯一对应一组开发回放。结果包括 `evaluation.md`、`episodes.csv`、按回合的 JSONL、训练与统计 JSON、六张图和 `figures.json` 文件摘要索引。
- `media` 读取同初态的完整受控包，写出 `media.json`、`candidates.json`、关键帧、短片与措辞诊断。`matched_improvement=false` 表示没有选出符合条件的同指令改善对，不能用不配对的视频代替。
- 只有完整四回合 `dev_…` 时用 `media(dev_path, development=True)` 生成开发预览。不要和受控结果合并。同名输出字节不同会报冲突，先核对源数据、依赖和目录，保留原件。

### 图表的读法与字体

热图色标固定为 0–100%，每格对应 30 个回合。训练总损失全为正时使用对数轴，滑动均值在第 100 步首次出现。圆环标出验证集 L1 最小的权重，开发成功率仅用于诊断。

成功率和控制频率的三个分图共用横轴范围。每行空心点自上而下对应评测种子 42、43、44，菱形为等权均值。横线连接种子最小值与最大值，不表示置信区间。消融图先在同一初态内作差，符号区分工况。延迟图先按种子取中位数和 P95，再分别求均值。

统计图和回放字幕优先使用系统中文字体，如 Noto Sans CJK SC、思源黑体或苹方。缺少支持的字体时使用英文。原始指令、日志键与素材索引不翻译。可在启动分析的 Python 环境中检查可用字体。

```python
from src.vla_manipulation.infrastructure.reporting.typography import chinese_font

face = chinese_font()
print(face.name if face else "English")
```

安装字体后重启解释器再绘图。字体版本会影响输出摘要。需要更换排版时，请将分析输出指向新目录，保留已登记的旧版索引。

## 改代码后怎么验证 {#tests}

| 修改点 | 先看实现 | 优先运行的测试文件，都在 `tests/` |
| --- | --- | --- |
| 增加训练参数或入口 | `configs/`、`launchers/args/`、`cli.py`、`api/_wiring.py` | `test_config.py`、`test_cli_steps.py`、`test_readme.py` |
| 修改动作或结束规则 | `domain/policy/` 与 `use_cases/evaluation/episode.py` | `test_episode.py`、`test_schedule.py`、`test_rollout.py` |
| 调整数据划分或优化 | `domain/learning/` 与 `use_cases/training/` | `test_dataset.py`、`test_training.py`、`test_bundle.py` |
| 调整归档、分母或配对方式 | `infrastructure/storage/` 与 `domain/evaluation/` | `test_study_store.py`、`test_audit.py`、`test_metrics.py`、`test_pairs.py` |
| 修改复跑或日志 | `infrastructure/runtime/`、`infrastructure/reporting/` | `test_reproduction.py`、`tests/swanlab/` |

在开发机安装开发依赖后执行下面的检查，文档构建使用 Node.js 22 或更新版本。新加入的入口还要同步[命令表](../usage/commands.md)与 README。需要真实模型的渲染、训练和评测另在目标 GPU 验证。

```bash
uv run --no-sync ruff check .
uv run --no-sync ruff format --check .
uv run --no-sync pytest -q
npm --prefix docs ci
DOCS_BASE=/VLA-Manipulation/ npm --prefix docs run docs:build
```

## 修改和预览项目文档 {#site}

在仓库根目录执行上一节的 `npm --prefix docs ci` 后，可选下面两种预览方式。两者都使用 VitePress 默认主题。浏览器打开终端打印的地址，结束时按 Ctrl+C。

| 要检查的内容 | 在根目录执行 | 预期结果 |
| --- | --- | --- |
| 边写边看 | `npm --prefix docs run docs:dev` | 从 `/` 进入首页。保存 Markdown 后浏览器会自动刷新 |
| 复核发布路径 | 执行上一节的构建命令，再运行 `DOCS_BASE=/VLA-Manipulation/ npm --prefix docs run docs:preview` | 从 `/VLA-Manipulation/` 进入。预览读取上一次构建的文件，更新内容后需重新构建并重启预览 |

1. 运行原理、接口和实测写进 `docs/project/`，主机、存储和日志配置写进 `docs/deployment/`。新增页面时，在分区的 `index.md` 和[站点配置](https://github.com/NayukiChiba/VLA-Manipulation/blob/main/docs/.vitepress/config.mts)的 `sidebar` 中按同一顺序添加入口。跨页引用用相对路径，常用章节保留已有锚点。
2. 打开[基线控制循环](./baseline.md#eval)，确认页面展示的代码仍与源码一致。以 `<<<` 引入的片段在构建时从仓库读取。新增这类引用时，对照[文档发布工作流](https://github.com/NayukiChiba/VLA-Manipulation/blob/main/.github/workflows/docs.yml)的路径过滤器，让源文件变更也能触发构建。
3. 在预览站搜索 `act data` 和“夹爪”，点击结果检查标题和锚点。打开[原始回放](../experiments/sample.md#compare)，定位到第 95 步，左侧应停在第 83 帧，右侧显示第 95 帧。若页面能打开但视频缺失，检查构建和预览的 `DOCS_BASE` 是否一致以及媒体文件是否已纳入 Git。
4. 提交 Markdown、配置或必要的样本文件。`docs/.vitepress/dist/` 是生成目录。拉取请求执行构建检查，合入 `main` 后由 GitHub Actions 发布到 Pages。
