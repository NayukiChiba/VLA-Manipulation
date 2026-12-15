---
search: false
---

# 论文与素材索引

暂定题目为《面向自然语言指令泛化的轻量级视觉语言动作模型仿真复现与改进》。独立私有仓库维护三份可编译文稿。基线单回合已验证，正式统计和图号以完整归档为准。

| 阶段 | 编译与产物 | 写作重点 |
| --- | --- | --- |
| [单回合验证](./plan/environment.md) | `make progress` → `build/progress.pdf` | 1 页，环境、权重来源、回合记录、疑问 |
| [基线评测与方案](./plan/baseline.md) | `make proposal` → `build/proposal.pdf` | 1–2 页，基线表、失败分析、动机和收益假设 |
| [消融实验](./plan/experiments.md) | 锁定实验数据与视频 | 为终稿提供证据 |
| [最终提交](./plan/submission.md) | `make final` → `build/final.pdf` | 12–20 页，附录另计 |

## 独立编译

在论文仓库根目录运行 `make`。需安装 GNU Make、含中文支持的 TeX Live、XeLaTeX、latexmk 和 BibTeX。使用 WHUExperiment 类和 GB/T 7714 顺序编码参考文献。个人信息从本地署名文件读取。公开项目无需论文源码即可理解实验。

## 从论文定位实验

| 章节 | 对应证据 |
| --- | --- |
| 引言与相关工作 | [课程论文](./requirements/references.md)、[基座与上游来源](../project/references.md) |
| 方法 | [模型接口](../project/policy.md)、[改进规则](../project/improvement.md)、参数快照 |
| 实验与结果 | [评测协议](../project/protocol.md)、逐回合清单、ACT 训练日志、原始帧 |
| 讨论与局限 | 同指令失败与成功回放、反例、额外推理成本 |
| 附录 | 超参数、复现步骤、权重版本、图片与视频索引、AI 使用说明 |

## 素材登记

按[提交要求](./requirements/submission.md)准备损失、阶段成功率、三条件成功率、三套前后关键帧、消融和延迟共八张图。按原件要求在报告中嵌入演示材料，并保留独立视频文件。每段视频另配代表帧与文件定位，便于不支持视频播放的阅读器查看。

| 图号或视频号 | 文件名 | 运行编号 | 条件与种子 | 回合、帧或时间区间 | 原始记录 |
| --- | --- | --- | --- | --- | --- |
| 待登记 | 待采集 | — | — | — | — | — |


## 从回合包导出关键帧与视频

在已安装媒体依赖的项目环境中运行。以下 Python 接口只解码和编码已保存的视频，不调用模型。开发预览与正式素材保存在不同的 `outputs/figures/media/<清单名>/` 目录。正式导出前应完成[全量复核](../project/protocol.md)，将 `DEV_DIR` 和 `CONTROLLED_DIR` 分别设为开发及正式清单目录的绝对路径。

```python
import os
from pathlib import Path

from src.vla_manipulation.api import media

print(media(Path(os.environ["DEV_DIR"]), development=True))
print(media(Path(os.environ["CONTROLLED_DIR"])))
```

- 开发预览每个套件一张双视角图。Object 开发初态 46 在第 280 步超时，按 20 Hz 共 281 帧，视频时长 14.05 秒，末帧标记 14.00 秒。该样本只用于调试。
- 正式对照图在相同指令、初态和工况下各取两条轨迹。两行分别显示原始基座和登记的干预组。每行独立选首帧、约三分之一、约三分之二及结束帧，标注实际步号，列间不能假定时间相同。
- 每个条件内优先选原版失败且改进成功的回合，依次检查组合、仅语言和仅调度，再按套件、任务号、种子和初态排序。该条件无改善时依次选择退步、共同成功、共同失败。可用时另存一组退步图。
- 视频优先选指令改写，再查标准和降光条件。若不存在同指令的改善对，程序会返回 `matched_improvement=false`，明确保留素材缺项。长程视频优先选成功的标准条件组合策略。视频保留全部帧，字幕使用提交给系统的原始指令及仿真时间。
- 正式 `candidates.json` 记录全部候选和胜负方向。`media.json` 关联选定回合的实验编号、来源视频 SHA-256、视角、帧号与输出摘要。视频生成后逐帧回读核验 H.264、时长和尺寸。


### 基座对指令措辞的敏感性 {#wording}

同一次正式导出还会写出 `diagnostics/wording.json`。它固定 SmolVLA 和标准光照，比较原句与等义改写。先核对物理状态和两路首帧，再按套件、任务、种子和初态排序。四个套件各 15 对，共 60 对。每一对都能查到指令、回合键、成功标记、终止原因、步数和源视频摘要。

| 方向 | 原句 | 改写 |
| --- | --- | --- |
| `loss` | 成功 | 失败 |
| `gain` | 失败 | 成功 |
| `both_fail` | 失败 | 失败 |
| `both_success` | 成功 | 成功 |

复查时按表中前三行的顺序取首个可用样本。若两种措辞全部成功，`example` 为空且不生成失败图。否则在 `diagnostics/` 中对照 `standard.png` 和 `paraphrase.png`，每张各含外部相机和腕部相机的四帧。它们使用了不同指令，只用于分析措辞敏感性。第 4.4 节要求的改善证据另取自同指令、同工况的两组策略。

在 [基线评测与方案](./plan/baseline.md) 中记录两条回合键，按步号回查完整视频。报告最早有证据支持的偏差及其时间，例如接近其他罐头、手爪在目标旁闭合或放置时越过篮沿。超时只表示用尽步数。若遮挡、画面间隔或其他因素让原因无法确定，应写明无法判定。

## 单页评测与统计图

先确认 归档根下的 `studies/` 含完整基准、受控实验与四个验证权重的开发回放，`training/` 含同一轮 ACT 训练的配置、检查点索引与选模结果。`CONTROLLED_DIR` 应已按上一节设置。

```python
import os
from pathlib import Path

from src.vla_manipulation.api import figures

study = Path(os.environ["CONTROLLED_DIR"])
print(figures(study.parent.parent, study.name))
```

所有文件写到运行时本地 `outputs/figures/<受控清单名>/`。程序重新复核两套正式实验的样本和签名，检查 ACT 权重对应的验证记录及四份开发清单。文件已经存在且内容不同时拒绝覆盖。先以 `figures.json` 中的摘要检查完整性，再归入课程交付目录。

| 输出 | 阅读方法 |
| --- | --- |
| `evaluation.md` | 1 行完整基准和 15 行受控实验。每列按种子 42、43、44 依次给出原始结果 |
| `episodes.csv` | 每个正式回合一行，可按清单摘要和回合键定位原始归档 |
| `benchmark.json`、`controlled.json` | 逐任务、套件与总体的未舍入值，受控结果另含六项配对差值和交互项 |
| `history.json`、`validation.json`、`curve.json` | 更新历史、验证集 L1、初态 46 上每次仅四回合的控制曲线 |
| `training.png`、`benchmark.png` | 原始损失、最近 100 步均值、选模与开发成功率，以及全套件 40 任务成绩 |
| `success.png`、`ablation.png` | 相同 60 个任务初态的五组策略与差分对照，区分均值、种子范围和百分点 |
| `frequency.png`、`latency.png` | 端到端频率与按动作块计的中位、P95 延迟，图中标明单位 |

图表画布测试可在安装仿真依赖的 Colab 运行 `PYTHONPATH=. python tests/colab/test_charts.py`。测试只在内存中操作构造数据，没有可用于报告的实验产物。

[返回课程目录](./index.md)
