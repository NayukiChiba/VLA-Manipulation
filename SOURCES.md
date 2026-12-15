# LIBERO 复现实验的来源与使用范围

本清单配合[项目代码](https://github.com/NayukiChiba/VLA-Manipulation)、同一提交的 `uv.lock` 和 `configs/` 使用。它说明实验如何引用外部资产，不代表正式评测已完成。实验指标与模型选择以校验通过的原始记录为准。

## 模型

| 来源及固定版本 | 实验用途 | 来源声明 |
| --- | --- | --- |
| LeRobot [smolvla_libero](https://huggingface.co/lerobot/smolvla_libero/tree/1611e7bf8e0769ca05e39c7604fdee32a96dd82d) | [SmolVLA](https://arxiv.org/abs/2506.01844) 冻结推理，沿用上游预处理、状态和动作统计。上游已使用 LIBERO 训练 | 模型卡 Apache-2.0 |
| Hugging Face TB [SmolVLM2-500M-Video-Instruct](https://huggingface.co/HuggingFaceTB/SmolVLM2-500M-Video-Instruct/tree/4cde9d208e19519c36917aa170fffc7e381aa0ad) | 视觉语言骨干配置与分词器 | 模型卡 Apache-2.0 |
| Sentence Transformers [all-MiniLM-L6-v2](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/tree/1110a243fdf4706b3f48f1d95db1a4f5529b4d41) | 英语改写与训练指令的相似度检索，冻结编码器 | 模型卡 Apache-2.0 |
| TorchVision 0.29.2 [ResNet-18](https://docs.pytorch.org/vision/stable/models/generated/torchvision.models.resnet18.html) | 以 `ResNet18_Weights.IMAGENET1K_V1` 初始化 [ACT](https://arxiv.org/abs/2304.13705) 图像编码器，再与策略一同训练 | [代码为 BSD-3-Clause，预训练权重另受来源条款约束](https://github.com/pytorch/vision#pre-trained-model-license) |

SmolVLA 的 `model.safetensors` 在 Colab 读取的 SHA-256 为 `9a9f6413e42c0f332fccbce9a0dc796af2790f82cf002f791cdbf7e01e1afca8`。可用 `python main.py baseline describe` 对照。语言检索、约束检查和动作块执行长度由本项目控制，没有对 SmolVLA 更新梯度。ACT 不接收文本，按固定验证帧的动作误差选模。

## 示范与转换

- 原始示范来自 Liu 等人的 [LIBERO](https://arxiv.org/abs/2306.03310)。[原项目](https://github.com/Lifelong-Robot-Learning/LIBERO#license)对数据标注 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)，对代码标注 MIT。
- 使用 LeRobot 团队的 [LIBERO 转换版](https://huggingface.co/datasets/lerobot/libero/tree/a1aaacb7f6cd6ee5fb43120f673cebb0cfea7dd4)。该数据卡标注 Apache-2.0。保留两处署名与声明。
- 本项目按四套任务各自第 0 项的原始指令选出 165 条示范。按任务分层，种子 42，整条轨迹划分。训练集 131 条共 21,197 帧，验证集 34 条共 5,747 帧。解码两路 RGB，按帧对齐 8 维状态和 7 维动作，只从训练集计算状态与动作统计。无重标注。可用 `python main.py act data prepare` 重建。
- 划分清单 SHA-256 为 `aea898da314617bd4eb1551bfc54809db00eb8a3480499d02b589ef29b5fa212`。它标识划分与统计，不覆盖上游视频字节。轨迹分离不能证明测试任务对预训练模型未见。

## 实现与输出

[LeRobot 0.7.1](https://github.com/huggingface/lerobot) 提供策略和环境接口，代码为 Apache-2.0。仿真依赖 [hf-libero 0.1.6](https://pypi.org/project/hf-libero/0.1.6/)（MIT）、[robosuite 1.4.0](https://github.com/ARISE-Initiative/robosuite/blob/v1.4.0/LICENSE)（MIT）和 [MuJoCo 3.3.7](https://github.com/google-deepmind/mujoco#license-and-disclaimer)（源码 Apache-2.0）。[SwanLab 0.10.7](https://github.com/SwanHubX/SwanLab)（Apache-2.0）与训练代码共用项目环境，离线复算无需账号。现场训练和历史记录的上传方式见 [SwanLab 指南](docs/deployment/tracking.md)。

仓库保留两次开发回放、一个完整基准样本、配置摘要和[单任务示例](./docs/project/experiments/sample.md)。该示例包含同一基准批次 Spatial 任务 0 的 30 条数值摘要、初态 1 和 2 的原始视频及初态 1 的首末帧。原始示范、训练状态、外部权重和仿真资产库单独保存。完整复跑须按各自来源下载依赖。再利用权重或素材时请单独核对适用条款，不应将本项目的代码许可套用于全部资产。
