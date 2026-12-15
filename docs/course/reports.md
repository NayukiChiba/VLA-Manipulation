---
search: false
---

# 论文与素材索引

终稿题目为《面向自然语言指令泛化的轻量级视觉语言动作模型仿真复现与改进》。阶段稿和署名终稿由独立私有论文仓库维护。项目代码负责保存实验、复算和生成素材。下表区分每次要交的文件和准备终稿所需的中间材料。

| 阶段 | 在论文仓库运行 | 写入或保留的内容 |
| --- | --- | --- |
| [单回合验证](./plan/environment.md) | `make progress` → `build/progress.pdf` | 1 页。列出环境、权重来源、回合编号、复跑差异与疑问 |
| [基线评测与方案](./plan/baseline.md) | `make proposal` → `build/proposal.pdf` | 基线结果与 1–2 页方案书。给出失败证据、文献依据与收益假设 |
| [消融实验](./plan/experiments.md) | 锁定实验数据与视频 | 保留归档、统计底表、媒体索引及核验记录 |
| [最终提交](./plan/submission.md) | `make final` → `build/final.pdf` | 12–20 页，附录另计。随包另交演示文件与单页评测表 |

## 独立编译

只在私有论文仓库根目录运行上表的 `make` 目标。需要 GNU Make、带中文支持的 TeX Live、XeLaTeX、latexmk 和 BibTeX。使用 WHUExperiment 类和 GB/T 7714 顺序编码参考文献。个人信息从本地署名文件读取。

