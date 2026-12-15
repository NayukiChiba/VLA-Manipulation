# Linux GPU 与 AutoDL 部署

在 Linux 单卡上准备仿真环境、运行 SmolVLA 和训练 ACT。已在 RTX 4090 D（24 GB）、驱动 580.76.05、Python 3.12.3、PyTorch 2.15.0+cu132 和 MuJoCo 3.3.7 上通过 NVIDIA EGL 与[基线单回合检查](./index.md#baseline)。

## 普通 Linux 单卡

保留 `configs/platform.yaml` 中的 `platform: local`。准备 Git、uv 与 NVIDIA EGL，核对磁盘空间和 [CUDA 驱动兼容性](https://docs.nvidia.com/deploy/cuda-compatibility/latest/minor-version-compatibility.html)。项目使用 Python 3.12、PyTorch 2.15.0 与 torchvision 0.29.2。锁定的 CUDA 13.2 构建要求 580 或更新的驱动。首次准备需要联网。

```bash
git clone https://github.com/NayukiChiba/VLA-Manipulation.git
cd VLA-Manipulation
uv run --no-project --python 3.12 main.py download --training
source .venv/bin/activate
python main.py reproduce --plan
```

`--training` 要求完整仿真环境和 GPU 自检成功。它会检查实际 CUDA 运算、NVIDIA EGL 渲染、SmolVLA 权重和双相机回放，再核对示范划分、MiniLM 检索和 ResNet18 初始权重。已有环境会复用已满足的依赖。预留回合使用初态 0，超时照实记录。资源齐备后可[按阶段执行](../project/reproduction.md)或在干净检出中使用 `python main.py reproduce`。

## AutoDL 单卡运行与恢复 {#reproduce}

在数据盘中克隆项目，将 `configs/platform.yaml` 改为 `platform: autodl`。安装命令自动选择数据盘和设备检查。单卡实验要求一张可见的 NVIDIA GPU，归档保留在 `/root/autodl-tmp/VLA-Manipulation-archive/outputs`。首次初始化必须用空的专用目录，后续核对设备标记。不要修改标记或拼接其他设备的回合。

```bash
cd /root/autodl-tmp
git clone https://github.com/NayukiChiba/VLA-Manipulation.git
cd VLA-Manipulation
printf 'platform: autodl\n' > configs/platform.yaml
uv run --no-project --python 3.12 main.py download --training
source .venv/bin/activate
python main.py reproduce --plan
```

新实验确认预算后使用 `python main.py reproduce`。普通运行采用当前检出的提交。切换平台只需修改上述 YAML，不要将本机选择暂存到 Git。

### 接续已冻结的基准

仅在恢复原有批次时，保持 `platform: autodl` 和原归档路径。在已激活的环境中先核对清单，确认没有其他写入进程后再执行第二条命令。

```bash
VLA_STORAGE_BACKEND=autodl python main.py reproduce --plan
VLA_STORAGE_BACKEND=autodl python main.py reproduce
```

版本固定为 `db4129c0707a7384407049fe6640235c7a4dad71`。基准清单为 `benchmark_b6ca1929ef97b1f5`，预期训练编号为 `act_3a017db91e580430`。使用完整 Git 历史，单写者进程锁保护串行复跑。先验收 1,200 回合，再训练、恢复、复核四个候选权重、联调和正式对照。预实验版本见 [Colab 恢复](./colab.md#reproduce)。

自动核验读取 `/root/autodl-tmp/VLA-Manipulation-archive/outputs` 下的归档。进度检查见[独立复算](../project/protocol.md#独立复算)。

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
