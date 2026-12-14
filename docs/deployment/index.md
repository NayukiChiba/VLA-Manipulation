# 环境与验收

**Colab T4 已通过 M1 独立复跑。** Mac 用于单元测试与文档编辑。按 [LeRobot 的 LIBERO 集成说明](https://huggingface.co/docs/lerobot/libero)准备 Linux 环境。仿真优先使用 [Colab](./colab.md)，备选[本地 Linux GPU](./local-gpu.md)。

## 第一次运行前

| 检查 | 留存证据 |
| --- | --- |
| Python 3.12 与 uv | 解释器、锁定的依赖和代码版本 |
| NVIDIA 与 PyTorch | GPU 型号、显存、驱动、CUDA 可用性与峰值显存 |
| MuJoCo 与 EGL | 无窗口渲染的两路非空图像，检查方向和颜色 |
| 模型与处理器 | 下载修订号、加载日志、动作维度和控制模式 |
| 存储与记录 | 逐步 JSONL、回放、配置快照能跨会话读取，日志无令牌 |

先以单环境、单任务、单回合验证，再依据耗时与显存决定并发。按[实验记录说明](./tracking.md)建立独立 SwanLab 环境，并保留本地原始记录。通过标准见 [M1](../course/plan/m1-environment.md)。
