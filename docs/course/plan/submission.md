---
search: false
---

# 最终提交

**2027 年 1 月 23 日 23:59（北京时间）前**，由本人核对、打包并发送一个压缩包。课程规定[五类材料](../requirements/submission.md#deliverables)、演示文件夹和邮件格式。以下 `outputs/course/` 是本项目在本机整理私有材料的位置，不提交 Git。目录中的个人信息仅用于署名和交付。

```text
outputs/course/
├── README.md               # 阅读顺序和运行编号
├── code/README.md          # 仓库链接、发布标签与复现步骤
├── model/                  # 已选 ACT、处理信息、加载示例与输入输出说明
├── reports/                # final.pdf、progress.pdf、proposal.pdf
├── evidence/               # 逐回合数据、训练历史、素材索引与上游清单
├── figures/                # 统计图和关键帧 PNG
├── videos/                 # 带指令和时间戳的 H.264 视频
└── evaluation.md           # 单页评测清单
```

图表、素材、推理包与论文由不同入口生成，当前没有自动收集或发送步骤。先完成[数据与视频冻结](./experiments.md#freeze)，登记 `benchmark_…`、`act_…`、`controlled_…`、执行提交和 SHA-256，再从对应批次复制成品。

## 1　让复核者找到同一份代码 {#code}

1. 按[代码条款](../requirements/submission.md#code)选择完整工程目录或[公开仓库链接](https://github.com/NayukiChiba/VLA-Manipulation)。在 `code/README.md` 给出发布标签、安装入口和运行环境，在 `evaluation.md` 列出各阶段的实际提交号。若三个阶段使用不同版本，逐一标注。当前默认分支可能已经更新。
2. 保留 README、`pyproject.toml`、`uv.lock`、模块配置、源码和必要的数据准备说明，列出[示范来源与划分](../../project/control/dataset.md)、[权重来源与许可](../../project/experiments/references.md)、训练种子、评测种子、改写模板及超参数位置。涉及自采、清洗或重标注时，按[数据条款](../requirements/submission.md#model)附数据说明卡与预处理脚本。
3. 写明[安装步骤](../../deployment/index.md)、[完整运行入口](../../project/usage/commands.md#reproduce)、[断点恢复](../../project/control/act.md#resume)、[日志与迁移](../../project/usage/reproduction.md)及[推理接口](../../project/control/policy.md#本地进程推理接口)。正式流程要读取 Git 提交并检查工作区。只随包放源码快照时，另给出克隆和检出固定提交的办法。

## 2　导出被评测的权重 {#model}

在训练归档、示范清单和基座快照均可读的机器上，进入仓库根目录，激活环境。把 `ACT_RUN` 替换为受控清单 `plan.json` 中 `act.run` 的实际值。以下路径显式指定为相对仓库根目录的空目标目录。

```bash
python main.py act check ACT_RUN
python main.py act save ACT_RUN outputs/course/model
```

核对 `policy.json` 中的 `act.step`、`act.file` 和 `act.sha256` 与受控清单一致。将选中的 `.safetensors`、`manifest.json`、`policy.json` 一起保留。如果在训练机上导出，将这三个文件完整复制回本机交付目录。禁止从另一轮训练补同名文件。

**还要另附加载示例和说明。** `act save` 只写上述三份文件。说明中列出两路相机、8 维状态、7 维动作各维的含义与缩放、归一化方向、夹爪约定、指令模板与分词方式、训练步数和各策略触发条件。按[模型接口](../../project/control/policy.md#模型看到了什么)与[动作执行](../../project/control/policy.md#预测与执行)核对。公开 SmolVLA 和检索模型需按锁定版本另行准备，写清下载与加载入口。

本次在 `model/README.md` 提供可直接运行的加载示例。独立初态 47 上，ACT 和组合策略分别在第 89 和 79 步完成任务。在已准备 GPU 资源的项目根目录执行，交付文件应位于示例给出的相对位置。解压到其他位置时只改模型目录。验证阶段独占设备，避免干扰正式计时。

```python
from pathlib import Path

from configs import paths
from src.vla_manipulation.api import smoke
from src.vla_manipulation.launchers.download import configure_runtime

configure_runtime()
model = Path("outputs/course/model")
row = smoke(model, "act")
print(row["run_id"], row["reason"], row["steps"], row["metrics"])
print(paths.episodes_dir / row["run_id"] / "episode.mp4")
```

按[最小验证](../../project/control/policy.md#推理包与最小验证)回读预留初态 47 的 `result.json`、动作日志和视频。再验证组合策略时将组名改为 `combined`。记录程序是否完成和任务是否成功，两项分别判断。这些回合不加入正式分母。

## 3　核对报告、图片、视频与评测表 {#materials}

| 交付位置 | 来源与复核方法 |
| --- | --- |
| `reports/final.pdf` | 依照[论文索引](../reports.md#独立编译)编译署名稿。按[章节要求](../requirements/submission.md#report)核对 12–20 页，附录另计。检查讲义与论文引用、GB/T 7714、每张图表的编号和正文引用、失败案例、AI 使用说明及组队时的分工 |
| `figures/` | 从[统计图](../reports.md#单页评测与统计图)和[关键帧](../reports.md#从回合包导出关键帧与视频)中选取至少 8 张 PNG，每张至少 1280×720。五类内容逐项核查，见下方 |
| `videos/` | 至少 3 段 MP4 / H.264，每段至多 30 秒，画面均叠加指令和时间戳。核对基座失败、改进后同指令成功、长程任务。逐段播放，不能把改写前后两条指令充当同指令改善对 |
| `evaluation.md` | 取自 `paths.figures_dir/<受控清单名>/evaluation.md`。核对组别、配置、种子与指标原始值。对照[清单示例](../checklist.md#evaluation)检查排版、分母与缺失值。可另附对应 JSON 供核对未舍入值 |

按[演示材料规格](../requirements/submission.md#media)同时检查数量与内容。建议使用 `training.png` 展示 ACT 损失和阶段成功率，`success.png` 对比三个条件，三张 `frames_*.png` 各标明指令和工况、至少四帧，`ablation.png` 展示消融，`latency.png` 和 `frequency.png` 展示实时性。这组文件合计八张。ACT 曲线的适用范围见[课程答疑](../requirements/faq.md#finetune)。报告中嵌入演示材料，附录按[素材登记表](../reports.md#素材登记)对应到实验和回合。

## 4　解压验收与发送 {#send}

- [ ] 核对目录中没有 `.env`、密钥、令牌、个人机器路径、私有论文仓库副本、无关日志或临时文件。保留署名稿所需的个人信息。
- [ ] 在空目录解压，按随包说明定位固定代码、安装依赖和加载权重。验证上述开发回合，确认无须依赖原训练机上的绝对路径。
- [ ] 打开 PDF、评测表、每张图和每段视频。抽一项[配对差值](./experiments.md#pairs)复算，从附录回查对应回合。核对正文图表、独立文件和归档一致。
- [ ] 按[原件八项自查](../checklist.md#self-check)逐项核准。本人把材料打成 `学号-姓名-赛道A.zip`，邮件主题与文件名完全相同，包含 `.zip`。收件人按原件封面和第 6 页核对，正文附公开仓库链接。发送后保留回执。详见[命名与发送](../requirements/submission.md#send)。

[返回课程目录](../index.md)
