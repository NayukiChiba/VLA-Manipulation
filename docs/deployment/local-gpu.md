# Linux GPU 与 AutoDL 部署

在 Linux 单卡上准备仿真环境、运行 SmolVLA 和训练 ACT。已在 RTX 4090 D（24 GB）、驱动 580.76.05、Python 3.12.3、PyTorch 2.15.0+cu132 和 MuJoCo 3.3.7 上通过 NVIDIA EGL 与[基线单回合检查](./index.md#baseline)。

## 普通 Linux 单卡

准备 Git、uv 与 NVIDIA EGL，核对磁盘空间和 [CUDA 驱动兼容性](https://docs.nvidia.com/deploy/cuda-compatibility/latest/minor-version-compatibility.html)。项目使用 Python 3.12、PyTorch 2.15.0 与 torchvision 0.29.2。锁定的 CUDA 13.2 构建要求 580 或更新的驱动。首次准备需要联网。

```bash
git clone https://github.com/NayukiChiba/VLA-Manipulation.git
cd VLA-Manipulation
uv run --no-project --python 3.12 main.py download --training
source .venv/bin/activate
python main.py reproduce --plan
```

`--training` 要求完整仿真环境和 GPU 自检成功。它会检查实际 CUDA 运算、NVIDIA EGL 渲染、SmolVLA 权重和双相机回放，再核对示范划分、MiniLM 检索和 ResNet18 初始权重。已安装依赖时可单独运行 `python main.py prepare`。预留回合使用初态 0，超时照实记录。资源齐备后可[按阶段执行](../project/reproduction.md)或在干净检出中使用 `python main.py reproduce`。

## 在 AutoDL 恢复冻结实验 {#reproduce}

普通运行只需在 `configs/paths.local.yaml` 指定数据盘路径。以下脚本额外绑定设备，供恢复原实验版本。它要求一张可见的 NVIDIA GPU，归档保留在 `/root/autodl-tmp/VLA-Manipulation-archive/outputs`，模型缓存默认在数据盘的 `.cache/vla`。首次初始化必须用空的专用目录，后续核对设备标记。不要修改标记或拼接其他设备的回合。

```bash
cd /root/autodl-tmp
git clone https://github.com/NayukiChiba/VLA-Manipulation.git
cd VLA-Manipulation
uv run --no-project --python 3.12 -m scripts.autodl download --training
.venv/bin/python -m scripts.autodl reproduce --plan
.venv/bin/python -m scripts.autodl reproduce
```

已有仓库与资产时，进入同一检出执行最后两条命令。版本固定为 `db4129c0707a7384407049fe6640235c7a4dad71`。基准清单为 `benchmark_b6ca1929ef97b1f5`，预期训练编号为 `act_3a017db91e580430`。使用完整 Git 历史，单写者进程锁保护串行复跑。先验收 1,200 回合，再训练、恢复、复核四个候选权重、联调和正式对照。预实验版本见 [Colab 恢复](./colab.md#reproduce)。

```bash
root=/root/autodl-tmp/VLA-Manipulation-archive/outputs
.venv/bin/python main.py audit "$root/studies/benchmark_b6ca1929ef97b1f5" --progress
```

保留数据盘的 `studies/`、`training/` 和进程日志，另做[独立备份](../project/reproduction.md)。SwanLab 记录数值曲线。释放实例前先核对数据副本和[平台存储说明](https://www.autodl.com/docs/instance_data/)。

## 预检

以下为主机诊断命令，在已安装 PyTorch 的目标环境运行。验证 torch.cuda.is_available() 返回 True，渲染器应指向当前显卡。

```bash
nvidia-smi
python -V
python -c "import torch; print(torch.__version__, torch.version.cuda, torch.cuda.is_available())"
```

## 排查顺序

- **GPU 不可用**　核对驱动、解释器路径、PyTorch 构建与容器设备映射，确认实际计算设备。
- **渲染失败**　先验证 EGL 和一个空环境的首帧，确认图像可读取后再加载模型。
- **能运行但动作异常**　按[策略接口](../project/policy.md)排查相机顺序、归一化、夹爪方向和控制模式。
- **显存不足**　先降到单环境、批量 1，记录显存。更改分辨率或模型精度后另记配置差异，避免混入基准结果。

与 Colab 共用[验收记录](./index.md)。跨机器比较延迟必须标明设备、精度、并发和预热设置。
