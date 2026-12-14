# 本地 Linux GPU 部署规划

适用于可访问 NVIDIA GPU 的 Linux 主机。macOS 本机用于编辑文档、检查配置和编译论文。依赖已写入 `uv.lock`，实际 GPU、驱动和 CUDA 版本待实测。执行命令见 [M1 验收](../course/plan/m1-environment.md#gpu)。

## 预检

以下为主机诊断命令，在已安装 PyTorch 的目标环境运行。完整安装记录由 M1 实测后补充。

```bash
nvidia-smi
python -V
python -c "import torch; print(torch.__version__, torch.version.cuda, torch.cuda.is_available())"
export MUJOCO_GL=egl
```

## 排查顺序

- **GPU 不可用**　核对驱动、解释器路径、PyTorch 构建与容器设备映射，确认实际计算设备。
- **渲染失败**　先验证 EGL 和一个空环境的首帧，确认图像可读取后再加载模型。
- **能运行但动作异常**　按[策略接口](../project/policy.md)排查相机顺序、归一化、夹爪方向和控制模式。
- **显存不足**　先降到单环境、批量 1，记录显存。更改分辨率或模型精度后另记配置差异，避免混入基准结果。

与 Colab 共用[验收记录](./index.md)。跨机器比较延迟必须标明设备、精度、并发和预热设置。
