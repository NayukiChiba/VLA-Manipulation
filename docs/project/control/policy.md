# 从一条指令到一次动作

`steps.jsonl` 的第一行里，夹爪动作 `raw[6]` 可能为 −1.008，交给环境的 `action[6]` 却是 −1。为什么两者不同？从输入转换、模型预测、动作解归一化到控制器限幅走一遍，就能把这两个数和画面对应起来。只想复核已有记录可直接运行[离线例子](#回合边界)。在训练机上接入策略见[推理包与最小验证](#推理包与最小验证)。

## 模型看到了什么

本页路径相对 `src/vla_manipulation/`。`infrastructure/simulation/libero.py` 的 `environment` 负责创建单个 [LeRobot LIBERO 环境](https://huggingface.co/docs/lerobot/libero)，返回环境指令、初始观测和单步推进函数。`_observation` 调用 LeRobot 的 `canonical_observation` 统一两路相机方向和状态。原始图像旋转 180°，末端四元数转换为三维轴角。已经完成这一步的观测不再旋转。

| 统一字段 | 形状与单位 | 检查要点 |
| --- | --- | --- |
| `observation.images.image` | 外部相机，`(256, 256, 3)`、HWC、`uint8`、RGB | 来源 `agentview_image`，对应双视角回放左半幅 |
| `observation.images.image2` | 腕部相机，同一时刻、相同格式 | 来源 `robot0_eye_in_hand_image`，对应右半幅 |
| `observation.state[0:3]` | 仿真中的末端位置 x、y、z，米 | 当前位姿，不能填入相对动作 |
| `observation.state[3:6]` | 末端姿态的三维轴角向量，弧度 | 轴向量乘旋转角，不能直接截取四元数或改用欧拉角 |
| `observation.state[6:8]` | 左右两指关节位置，米 | 保留两指各自的符号和顺序，不合成单一开度 |
| `task` | 当前回合传给策略的字符串 | SmolVLA 读取。ACT 的预测函数只接收图像和状态 |

两路图像都要通过尺寸、类型和非恒定值检查，状态必须是八个有限值。`domain/policy/observation.py` 集中定义 `CAMERAS`、`RGB_SHAPE`、`STATE_DIM`、`ACTION_DIM`。评测器掌握的套件、任务号、初态号和成功标志不属于策略输入。

### 两个模型怎样处理同一帧

| 步骤 | SmolVLA | ACT |
| --- | --- | --- |
| 装载 | `infrastructure/policies/smolvla.py` 的 `load_policy` | `infrastructure/policies/act.py` 的 `load_act` |
| 图像 | 两帧分别由 HWC 转为 CHW，像素除以 255，预处理器使用 `VISUAL=IDENTITY` | 转为 NCHW 并除以 255，再按 `configs/training.yaml` 的三个通道均值与标准差归一化 |
| 状态 | 使用冻结权重的处理器统计 | 使用四任务训练轨迹统计的前 8 维 |
| 文本 | 预处理器为任务补换行，用 SmolVLM2 分词器，右侧填充或截断到 48 个 token | 不传语言张量 |
| 动作 | 后处理器按随权重分发的 7 维统计解归一化 | 使用训练统计的后 7 维解归一化 |

状态的标准化方向是 `(x - mean) / std`。推理后的动作方向相反，为 `prediction * std + mean`。ACT 的 `Transform.observations` 和训练使用同一套图像、状态变换。两模型虽然共享输入输出维数，但归一化统计来自各自的训练数据，不能混用。

### 核对权重和处理器

`configs/model.yaml` 固定 [SmolVLA LIBERO](https://huggingface.co/lerobot/smolvla_libero/blob/1611e7bf8e0769ca05e39c7604fdee32a96dd82d/config.json) 修订 `1611e7bf` 和视觉语言骨干修订 `4cde9d20`。权重和预处理器、后处理器取自同一策略快照。模型使用严格加载，并在推理模式下工作。本项目不对 SmolVLA 反向传播。

已下载权重时，在项目根目录的当前 Python 环境中运行以下命令。

```bash
python main.py baseline describe
```

`infrastructure/policies/snapshot.py` 只查找当前进程能访问的本地快照。`model_card.inspect_snapshot` 读取分词设置、归一化表和文件 SHA-256，按张量名统计磁盘元素数。`serialized_elements` 受权重共享与序列化布局影响，不能直接当作独立可训练参数量。

若平台把模型放在独立数据盘，而新终端的 `baseline describe` 找不到已下载的文件，可在同一 Python 进程中先载入平台环境。这个命令在 CLI 中属于只读预览，默认跳过设备与目录绑定。在已完成[平台初始化](../../deployment/index.md)的原训练机运行下列代码。

```python
from src.vla_manipulation.api import describe_model
from src.vla_manipulation.launchers.download import configure_runtime

configure_runtime()
info = describe_model()
print(info["sha256"]["model.safetensors"])
print(info["policy"])
```

在没有权重的开发机，可直接读取随仓库附带的历史 `smolvla.json`。这只能核对记录内容，无法证明某台机器上的权重完整。

```python
import json

from configs import paths

file = paths.root / "tests/fixtures/reference/smolvla.json"
info = json.loads(file.read_bytes())
print(info["sha256"]["model.safetensors"])
print(info["policy"], info["tokenizer"]["max_length"])
for key, values in info["stats"].items():
    print(key, len(values), [round(v, 5) for v in values])
```

该快照的 `model.safetensors` 摘要为 `9a9f6413e42c0f332fccbce9a0dc796af2790f82cf002f791cdbf7e01e1afca8`。输出中分别应看到八个状态均值、八个状态标准差、七个动作均值和七个动作标准差。

## 预测与执行

### 一次预测涉及三个长度

1. `num_steps=10` 是 SmolVLA 内部生成动作时的积分步数。LeRobot 的 `predict_action_chunk` 整理输入，`sample_actions` 根据视觉、文本和状态形成上下文，从噪声出发用动作专家迭代更新连续动作。此时仿真尚未向前推进。
2. `chunk_size=50` 是一次返回的动作序列长度。两个策略适配器都检查形状为 `(1, 50, 7)`，依次代表批量、预测步数和动作维度。
3. `n_action_steps=10` 是默认保留的前缀长度。SmolVLA 对前 10 步做后处理，ACT 用训练统计恢复前 10 步。启用[动作调度](../experiments/improvement.md#阈值与边界)时，进一步决定本次执行 3–10 步。剩余动作丢弃，再用当前观测重新推理。

20 Hz 仿真中，一个控制步推进 0.05 秒。固定前缀执行完后过去了 0.5 秒仿真时间，若执行 3 步则为 0.15 秒。模型计算和渲染另占墙钟时间，实际吞吐量按[统计口径](../experiments/protocol.md#统计口径)计算。

### 七维动作怎样进入控制器

下表数值取自上面的 SmolVLA 参考记录，显示五位小数。代码使用原始精度。`raw` 已完成解归一化。`domain/policy/episode.py` 的 `bounded_action` 先拒绝维数错误、NaN 和无穷值，再将每维限制到 `[-1, 1]` 得到 `action`。

| 索引 | 均值 | 标准差 | 限幅后的仿真含义 |
| --- | --- | --- | --- |
| 0–2 | 0.06278, 0.08684, −0.09037 | 0.33552, 0.37845, 0.44473 | x、y、z 相对平移命令，控制器每轴乘 0.05 m |
| 3–5 | 0.00054, 0.00564, −0.00523 | 0.03924, 0.06339, 0.07797 | 轴角增量命令，控制器每轴乘 0.5 rad |
| 6 | −0.04964 | 0.99877 | 正值闭合，负值张开，零保持原控制量 |

例如 `action[0] = 0.2` 对应 x 方向目标增量 0.01 m。实际位移还受控制器和接触影响。客户端发送 0.2 即可，重复乘 0.05 会把幅度再缩小 20 倍。夹爪内部按符号以 0.01 增量反向更新两指控制量。调度器中的 ±0.2 是判断是否提前更新的死区，与夹爪控制器自己的符号判断分开。

控制器参数见 robosuite 1.4.0 的 [OSC_POSE](https://github.com/ARISE-Initiative/robosuite/blob/v1.4.0/robosuite/controllers/config/osc_pose.json) 和 [PandaGripper](https://github.com/ARISE-Initiative/robosuite/blob/v1.4.0/robosuite/models/grippers/panda_gripper.py)。仿真适配器将 `action` 转为 `float32`，要求使用七维相对动作。此接口只针对仿真环境。

## 回合边界

`application/use_cases/evaluation/episode.py` 的 [run_episode](https://github.com/NayukiChiba/VLA-Manipulation/blob/main/src/vla_manipulation/application/use_cases/evaluation/episode.py) 先取动作块，再逐步限幅、调用环境、写记录。每一步都检查结束标志。若最后一步同时成功且达到上限，先记 `success`。未成功时，环境终止记 `terminated`，截断或达到上限记 `timeout`。结束后不执行剩余动作。新回合清空策略队列、处理器状态和调度历史。

### 离线复核一次限幅和末段

以下代码从原始 ZIP 读取 Spatial 任务 0、种子 42、初态 1 的真实记录。无需解压、下载权重或启动仿真。

```python
import json
from collections import Counter
from zipfile import ZipFile

from configs import paths

sample = paths.root / "tests/fixtures/reference/benchmark_b6ca1929ef97b1f5"
with ZipFile(sample / "smolvla_standard_libero_spatial_t0_s42_i1.zip") as packet:
    result = json.loads(packet.read("result.json"))
    rows = [json.loads(line) for line in packet.read("steps.jsonl").splitlines()]

print(rows[0]["raw"][6], rows[0]["action"][6])
print(Counter(r["chunk"] for r in rows))
clipped = sum(r["raw"] != r["action"] for r in rows)
assert clipped == result["clipped_steps"]
assert len(rows) + 1 == result["frames"]
print(len(rows), clipped, rows[-1]["reason"])
```

第一步夹爪由约 −1.0082 限幅为 −1。前八块各执行 10 步，第九块只执行 3 步就成功。合计 83 步、84 帧，48 步至少有一维被限幅。`clipped_steps` 按步计数，同一步多个分量越界也只记一次。`result.json` 中的 `state` 是初始状态，`steps.jsonl` 第 1 行的 `state` 是执行第 1 个动作后的状态。对齐画面时注意这一个时间步的差别。

## 推理包与最小验证

### 第一步，核验并导出所选权重

在已完成 [ACT 训练](./act.md) 和 [GPU 环境准备](../../deployment/index.md)的机器上，将 `ACT_RUN` 换成训练返回的完整编号。确保训练归档仍在 `paths.archive_dir/training/`，示范清单尚在，公开基座快照可读。以下保存路径是显式传给 `act save` 的目标目录，可换成其他空目录。

```bash
python main.py act check ACT_RUN
python main.py act save ACT_RUN outputs/runs/model
```

`infrastructure/storage/bundle.py` 的 `export_model` 检查选定权重摘要、示范清单和统计的一致性，写出下列三个文件，再调用 `verify_bundle` 回读。若同名文件内容不同会拒绝覆盖，导出另一次训练时换用新目录。

| 文件 | 用途 |
| --- | --- |
| `act_<五位步号>_<摘要前12位>.safetensors` | 已选 ACT 的参数，不能用于恢复优化器 |
| `manifest.json` | 示范划分、任务原句和归一化统计。组合组从这里取得已核验的候选库 |
| `policy.json` | `act` 引用、`stats`、`training`、`language`、`schedule` 和 `smolvla` 快照描述 |

复制整个目录即可携带 ACT 参数和处理信息。调用 `smolvla` 或 `combined` 时还需要能访问锁定的公开模型文件，组合组另需 MiniLM。推理包不含示范视频、优化器、SmolVLA 或 MiniLM 权重。恢复训练见[断点说明](../usage/reproduction.md)。

### 第二步，在 GPU 上跑预留初态

现有推理包可直接从这里开始。使用根目录下已激活的训练环境，确保同一张卡上没有正在计时的实验。下面每组实际运行一个开发回合。

```python
from pathlib import Path

from configs import paths
from src.vla_manipulation.api import smoke
from src.vla_manipulation.launchers.download import configure_runtime

configure_runtime()
model = Path("outputs/runs/model")
for group in ("act", "combined"):
    row = smoke(model, group)
    print(row["run_id"], row["reason"], row["steps"], row["metrics"])
    print(paths.episodes_dir / row["run_id"] / "episode.mp4")
```

`infrastructure/simulation/smoke.py` 固定 `initial_state=47`，其余设置从 `evaluation_config` 继承，默认 Spatial 任务 0、种子 42。每组先预热再重置。`paths.episodes_dir/smoke_<组别>_<随机编号>/` 中应有 `result.json`、`steps.jsonl`、首末帧和 `episode.mp4`。先检查 `policy_sha256`、评测配置和帧数，再查看 `reason`。即使文件完整，超时仍记为任务失败。该验证不计入正式成绩。

## 本地进程推理接口

`src.vla_manipulation.api.serve(folder, group, source, sink)` 通过文本流处理一个仿真客户端。`infrastructure/policies/inference.py` 校验推理包并加载策略，`application/use_cases/policy/service.py` 的 `stream` 维护本回合的请求状态。可选组为 `act`、`smolvla`、`combined`。仅语言和仅调度组用于配对实验，服务不接受这两个名称。

### 先在开发机检查协议

```bash
python -m pytest -q tests/test_bundle.py tests/test_service.py
```

测试通过小文件和替身策略检查权重被替换、误传指令、未重置、图像无效、状态维度不匹配、请求过长、动作限幅和错误后的恢复。这里不加载真实模型。

| 顺序 | 发给服务的 JSON 行 | 服务返回 |
| --- | --- | --- |
| 1. 开始回合 | VLA 用 `{"op":"reset","instruction":"open the middle drawer of the cabinet"}`，ACT 只用 `{"op":"reset"}` | `{"ready":true}` |
| 2. 提交观测 | 只能有 `op`、`state`、`external`、`wrist` 四个字段，`op` 为 `predict` | `actions` 数组，1–10 个七维动作，已限幅 |
| 3. 执行动作 | 客户端逐步推进仿真，终止就丢弃后续动作，否则取新观测重复第 2 步 | 服务不控制仿真，也不读取任务成功标志 |
| 4. 出错后恢复 | 收到 `{"error":"invalid_request_or_action","reset_required":true}` 后丢弃当前队列，重新从第 1 步开始 | 在下一次有效 `reset` 之前不会接受 `predict` |

指令非空且至多 512 个字符。状态为八个有限数，每个值的绝对值不超过 `3.4e38`，不接受布尔值。每张图的原始 RGB 长度为 `256 × 256 × 3 = 196608` 字节，标准 Base64 恰为 262144 个字符。需按行发送 UTF-8 JSON，含换行的单次读取长度小于 540000 个字符。不要使用带换行的 Base64、PNG 文件字节或额外任务字段。

### 在训练机发送一次真实观测

以下示例用仓库参考 ZIP 中的首帧和对应状态构造一次 `reset` 与 `predict`。要先完成推理包导出，并使用 CUDA 训练环境。用 `StringIO` 代替管道可以直接检查两行响应。示例只请求一次动作块，不执行仿真回合。

```python
import base64
import json
from io import BytesIO, StringIO
from pathlib import Path
from zipfile import ZipFile

from PIL import Image

from configs import paths
from src.vla_manipulation.api import serve
from src.vla_manipulation.launchers.download import configure_runtime

configure_runtime()
sample = paths.root / "tests/fixtures/reference/benchmark_b6ca1929ef97b1f5"
with ZipFile(sample / "smolvla_standard_libero_spatial_t0_s42_i1.zip") as packet:
    initial = Image.open(BytesIO(packet.read("initial.png"))).convert("RGB")
    row = json.loads(packet.read("result.json"))
assert initial.size == (512, 256)


def camera(left):
    raw = initial.crop((left, 0, left + 256, 256)).tobytes()
    return base64.b64encode(raw).decode("ascii")


reset = {"op": "reset", "instruction": row["task"]}
request = {
    "op": "predict",
    "state": row["state"],
    "external": camera(0),
    "wrist": camera(256),
}
source = StringIO(json.dumps(reset) + "\n" + json.dumps(request) + "\n")
sink = StringIO()
serve(Path("outputs/runs/model"), "combined", source, sink)
ready, reply = [json.loads(line) for line in sink.getvalue().splitlines()]
assert ready == {"ready": True} and "actions" in reply, (ready, reply)
print(len(reply["actions"]), reply["actions"][0])
```

改用 ACT 时，同时把 `"combined"` 换成 `"act"`，并把 `reset` 改为 `{"op": "reset"}`。ACT 禁止多传 `instruction`，即使值为 `null` 也会被拒绝。

### 接入持续运行的客户端

让父进程用管道连接下面的 Python 服务代码，工作目录设为仓库根目录。服务启动时加载推理包，后续多次重置可以复用权重。保留原标准输出传给 `serve`，其他 Python 日志转到标准错误，避免误将普通日志解析为 JSON。关闭输入流即结束服务。

```python
import sys
from contextlib import redirect_stdout
from pathlib import Path

from src.vla_manipulation.api import serve
from src.vla_manipulation.launchers.download import configure_runtime

sink = sys.stdout
with redirect_stdout(sys.stderr):
    configure_runtime()
    serve(Path("outputs/runs/model"), "combined", sys.stdin, sink)
```

实际客户端每发一行都要刷新管道并等待读取一行。把上例 `camera(0)`、`camera(256)` 换成对两路当前 `uint8` RGB 数组的 `tobytes()` 结果分别编码。每次都发送与图像同步的八维状态。若进程退出或读取到空行，应先查看标准错误中的加载异常，确认模型文件、当前 YAML、驱动和显存，再重启并重新发起 `reset`。
