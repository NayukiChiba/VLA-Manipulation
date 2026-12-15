# 本地 Linux GPU 部署规划

适用于可访问 NVIDIA GPU 的 Linux 主机。macOS 本机用于编辑文档、检查配置和编译论文。依赖已写入 `uv.lock`，实际 GPU、驱动和 CUDA 版本待实测。执行命令见 [M1 验收](../course/plan/m1-environment.md#gpu)。

## AutoDL 归档边界

正式评测在同一张物理 GPU 上重新执行。之前的 Colab T4 保留原始编号、Drive 和证据，跨设备不拼接计时、基准分母或训练权重。环境部署由 [#35](https://github.com/NayukiChiba/VLA-Manipulation/issues/35) 跟踪。

- 路径由 `configs/paths.yaml` 的 `autodl_disk` 定义。将代码和数据放在数据盘内不同目录。独立归档根为 `/root/autodl-tmp/VLA-Manipulation-archive`。保留足够的模型、双相机示范缓存、视频及检查点空间。
- `configs/storage.yaml` 默认仍为 Colab。选择 `autodl` 时仅接受一张可识别的显卡。首次初始化只接受空的项目归档目录，后续读取本机设备摘要。设备变更、标志缺失或归档指向外部链接时停止。不要手改标记或从 T4 复制回合。
- 单写者复跑锁在归档目录中，拒绝第二个复跑进程。训练状态在 `outputs/training`，回合和逐步证据在 `outputs/studies`。应对完整归档独立备份，SwanLab 仅记录指标。参考 [AutoDL 数据保留说明](https://www.autodl.com/docs/instance_data/)。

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
