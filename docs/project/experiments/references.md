# 研究依据与软件来源

本页区分论文方法、软件实现和可下载资产。按视觉、语言、动作和更新节奏比较各项工作，见[论文四维对照](./reading.md)。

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

以上为选型依据。LeRobot 转换版数据卡和 LIBERO 原始数据的许可标注不同，归档时保留两处来源、署名和处理说明。[项目首页的来源与许可](https://github.com/NayukiChiba/VLA-Manipulation/blob/main/README.md#第三方来源与许可)列出实际使用的提交、处理器、依赖、许可声明和文件摘要。分发前按实际文件逐项核对。不得将上游发布值填入本项目结果表。

## 项目沿用和改变了哪些环节 {#scope}

| 环节 | 沿用的内容 | 本项目负责的内容 | 去哪里复核 |
| --- | --- | --- | --- |
| 任务和判分 | LIBERO 的场景、初态、原指令与目标谓词 | 初态分段、步数上限、种子、逐回合归档 | [目标碗与接触判据](../control/control.md#goal) · [评测协议](./protocol.md) |
| 预训练基座 | 公开 SmolVLA、分词器、归一化统计 | 两路图像与状态适配、同步执行前缀、延迟边界 | [输入及模型加载](../control/policy.md) |
| 示范对照 | LeRobot ACT 与 ResNet18 初始参数 | 任务选择、按轨迹划分、掩码、训练、验证和选模 | [示范划分](../control/dataset.md) · [更新顺序](../control/act.md#update) |
| 文本 | 预训练 MiniLM 句向量 | 从训练集选候选，用分数、领先幅度和解析约束接受或拒绝改写 | [约束与回退](./improvement.md#为什么高分仍可能保留原句) |
| 执行长度 | 基座一次给出的连续动作序列 | 根据动作幅度和夹爪符号提前结束前缀，随后重新观察 | [调度阈值](./improvement.md#阈值与边界) |
| 证据 | 模拟器返回的成功标志、物理状态与图像 | 记录双相机、动作与耗时，核对文件摘要，按种子汇总与配对比较 | [逐帧示例](./evidence.md) · [单任务底表](./sample.md#recompute) |

引用原论文时注明作者提出的方法。引用官方权重时同时注明具体快照。报告本项目的实验数值时给出执行提交、清单、实验条件和原始分母。第三方论文中的其他硬件、任务组合或推理方式不能替代这几项信息。

## 不下载模型也能核对版本 {#verify}

下面的代码只读当前配置和锁文件。先在仓库根目录激活[开发环境](../usage/quickstart.md#offline)。前五行显示资产修订前缀，后面列出适用依赖在 `uv.lock` 中的版本。它们表达当前检出的依赖约定。已经启动的旧批次应另查该回合的 `config.json`。

```python
import tomllib

from configs import (
    dataset_config,
    evaluation_config,
    language_config,
    model_config,
    paths,
)

for name, revision in (
    ("SmolVLA", model_config["revision"]),
    ("SmolVLM2", model_config["vlm_revision"]),
    ("MiniLM", language_config["revision"]),
    ("Demonstrations", dataset_config["revision"]),
    ("Scene assets", evaluation_config["assets_revision"]),
):
    print(name, revision[:8])
lock = tomllib.loads((paths.root / "uv.lock").read_text())
for package in lock["package"]:
    if package["name"] in {"lerobot", "hf-libero", "mujoco", "robosuite", "torch"}:
        print(package["name"], package["version"])
```

```text
SmolVLA 1611e7bf
SmolVLM2 4cde9d20
MiniLM 1110a243
Demonstrations a1aaacb7
Scene assets 0b3ea86b
hf-libero 0.1.6
lerobot 0.7.1
mujoco 3.3.7
robosuite 1.4.0
torch 2.15.0
```

三个容易混淆的标识分别这样查。

1. **上游修订**确定下载哪份源码或资产。`lerobot/libero` 的示范与 [`lerobot/libero-assets` 的场景文件](https://huggingface.co/datasets/lerobot/libero-assets/tree/0b3ea86be5fe169d0fd036ae63d1070ec09e90f6) 分开获取，修订号也不同。
2. **文件 SHA-256**核对拿到的文件字节。训练机按[本机模型核查](../control/policy.md#核对权重和处理器)读取权重摘要，用 `act data check` 查看示范清单摘要。八位前缀只用于快速辨认，验收要比完整值。
3. **实验签名**绑定这份实验计划的代码和条件。见[复跑签名](../usage/reproduction.md#inspect)。同一模型可以出现在多个不同的实验里。

## 从论文问题回到实现 {#reading}

想了解本文的具体选型，先读 [SmolVLA 与 ACT 的训练目标](../control/control.md#objectives)，再比对[论文中的动作表示](./reading.md#b-动作表示、空间与分层)和[项目补充阅读](./reading.md#项目补充阅读)。想判断是否要借鉴另一种推理方法，先固定模型实际接收的输入、输出形状、执行长度和时钟，最后核对相同设备上的墙钟开销。
