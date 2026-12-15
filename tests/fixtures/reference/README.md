# 换机后离线核对实验

在仓库根目录运行以下命令。只需 Git 和 uv，无需显卡、模型、示范或账号。

```bash
uv sync --locked --inexact
VLA_EPISODES_DIR=tests/fixtures/episodes uv run --no-sync python main.py baseline verify smolvla_libero_spatial_s42_20261214T153544449552Z smolvla_libero_spatial_s42_20261214T153657015265Z
uv run --no-sync pytest -q tests/test_reference.py
```

- 两次独立的 T4 开发回合使用初态 0，均在第 77 步成功。预期 `same_video` 为真，`first_different_step` 为空。两份 `result.json` 保留各自的运行编号和耗时。可直接观看[第一次](../episodes/smolvla_libero_spatial_s42_20261214T153544449552Z/episode.mp4)和[第二次](../episodes/smolvla_libero_spatial_s42_20261214T153657015265Z/episode.mp4)回放。
- 4090 D 的[基准清单](benchmark_b6ca1929ef97b1f5/plan.json)含 1,200 个回合。仓库只附清单中首个回合的原始归档，供调试视频、动作和校验程序。预期 `verified` 为 1、`errors` 为 0。这个数字表示样本覆盖量，完整进度须在实验归档上查询。T4 记录独立保存。

| 参考文件 | 用途 |
| --- | --- |
| [smolvla.json](smolvla.json) | 核对模型版本、张量、处理器、分词和文件摘要 |
| [dataset.json](dataset.json) | 核对训练 131 条和验证 34 条的示范划分，来源见 [项目来源与许可](../../../README.md#第三方来源与许可) |
| [language.json](language.json) | 查看指令检索的正负例和实际输入，可对照 [SwanLab 开发记录](https://swanlab.cn/@NayukiChiba/VLA-Manipulation/runs/reoxyum8) |
| [schedule.json](schedule.json) | 查看四个开发回合的动作块触发记录 |

在本目录运行 `shasum -a 256 -c SHA256SUMS`，或在 Linux 上用 `sha256sum -c SHA256SUMS`。在仓库根目录也可以运行 `uv run --no-sync pytest -q tests/test_reference.py`。完整训练状态和评测归档的迁移见[运行与复现](../../../docs/project/usage/reproduction.md)。