1. 按阶段准备对应数据。方案阶段可直接读取[基线表](./plan/baseline.md#table)和联调回放。下面的正式 `figures` 与 `media` 接口需要受控实验已经完成。
2. 导入已登记的图片、数据表和视频，给每张图表设置编号和题注，在正文中逐一引用。在附录写入[素材与回合对照](#素材登记)。
3. 运行该文稿的编译目标，打开生成的 PDF。核对页数、署名、目录、悬空引用、文献编号、图中文字、视频嵌入与附录。若编译失败，先看第一处缺文件或未定义引用，再检查素材批次和文献键。
4. 把核对后的三份署名稿放在 `outputs/course/reports/`。终稿 `final.pdf` 另嵌入三个 MP4 文件作为附件，逐个提取并与 `videos/` 下的同名文件比较 SHA-256。普通浏览器可能不显示附件，可直接打开独立视频。公开仓库不存放署名稿、私有论文源码或个人配置。

## 从论文定位实验

| 章节 | 读者应当能复核的问题 | 引用与证据 |
| --- | --- | --- |
| 摘要、引言与相关工作 | 问题适用于哪些任务，已有方法解决到哪一步 | 引用[讲义与课程论文](./requirements/references.md#lectures)，结合[论文对照表](../project/experiments/reading.md)和[基座来源](../project/experiments/references.md)核实具体论断 |
| 方法 | 模型接收什么，预测几步，如何接入控制器，什么情况下改写或缩短动作 | 对照[七项技术要素](./requirements/technical.md#method)，查[策略接口](../project/control/policy.md)、[两项改进](../project/experiments/improvement.md)与 `plan.json`。说明所采用进阶技术的文献依据和实现位置 |
| 数据与训练 | 哪些权重由本项目更新，如何划分示范和选模 | [示范清单](../project/control/dataset.md#reference)、[ACT 选择规则](../project/control/act.md#选择规则)、训练索引和权重摘要。明确区分上游训练与本次推理 |
| 实验与结果 | 分母、初态、指标单位、比较对象、波动范围是否一致 | [协议](../project/experiments/protocol.md#统计口径)、`benchmark.json`、`controlled.json`、`episodes.csv`、`history.json`、`curve.json` |
| 失败、结论与局限 | 改善和退步分别发生在哪些场景，代价如何 | 同指令配对回放、[不同措辞诊断](#wording)、延迟与频率、无法判定的反例。四任务消融只解释该子集 |
| 附录与声明 | 如何从图号定位到原始实验并复算 | 超参数、依赖和提交号、复现步骤、素材与实验编号对照表。组队注明分工，按[学术规范](./requirements/submission.md#integrity)在报告末尾说明 AI 工具和用途 |

引用课程讲义时核对原文中的版本、页码和所支持的观点。作业原件点名的 36 项工作、论文库的 45 篇目录和项目补充阅读分别登记。没有取得原文或未核对目录的条目，不能仅凭标题填入页码或假定属于论文库。引用上游数字时标明表号、协议、版本与来源，项目实测另列。

## 素材登记

建议先为每项结论建立一行记录，再决定图号。课程要求见[报告结构](./requirements/submission.md#report)和[图像与视频](./requirements/submission.md#media)。按要求将演示材料嵌入 PDF，并保留独立文件。视频另附代表帧与文件定位，方便不支持播放的阅读器查看。

| 图号或视频号 | 文件名 | 运行编号 | 条件与种子 | 回合、帧或时间区间 | 原始记录 |
| --- | --- | --- | --- | --- | --- |
| 图 5.3 | `training.png` | `act_0cd7513d71a8e9e0` | 训练种子 42 | 更新 1–8,000 步 | `history.json` |
| 图 5.6 | `ablation.png` | `controlled_a60cf65e0bcb4f72` | 3 条件、42 / 43 / 44 | 每格 60 个配对初态 | `controlled.json` 的 `contrasts` |
| 视频 1、2 | `baseline_failure.mp4`、`improved_success.mp4` | 同上 | 改写，种子 42 | `libero_10` 任务 0 初态 31，分别 26.05 秒和 13.75 秒 | `media.json` 的 `videos` |
| 视频 3 | `long_horizon.mp4` | 同上 | 标准，种子 42 | `combined_standard_libero_10_t0_s42_i32`，18.65 秒 | `media.json` 的 `videos` |

终稿共 30 页，参考文献结束于 PDF 第 20 页。附录登记素材和复现路径，末页说明工具使用情况。完整的 16 张图和 3 段视频见 `figures/`、`videos/`。从 `evidence/figures.json` 和 `evidence/media.json` 追溯统计输入及关键帧。

## 选定归档与分析环境 {#inputs}

以下 Python 片段按顺序在**项目代码仓库根目录、同一个 Python 会话**执行。可在已有归档的 CPU 开发机上操作，无须启动模型。使用本地默认虚拟环境时，可先补齐绘图和编码依赖。

```bash
uv sync --locked --inexact --extra analysis
```

本次单卡评测的基准与受控批次来自不同提交。在首次导入配置前，按[已登记归档](../project/usage/reproduction.md#paired-archive)选择 `VLA_EXPERIMENT=paired_archive`。复算自己新跑的同版本批次时沿用实际配置。制图前按[图表的读法与字体](../project/control/architecture.md#图表的读法与字体)核对中文字体。图内保留实际输入的英文指令，图注另写工况、样本量、单位和统计方法。

确认 `paths.archive_dir` 指向含 `eval/` 和 `training/` 的归档根。若从云端复制，先按[迁移说明](../project/usage/reproduction.md)核对目录与清单签名。下例列出可选目录，在提示处输入本轮登记的完整 `controlled_…` 目录名。它应与[冻结记录](./plan/experiments.md#freeze)一致。

```python
from configs import paths
from src.vla_manipulation.api import audit, figures, media

root = paths.archive_dir
eval_dir = root / "eval"
available = {p.name: p for p in eval_dir.glob("controlled_*") if p.is_dir()}
print(root, sorted(available))
study = input("受控清单目录名 ").strip()
source = available[study]
status = audit(source, progress=True)
print(status)
assert status["verified"] == status["total"] == 900
assert status["complete_blocks"] == 60
```

若列表为空，检查当前平台和备份层级。`KeyError` 表示输入值不在列表中。清单不全时查 `next` 和 `errors`，按[归档异常处理](../project/experiments/protocol.md#读取自己的归档)补齐后再生成。重复生成时，目标文件与已有内容不同会拒绝覆盖。保留原件，先查版本和原始数据。

## 单页评测与统计图

`figures(root, study)` 接受归档根与受控**目录名**。它会匹配同一轮基准、训练和四份开发曲线。缺少其中任何一项都无法完成完整统计图。来源校验在 `infrastructure/reporting/figures.py`，单页表与回合明细在 `domain/reporting/report.py`。

| 相对于 `root` 的输入 | 检查内容 |
| --- | --- |
| `eval/controlled_…/` | 900 个回合与完整配对，读取选定 ACT 的运行编号、训练签名与统计量 |
| `eval/benchmark_…/` | 对应版本的 1,200 个基准回合，完整签名与执行提交匹配 |
| `training/act_…/` | `plan.json`、`step_08000.json`、`result.json` 的签名、训练历史、验证记录、选模结果一致 |
| `eval/curve_2000_…/` 等 | 2,000 至 8,000 步每隔 2,000 步各有一份匹配的开发清单。每份有 4 个 ACT 回合，`pilot_…` 不能替代 |

接续[选定归档](#inputs)的会话执行。打印输出目录、已选训练编号、统计文件名，保留 `figures.json` 作为索引。

```python
index = figures(root, study)
charts = paths.figures_dir / study
print(charts, index["act"]["run"], index["curves"])
print(sorted(index["files"]))
```

| 默认输出 `outputs/figures/<受控清单名>/` | 阅读方法 |
| --- | --- |
| `evaluation.md` | 1 行完整基准和 15 行受控实验。各列按种子 42、43、44，B 每种子 400 个回合，C 每组每条件每种子 20 个。小数保留三位，成功步数缺失用横线 |
| `episodes.csv` | 2,100 行正式回合数据。通过 `signature` 和 `key` 定位 ZIP，按 `condition`、`group`、`seed` 筛选时同时固定清单 |
| `baseline.jsonl`、`paired.jsonl` | 逐回合摘要，用于核查统计与回放出处。原始控制轨迹仍在 ZIP |
| `benchmark.json`、`controlled.json` | 套件、任务与总体的未舍入值，受控结果另含六项配对差值和交互项 |
| `history.json`、`validation.json`、`curve.json` | ACT 的更新历史、验证集 L1、开发回放成绩 |
| `training.png`、`benchmark.png` | ACT 损失、最近 100 步均值、选模与开发成功率，以及 SmolVLA 的全套件 40 任务成绩 |
| `success.png`、`ablation.png` | 相同 60 个任务初态下的五组策略与差分对照，区分均值、种子范围和百分点 |
| `frequency.png`、`latency.png` | 端到端频率与按动作块计的中位、P95 延迟。核对图中单位 |

六张统计图均为 1920×1080。`training.png` 的阶段成功率每点仅 4 个开发回合。它描述 ACT 训练过程，不能据此推断 SmolVLA 微调效果。课程对这一路线的说明见[答疑](./requirements/faq.md#finetune)。

## 从回合包导出关键帧与视频

`media(source)` 接受完整受控清单**目录路径**。接续[选定归档](#inputs)的会话运行。它只读取归档、解码和编码视频。选样规则见 `domain/reporting/media.py`，帧与字幕处理见 `infrastructure/reporting/rollout_media.py`。

```python
summary = media(source)
clips = paths.media_dir / study
print(clips, summary)
if not summary["matched_improvement"]:
    print("缺少同指令、同条件的失败与成功对，核对候选表")
```

| 默认输出 `outputs/figures/media/<受控清单名>/` | 如何选取与复查 |
| --- | --- |
| `figures/frames_standard.png`、`frames_paraphrase.png`、`frames_lighting.png` | 每条件一张 1920×1280 图。优先基座失败、干预成功，其次退步、共同成功、共同失败。各类内依次查组合、仅语言、仅调度，再按套件、任务、种子、初态排序 |
| `figures/frames_regression.png` | 有退步对时额外生成。正文讨论改善时一并检查该反例 |
| `videos/baseline_failure.mp4`、`videos/improved_success.mp4` | 依次查改写、标准、降光中的同指令改善对。没有匹配时不生成这两段，`matched_improvement` 为 `False`，如实记录素材缺项 |
| `videos/long_horizon.mp4` | 从 `libero_10` 的非 ACT 轨迹中按成功、原始视频摘要与成败对不同、标准条件、组合策略的优先顺序选择，再按键排序。根据实际终止原因撰写说明 |
| `candidates.json`、`media.json` | 前者存候选与胜负方向，后者存最终选取、来源回合、指令、视角或时间及 SHA-256 |

关键帧每行独立取首帧、约三分之一、约三分之二和末帧。先看标注步号，两行同一列的仿真时刻可能不同。视频保留全部帧，以 1280×800 画布叠加原始指令和仿真时间。编码器会回读校验 H.264、尺寸、帧率与帧数。仍需人工播放，确认字幕可读、动作明确、单段不超过 30 秒。

仅预览基线开发回合时，将 `eval/dev_…` 目录作为 `Path` 传给 `media`，并设 `development=True`。该目录应含初态 46 的四个套件回放。此入口不接受 `pilot_…`，也不会输出正式对照。开发预览含四张双视角图和 Object 视频。以 280 步超时为例，含第 0 帧共 281 帧，在 20 Hz 下时长为 14.05 秒，末帧标记 14.00 秒。

### 基座对指令措辞的敏感性 {#wording}

正式导出另写 `diagnostics/wording.json`。它固定 SmolVLA 和标准光照，对照原句与等义改写。先核对物理状态和两路首帧，再按套件、任务、种子和初态排序。四个套件各 15 对，共 60 对。每一对都能查到指令、回合键、成功标记、终止原因、步数和源视频摘要。

| 方向 | 原句 | 改写 |
| --- | --- | --- |
| `loss` | 成功 | 失败 |
| `gain` | 失败 | 成功 |
| `both_fail` | 失败 | 失败 |
| `both_success` | 成功 | 成功 |

复查时按表中前三行顺序取首个可用样本。若两种措辞全部成功，`example` 为空且不生成失败图。否则在 `diagnostics/` 对照 `standard.png` 和 `paraphrase.png`，每张各含外部相机和腕部相机的四帧。这组图使用不同指令，只用于分析措辞敏感性。第 4.4 节的改善视频需要同指令、同工况下的两组策略。

按步号回查完整视频，报告最早有证据支持的偏差和时间，例如接近其他罐头、手爪在目标旁闭合或放置时越过篮沿。超时仅表示用尽预算。若遮挡或画面间隔使原因无法确定，明确标注无法判定。

## 核对索引与源回合 {#verify}

在同一会话生成统计图和正式视频后，运行以下代码。先核验每个输出文件的摘要，再把视频索引映射回 `episodes.csv` 中同一清单的回合。检查通过只说明这些文件和记录相符，材料是否齐全仍要按[最终提交表](./plan/submission.md#materials)核对。

```python
import csv
import json
from hashlib import sha256

index = json.loads((charts / "figures.json").read_bytes())
assets = json.loads((clips / "media.json").read_bytes())
assert index["controlled"] == assets["signature"] == status["signature"]
for name, digest in index["files"].items():
    assert sha256((charts / name).read_bytes()).hexdigest() == digest

with (charts / "episodes.csv").open(encoding="utf-8", newline="") as stream:
    rows = list(csv.DictReader(stream))
assert len(rows) == 2100
lookup = {(r["signature"], r["key"]): r for r in rows}
assert len(lookup) == len(rows)
for category in ("figures", "videos"):
    for item in assets[category]:
        file = clips / category / item["file"]
        assert sha256(file.read_bytes()).hexdigest() == item["sha256"]
        sources = item["sources"] if category == "figures" else [item["source"]]
        for record in sources:
            row = lookup[assets["signature"], record["key"]]
            assert row["video_sha256"] == record["source_sha256"]
            print(file.name, row["key"], row["condition"], row["seed"], row["reason"])
```

若索引签名冲突，先查目录名与原始 `plan.json`。若只有某个文件的摘要变化，核对备份和复制过程，避免重新编码后继续沿用之前的索引。以上产物仍保存在各自分析目录。最后将选定文件整理到[交付目录](./plan/submission.md)，并在终稿中复核每处引用。

[返回课程目录](./index.md)
