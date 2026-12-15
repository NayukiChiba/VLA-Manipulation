# Linux GPU 与 AutoDL 部署

在 Linux 单卡上准备仿真环境、运行 SmolVLA 和训练 ACT。已在 RTX 4090 D（24 GB）、驱动 580.76.05、Python 3.12.3、PyTorch 2.15.0+cu132 和 MuJoCo 3.3.7 上通过 NVIDIA EGL 与[基线单回合检查](./index.md#baseline)。

## AutoDL 归档边界

正式评测在同一张物理 GPU 上重新执行。之前的 Colab T4 保留原始编号、Drive 和证据，跨设备不拼接计时、基准分母或训练权重。环境部署由 [#35](https://github.com/NayukiChiba/VLA-Manipulation/issues/35) 跟踪。

- 路径由 `configs/paths.yaml` 的 `autodl_disk` 定义。将代码和数据放在数据盘内不同目录。独立归档根为 `/root/autodl-tmp/VLA-Manipulation-archive`。保留足够的模型、双相机示范缓存、视频及检查点空间。
- `configs/storage.yaml` 默认仍为 Colab。选择 `autodl` 时仅接受一张可识别的显卡。首次初始化只接受空的项目归档目录，后续读取本机设备摘要。设备变更、标志缺失或归档指向外部链接时停止。不要手改标记或从 T4 复制回合。
- 单写者复跑锁在归档目录中，拒绝第二个复跑进程。训练状态在 `outputs/training`，回合和逐步证据在 `outputs/studies`。应对完整归档独立备份，SwanLab 仅记录指标。参考 [AutoDL 数据保留说明](https://www.autodl.com/docs/instance_data/)。

## 一键准备训练环境

在 AutoDL 单卡实例上选 Linux x86_64，安装 Git 和 uv。项目锁定 Python 3.12、PyTorch 2.15.0、CUDA 13.2 与 torchvision 0.29.2。按 [NVIDIA 兼容表](https://docs.nvidia.com/deploy/cuda-compatibility/latest/minor-version-compatibility.html)选 580 或更新的驱动，容器还要提供 NVIDIA EGL。建议预留 80 GB 可用空间，并在开跑前用 `df -h` 核对。预装 PyTorch 的版本不影响独立项目环境。

```bash
cd /root/autodl-tmp
git clone https://github.com/NayukiChiba/VLA-Manipulation.git
cd VLA-Manipulation
export VLA_EXPERIMENT=autodl
uv run --no-project --python 3.12 main.py download --training
```

命令先用标准库检查驱动、设备数和工具，再用 uv 按锁文件安装到项目的 `.venv`。已设置 `UV_PROJECT_ENVIRONMENT` 时沿用该专用环境。它将执行以下核验。

1. 在设备上计算张量并创建离屏上下文。检查 NVIDIA 厂商、实际渲染器、显卡与 CUDA 版本。初始化独立归档标记。
2. 按固定版本缓存场景、SmolVLA 和分词器。用预留初态 0 跑一次仿真，回读视频。超时如实记录，这个回合不计入正式分母。
3. 有完整缓存时读取示范分区、类型和形状，否则准备数据并校验清单摘要。检查 MiniLM 开发集，预取并核对 ACT 的 ResNet18 初始权重。
4. 输出设备、试跑编号、模型及数据摘要。失败时检查相应阶段，修正后用原命令重试。现有 `setup` 仍只检查首帧，普通 `download` 仍用于已发布复核附件。

新终端进入相同仓库并再次导出 `VLA_EXPERIMENT=autodl`。默认 Hugging Face 与 Torch 缓存在数据盘的 `.cache/vla/`，已设置的 `HF_HOME` 和 `TORCH_HOME` 优先。运行训练命令时使用 `.venv/bin/python`，普通 `uv sync` 会移除可选训练组。

## 正式复跑 {#reproduce}

主线配置将三个阶段统一锁定到 `db4129c0707a7384407049fe6640235c7a4dad71`，正式基准签名为 `b6ca1929ef97b1f5ef9ace9bbdb838061c1ba6ba72ed969e68c6126004e4d992`。使用包含完整历史的主线仓库。确认环境自检、全部资产和缓存核验通过后，在同一终端运行。离线模式仅适用于资产已齐备的情况。

```bash
export VLA_EXPERIMENT=autodl
export HF_HUB_OFFLINE=1
.venv/bin/python main.py reproduce --plan
.venv/bin/python main.py reproduce
```

复跑入口依次执行 1,200 条基准、8,000 步 ACT、16 条开发曲线、60 条开发联调及 900 条正式配对。基准完成后复核全部归档，训练第 1,000 步退出后从新进程恢复。按原示范摘要计算的训练编号应为 `act_3a017db91e580430`。同一提交共用一个受管检出。重启后重新设置环境变量并调用同一命令，禁止并发启动单独的训练或评测进程。

```bash
root=/root/autodl-tmp/VLA-Manipulation-archive/outputs
.venv/bin/python main.py audit "$root/studies/benchmark_b6ca1929ef97b1f5" --progress
```

进度复核只给出已核验计数、异常数和下一项。只有完整清单才能导出总体成绩。所有报告和发布附件按这一版正式清单复算。旧的 `VLA_EXPERIMENT=colab` 仅用于[独立预实验](./colab.md#reproduce)。

## 预检

以下为主机诊断命令，在已安装 PyTorch 的目标环境运行。验证 torch.cuda.is_available() 返回 True，渲染器应指向当前显卡。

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
