# 下载和复核

目前处于实验阶段。下述流程用于发布后的 `reproduction-v1` 及发布前的独立验收，当前尚无正式附件。训练及完整复跑见 [Colab 部署](../deployment/colab.md#reproduce)。

## 只用 CPU 复核

在发布标签对应的代码目录安装 Python 3.12 和 uv。轻量环境只读已保存的统计与视频，不加载模型或运行仿真。

```bash
uv sync --locked
uv run --no-sync python main.py download
uv run --no-sync python main.py verify
uv run --no-sync python main.py play --video baseline_failure
uv run --no-sync python main.py play --video improved_success
uv run --no-sync python main.py play --video long_horizon
```

已下载时可将安装命令改成 `python main.py download --file /path/to/vla-reproduction-v1.zip`，同目录需保留同名 `.zip.sha256`。目标为 `outputs/reproduction-v1/`。程序先核对整包 SHA-256、文件表和成员摘要，遇到不同内容的已有文件则保留原件并停止。桌面播放命令打开本地浏览器，无图形界面的机器直接查看输出中的 MP4 文件。

| 位置 | 用途 |
| --- | --- |
| `evaluation.md` | 按基准及子集列出各组的逐种子结果 |
| `records/baseline.jsonl`、`records/paired.jsonl` | 逐回合成功、耗时、调用次数和指纹。受控记录含初态、指令和图像摘要 |
| `records/figures.json`、`records/media.json` | 关联训练、评测与[图表、关键帧和视频](../course/reports.md) |
| `model/` | 验证选中的 ACT、示范划分及归一化信息。重新加载用[单回合命令](./policy.md) |
| `SOURCES.md` | 第三方来源、许可与复跑范围 |

无参数的 `verify` 核对训练选择和素材摘要，按清单重建 1,200 条基准及 900 条受控记录，重新计算成功率、完成步数、模型延迟、控制频率、配对差值与交互项，与未舍入结果和 Markdown 表逐项比较。公开摘要支持统计复算。逐步仿真日志、所有原始视频与训练恢复状态留在项目 Drive，二次核查环境成功判据需查看原包或重新执行实验。M1 的两份运行编号比对仍使用 `verify 第一次编号 第二次编号`。

## 维护者冻结材料

在同一主线工作区先完成 `export-model`、`verify-model`、`figures`、`media` 和文件来源核查。设置 `STUDY` 为正式受控清单名，逐条比对仓库根目录的 [SOURCES.md](https://github.com/NayukiChiba/VLA-Manipulation/blob/main/SOURCES.md) 与实际运行记录，特别核对 ACT 视觉初始化和上游示范的来源声明。执行下列命令会在 `outputs/release/<受控清单名>/` 生成独立复核包及其校验文件，并在本地安装复核。

```bash
python main.py freeze "$STUDY" outputs/course/model SOURCES.md
```

冻结命令只选取指定文件，不会上传附件或打包课程目录。发布前须独立复查代码及附件，排除姓名、学号、账号设置和私有路径。若缺少同指令失败与改进成功的成对视频，冻结会因缺文件停止。个人报告另存于本地交付目录。
