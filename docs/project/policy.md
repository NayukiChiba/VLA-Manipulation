# 从一条指令到一次动作

以下以 [LeRobot 的 LIBERO 接口](https://huggingface.co/docs/lerobot/libero)为依据。权重与处理器锁定在同一修订 `1611e7bf`。上游适配器旋转两路画面 180°，输入处理器将 `image`、`image2` 分别映射到 `camera1`、`camera2`。

## 模型看到了什么

| 输入 | 含义 | 首次加载时检查 |
| --- | --- | --- |
| `observation.images.image` | 外部视角 | 图像方向、RGB、像素范围 |
| `observation.images.image2` | 腕部视角 | 与主相机时间对齐，避免交换 |
| `observation.state` | 8 维，末端位置 3、轴角姿态 3、两指关节位置 2 | 顺序、单位、均值与标准差 |
| 任务文本 | 当前自然语言指令 | 保留原文、处理后的文本和分词结果 |

视觉编码器将两路图像转换为特征。语言骨干结合文本与视觉上下文。动作专家利用这些特征和机器人状态生成未来的一段连续动作。本项目只使用 SmolVLA 的冻结推理。Colab 预实验权重文件的 SHA-256 为 `9a9f6413e42c0f332fccbce9a0dc796af2790f82cf002f791cdbf7e01e1afca8`。运行 `python main.py baseline describe` 可复核文件、分词与归一化统计。

## 预测与执行

[锁定的权重配置](https://huggingface.co/lerobot/smolvla_libero/blob/1611e7bf8e0769ca05e39c7604fdee32a96dd82d/config.json)给出 `chunk_size=50` 和 `n_action_steps=10`。即一次预测 50 步，默认执行前 10 步后再观察。运行时检查动作块形状。默认使用 20 Hz 相对控制，解归一化后将有限动作逐维限制到 [-1, 1]，同时保留原始值与裁剪步数。

外部与腕部 RGB 先除以 255，处理器不再做通道标准化。状态按训练均值与标准差变换。SmolVLA 处理器为任务文本补换行，使用锁定的 SmolVLM2 分词器，右侧填充，最大长度 48。连续动作按下表依次乘标准差再加均值。数值为 Colab 文件读取值，保留五位小数，代码使用原始统计。

| 维度 | 均值 | 标准差 | 裁剪后的控制器输入 |
| --- | --- | --- | --- |
| 0–2 | 0.06278, 0.08684, −0.09037 | 0.33552, 0.37845, 0.44473 | 末端位置增量，每轴乘 0.05 m |
| 3–5 | 0.00054, 0.00564, −0.00523 | 0.03924, 0.06339, 0.07797 | 轴角旋转增量，每轴乘 0.5 rad |
| 6 | −0.04964 | 0.99877 | 正值闭合，负值张开，零保持 |

参考 robosuite 1.4.0 的 [OSC_POSE](https://github.com/ARISE-Initiative/robosuite/blob/v1.4.0/robosuite/controllers/config/osc_pose.json) 和 [PandaGripper](https://github.com/ARISE-Initiative/robosuite/blob/v1.4.0/robosuite/models/grippers/panda_gripper.py)。控制器在仿真内部施加这些系数，客户端只交付裁剪后的归一化命令，避免重复缩放。夹爪内部按符号以 0.01 增量反向更新两指控制量。ACT 使用[单独的训练统计](./act.md)，与基座共用控制接口。

## 回合边界

每次重置清空历史观测和队列。成功、超时或异常后不再使用剩余动作。记录推理调用次数和实际控制步数，分别计算[延迟与控制频率](./protocol.md)。


## 推理包与最小验证

在已安装仿真依赖的 [GPU 环境](../deployment/index.md) 运行。导出需要已有基座快照、示范清单和独立归档目录里的完整训练记录。将 `ACT_RUN` 换成实际训练编号后保存模型。已有推理包时直接调用下方的 Python 接口。首次加载组合策略要联网获取锁定的公开 VLA 和 MiniLM 文件。

```bash
python main.py act save ACT_RUN outputs/runs/model
```

```python
from pathlib import Path

from src.vla_manipulation.api import smoke

for group in ("act", "combined"):
    print(smoke(Path("outputs/runs/model"), group))
```

每组各跑一个 Spatial 任务 0 的开发回合，初始状态 47、种子 42。先预热，再重置策略。运行目录 `outputs/runs/smoke_*` 下的 `result.json` 包含实际成功标记、步数和控制耗时，另存逐步记录与视频。超时也能生成完整记录，属于任务失败。该验证不计入正式统计。`baseline verify` 用于核对两个独立回合的运行编号。

## 本地进程推理接口

将以下代码作为客户端的服务进程入口，使用项目解释器从仓库根目录启动。

```python
import sys
from contextlib import redirect_stdout
from pathlib import Path

from src.vla_manipulation.api import serve

sink = sys.stdout
with redirect_stdout(sys.stderr):
    serve(Path("outputs/runs/model"), "combined", sys.stdin, sink)
```

可选择 `act`、`smolvla`、`combined`。每行一个 UTF-8 JSON，响应写标准输出，模型日志写标准错误，输入结束时退出。外部进程负责执行动作、检测回合结束并提交下一次观测。

- 每回合首先发送 `{"op":"reset","instruction":"open the middle drawer of the cabinet"}`，ACT 只能发 `{"op":"reset"}`。等到 `{"ready":true}` 再发观测。
- 将已按 LeRobot 正确转向的两帧 256 × 256 × 3、HWC 排列的 uint8 RGB 原始字节分别编码为标准 Base64 字符串。以下示例接收环境返回的规范观测，参数 `process` 是通过文本管道启动的服务子进程。
- 响应的 `actions` 是可执行的 1–10 个七维动作，逐步执行，成功或终止立即丢弃后续动作。无效请求返回 `reset_required` 并清空当前预测器。回合内禁止附加任务标签或目标坐标。

```python
import base64
import json


def predict(process, obs):
    def camera(key):
        return base64.b64encode(obs[key].tobytes()).decode("ascii")

    request = {
        "op": "predict",
        "state": obs["observation.state"].tolist(),
        "external": camera("observation.images.image"),
        "wrist": camera("observation.images.image2"),
    }
    print(json.dumps(request), file=process.stdin, flush=True)
    reply = json.loads(process.stdout.readline())
    if "error" in reply:
        raise ValueError(reply["error"])
    return reply["actions"]
```
