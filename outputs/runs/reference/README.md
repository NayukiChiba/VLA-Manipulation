# 可跨平台核对的预实验记录

仅收录小型匿名记录，供换机开发时比对配置和摘要。Colab T4 的开发回合不计入 AutoDL 正式分母。实际运行目录、原始示范、训练检查点与缓存不在本目录的 Git 白名单内。

| 文件 | 来源与用途 |
| --- | --- |
| `baseline-first.json`、`baseline-repeat.json` | 两次独立的基线单回合验证的结果文件，含命令、代码版本、环境和回放摘要。初态 0，两次均在第 77 步成功 |
| `smolvla.json` | 固定快照的张量、处理器、分词和 SHA-256 记录 |
| `dataset.json` | 四任务的示范划分清单。训练 131 条，验证 34 条。数据归属、变换与许可见 [SOURCES.md](../../../SOURCES.md) |
| `language.json` | 训练原句检索的开发集检查，保留正负例和实际输入。对应 [SwanLab 开发记录](https://swanlab.cn/@NayukiChiba/VLA-Manipulation/runs/reoxyum8) |
| `schedule.json` | 四个开发回合上的动作块触发回放，只用于核对调度逻辑 |

在本目录执行 `shasum -a 256 -c SHA256SUMS`。Linux 也可用 `sha256sum -c SHA256SUMS`。核对通过只说明记录与提交时一致。验证完整回放仍需原始归档。准备训练应重新执行[环境和数据检查](../../../docs/deployment/local-gpu.md)，不要将此处的摘要复制到缓存目录冒充完整数据。
