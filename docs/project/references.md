# 研究依据与软件来源

本页区分论文方法、软件实现和可下载资产。按视觉、语言、动作和更新节奏比较各项工作，见[论文四维对照](./reading.md)。课程全部主题见[讲义索引](../course/requirements/references.md)。

## 核心论文

| 原文 | 阅读重点 | 项目对应内容 |
| --- | --- | --- |
| [SmolVLA](https://arxiv.org/abs/2506.01844) | 轻量视觉语言骨干、动作专家与异步执行 | 官方基座推理，区分预测与执行长度 |
| [LIBERO](https://arxiv.org/abs/2306.03310) | 不同知识迁移问题如何组织成任务套件 | 四套任务及子集评测边界 |
| [ACT](https://arxiv.org/abs/2304.13705) | 从示范预测动作序列 | 训练非语言对照，明确任务变化 |
| [Hi Robot](https://arxiv.org/abs/2502.19417) | 复杂指令和底层技能之间的分工 | 启发上层检索与约束检查 |
| [TraceVLA](https://arxiv.org/abs/2412.10345) | 轨迹如何提示时空变化 | 对照阅读，当前不引入额外轨迹输入 |

## 软件、数据与权重

| 来源 | 使用边界与登记 |
| --- | --- |
| [LeRobot](https://github.com/huggingface/lerobot) · [评测文档](https://huggingface.co/docs/lerobot/libero) | 训练、推理和仿真适配，上游代码标注 Apache-2.0。保存安装版本和提交 |
| [LIBERO](https://github.com/Lifelong-Robot-Learning/LIBERO#license) · [MuJoCo](https://github.com/google-deepmind/mujoco#license-and-disclaimer) | LIBERO 上游代码为 MIT，原始数据标注 CC BY 4.0。MuJoCo 源码为 Apache-2.0。另记实际使用的实现分支、版本和任务定义 |
| [lerobot/smolvla_libero](https://huggingface.co/lerobot/smolvla_libero) · [训练配置](https://huggingface.co/lerobot/smolvla_libero/blob/main/train_config.json) | 模型卡标注 Apache-2.0。已使用 LIBERO 数据训练，不能据此主张从未见过这些任务 |
| [lerobot/libero](https://huggingface.co/datasets/lerobot/libero) | 数据卡标注 Apache-2.0，列出 40 个任务、1,693 条示范。记录本次实际使用的子集和修订号 |

以上为选型依据。LeRobot 转换版数据卡和 LIBERO 原始数据的许可标注不同，归档时保留两处来源、署名和处理说明。[复核包来源清单](https://github.com/NayukiChiba/VLA-Manipulation/blob/main/SOURCES.md)列出实际使用的提交、处理器、依赖、许可声明和文件摘要。分发前按实际文件逐项核对。不得将上游发布值填入本项目结果表。
