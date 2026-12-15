# 无语言 ACT 对照

ACT（Action Chunking with Transformers）学习从当前观测预测一段连续动作。本项目用一套权重完成四项操作。策略只看外部相机、腕部相机和 8 维本体状态。任务编号、指令、目标物体位置均不进入策略。它与 SmolVLA 的训练分布和网络结构都不同，两者的成功率差不能单独归因于语言。

**想先跑通训练**，按[训练输入](#训练输入)、[分段与恢复](#分段与恢复)、[核验与导出](#check)依次操作。要调整数据加载进程数，在正式训练前[单独测速](#benchmark)。**想复查实现**，从[一个批次的生成过程](#batch)跟到[选模规则](#选择规则)。本页数值是默认配置和随仓库清单的统计，训练成绩以对应运行的归档为准。

## 训练输入

在已通过[资源自检](../../deployment/local-gpu.md)的单卡 Linux 训练机上，进入仓库根目录并激活项目环境。首次准备需要联网获取示范及 ResNet18 初始权重。确认没有其他进程在同一归档写入，训练期间避免并行做推理计时。

```bash
git status --short
git rev-parse HEAD
python -c "from configs import paths; print(paths.dataset_dir, paths.archive_dir)"
python main.py act data check
```

1. 保留提交号。仅 `configs/platform.yaml`、`configs/parallel.yaml` 和 `configs/act_loader.yaml` 可有未暂存的修改。修改代码或训练超参数会改变训练计划。[回合并行开关](./configuration.md#parallel)只影响评测，ACT 训练数据预取单独配置。
2. 核对两处路径。训练从 `dataset_dir` 读取示范，向 `archive_dir/training/` 写状态与权重。云端归档可能位于仓库之外，见[目录与迁移](../usage/reproduction.md)。
3. 对照[四任务示范](./dataset.md#check)。清单应为 165 条轨迹、26,944 帧，摘要与 `configs/training.yaml` 的 `dataset_sha256` 完全一致。训练入口还会再校验一次。缺文件先回到[下载与解码](./dataset.md#prepare)。
4. 若需在线记录，开训前按 [SwanLab 指南](../../deployment/tracking.md)检查凭据。默认 `training_mode: auto` 在缺少凭据时使用离线日志。模型、优化器和随机数状态由训练归档保存。

## 选择数据加载进程数 {#benchmark}

默认由一个进程同步读取示范并训练。若 GPU 经常等待读盘，可让 CPU 工作进程提前读取双相机图像、状态和动作。**始终只有一个训练进程持有模型、执行反向传播并更新参数**。多进程只改变数据准备方式，正式训练仍按相同种子和绝对步号抽样，每步处理 16 个样本，共更新 8,000 步。

### 先在目标设备上测速

确认 `act data check` 已通过、视觉骨干权重已准备好，且没有其他任务占用这张卡。进入已激活环境的仓库根目录，执行一次下列命令。

```bash
python main.py act benchmark
```

命令从 [`configs/act_loader.yaml`](https://github.com/NayukiChiba/VLA-Manipulation/blob/main/configs/act_loader.yaml) 读取设置，不需要额外参数。

| 字段 | 默认值 | 用途 |
| --- | --- | --- |
| `workers` | `0` | 正式训练和恢复时额外启动的 CPU 进程数。0 表示主进程同步读取 |
| `candidates` | `[0, 1, 2, 4, 8]` | 依次测速的工作进程数，0 是同步参照。组与组之间不同时运行 |
| `warmup` | `20` | 每组先执行的预热更新数，排除加载器启动及 CUDA 初始化耗时 |
| `steps` | `100` | 每组预热后计时的更新数。正式训练预算由 `configs/training.yaml` 的 `steps` 单独控制 |

每组重置随机种子并重新创建 ACT 和 AdamW，使用相同的示范批次实际更新网络。默认五组各运行 120 步，共 600 步，其中每组后 100 步计时。测速权重不用于正式训练，测速也不改变现有训练进度。完整复现不会自动执行这组额外测试。

### 判断是否值得开启

终端先打印 `benchmark=act_<编号> commit=<提交>`。每次测速单独写到 `paths.archive_dir/benchmarks/act_<编号>/`。查看该目录的 `result.json`，用 `updates_per_second` 比较每秒完成的优化器更新数，再结合 `gpu_utilization_pct` 和 `peak_gpu_memory_mib` 查看整卡平均利用率及采样到的显存峰值。`peak_allocated_bytes` 是本进程 PyTorch 的显存分配峰值。只看到一瞬间的 GPU 利用率，无法判断每步节省了多少时间。

| 文件 | 用途 |
| --- | --- |
| `plan.json` | 核对执行提交、示范摘要、训练与加载配置 |
| `workers_N.json` | 核对 N 个工作进程时的吞吐、显存和逐步训练记录 |
| `gpu_N.csv` | 按时间查看该组 GPU 利用率和显存变化 |
| `result.json` | 对比全部候选的汇总及建议值 `recommended_workers` |

推荐规则在正进程数中比较，取吞吐达到其中最快值 **98%** 的最小进程数，避免为少量提升占用过多 CPU。再与 `workers=0` 的同步参照比较。如果同步更快，可以继续用 0。增加进程数会增加内存、共享内存和文件句柄消耗，遇到共享内存不足时先降低 `candidates` 里的最大进程数。

### 采用测速结果

测速不会改写配置或自动启动训练。将 `workers` 设置为选定值后，按下节训练。也可仅对本次命令覆盖配置。下面假设选定 2 个工作进程，先跑到第一个断点，再恢复至完整预算。**2 只用于演示命令**，应按本机结果替换。这组命令和下节默认训练示例任选一组。

```bash
VLA_ACT_LOADER_WORKERS=2 python main.py act train --until 1000
VLA_ACT_LOADER_WORKERS=2 python main.py act resume
```

进程变量只作用于它所在的那条命令。多进程训练在 `training/act_<摘要>/loader.json` 留下实际设置。预取进程数不参与训练签名，恢复时保持原设置并保留该文件。测速目录的 `act_…` 编号只用于找回测速记录，下面的 `ACT_RUN` 取自正式训练目录。

## 分段与恢复

### 跑到第一个检查点 {#train}

以下是手动验证断点的流程。若已用 `python main.py reproduce` 启动完整流水线，继续沿用原入口。流水线会自行启动训练和恢复进程。

```bash
python main.py act train --until 1000
```

`--until` 指**绝对更新步号**。不带该参数的 `python main.py act train` 从新计划直接训练到 8,000 步。两种起跑方式任选一种。默认每 1,000 步保存一次，可以选择 1,000 至 8,000 中任一千的整数倍。

观察终端，按以下顺序确认进展。尖括号表示程序打印的实际值。

```text
SwanLab <online 或 offline> run=<记录编号> start=0
act_<16位摘要> start 0 stop 1000 loader_workers <工作进程数>
ACT step=1/8000 train/loss=<数值> train/norm=<数值> ...
checkpoint 1000 <状态文件的完整摘要>
```

- 保存第二行的整个 `act_…` 目录名，或从本段结束时的 JSON 读取 `run`。后续命令中的 `ACT_RUN` 都指这个值。第一行的编号只用于定位 SwanLab 记录。
- 当前源码每步记录标量，终端在本段第一步、每 100 步、验证步打印指标。`checkpoint` 表示状态和索引均已写完。第 1,000 步没有验证候选，因此 `validation` 应为 `[]`，也没有最终 `result.json`。
- 运行编号由 `plan.json` 原始字节的 SHA-256 前 16 位生成。计划含完整提交号、训练配置和 `act data check` 返回的数据摘要。`--until` 只控制本次进程终点，不改变计划。

### 核对归档并找到运行编号 {#run-id}

下面的 Python 代码只读计划和 JSON 索引，不加载 Torch 权重。可在仓库根目录的 Python 解释器中运行。若目录下有多次训练，按提交、清单和进度选择正确的一次，不要按目录修改时间猜测。

```python
import json
from hashlib import sha256

from configs import paths

root = paths.archive_dir / "training"
print("training", root)
for plan_file in sorted(root.glob("act_*/plan.json")):
    folder = plan_file.parent
    raw = plan_file.read_bytes()
    plan = json.loads(raw)
    signature = sha256(raw).hexdigest()
    assert folder.name == "act_" + signature[:16]
    print(folder.name, plan["commit"], plan["dataset"]["sha256"])
    loader = folder / "loader.json"
    if loader.is_file():
        print("loader_workers", json.loads(loader.read_bytes())["workers"])
    records = sorted(folder.glob("step_*.json"))
    if records:
        last = json.loads(records[-1].read_bytes())
        assert last["signature"] == signature
        print("step", last["step"], "loss", last["history"][-1]["loss"])
        print("state present", (folder / last["file"]).is_file())
    else:
        print("no checkpoint")
    print("result present", (folder / "result.json").is_file())
```

默认 8,000 步训练结束后，`archive_dir/training/act_<16位摘要>/` 中应包含下列文件。若只完成第一段，先确认有计划、对应状态文件和索引。

| 文件 | 保存时机与内容 | 使用方式 |
| --- | --- | --- |
| `plan.json` | 启动时写入冻结的训练协议 | 恢复时与当前计划逐字节对照 |
| `loader.json` | 当前版开始训练时记录实际工作进程数，同步模式为 0 | 恢复、换检出前核对 `workers` |
| `state_01000_<16位摘要>.pt` 等 8 份 | 每 1,000 步保存网络、AdamW、CPU 和 CUDA 随机数状态、步号、历史、验证与累计用时 | 用于继续更新参数 |
| `step_01000.json` 等 8 份 | 状态文件完成后，写其名称、完整 SHA-256、计划签名、设备、累计秒数、历史和验证 | 恢复先查最新索引。离线读取曲线用 `history` 和 `validation` |
| `act_02000_<12位摘要>.safetensors` 等 4 份 | 每 2,000 步验证后写候选模型参数 | 用于候选回放、正式评测与推理，缺少优化器和随机数状态 |
| `result.json` | 仅到达完整预算时写入，含 `run`、`step`、`parameters`、`validation`、`selected` 和 `stats` 等 | 决定最终使用哪份候选和归一化统计 |
| `swanlab/online.id` | 当前版本在线记录时保存 | 续训时接回对应的在线实验。外置归档时 SDK 日志另存在 `sdk_dir` 下 |

### 从最近一次保存继续 {#resume}

在原设备和同一版本上，重新激活环境并核对示范。下面两条命令依次把第一段训练续到 2,000 步，再续到完整预算。若已经超过第 2,000 步，直接运行第二条。

```bash
python main.py act resume --until 2000
python main.py act resume
```

`act resume` 根据生效配置重新计算编号，**不接受运行编号参数**。恢复进程读取最近的 `step_*.json`，核对文件名、状态 SHA-256、计划签名和步号，加载模型、优化器、随机数状态及历史。若第 3,450 步断开，最后一份完整索引是第 3,000 步，则从 3,001 开始更新。已经计算但未持久化的 450 步会重做。

仅有匹配的 `plan.json` 而没有任何索引时，`resume` 会从第 1 步开始。已有最新索引但状态损坏时程序会停止，不能当作新训练。保留现场，从同一运行的备份恢复成对的索引与状态，再校验。完整迁移应复制整个训练目录，包含所有候选和可用的日志。

## 核验与导出 {#check}

训练完成后，将下面的 `ACT_RUN` **替换为完整的 `act_…` 运行编号**。先用第一条检查最终选择和文件，后两条按需执行。

```bash
python main.py act check ACT_RUN
python main.py act curve ACT_RUN
python main.py act save ACT_RUN outputs/runs/model
```

| 操作 | 前置条件与行为 | 如何确认 |
| --- | --- | --- |
| `check` | 读取计划和完成记录，重算入选项并校验入选权重字节，不训练也不启动仿真 | 输出 `step`、`l1`、`valid_elements`、`file`、`sha256` 等。这里的 `step` 是入选步号，可早于最后一步 |
| `curve` | 需要 GPU、仿真环境和全部候选。每个候选都用原句条件、开发初态 46 在四个套件的任务 0 执行闭环评测 | 共 4 × 4 = 16 个开发回合。查看返回的 `checkpoints` 及 `archive_dir/eval/curve_<步号>_<摘要>/`。已核验的同名回合会跳过 |
| `save` | 除入选权重外，还需与训练匹配的示范清单和本机已有的 SmolVLA 快照。指定新的输出目录，已有同名异内容文件会被拒绝覆盖 | 生成入选 `.safetensors`、`manifest.json`、`policy.json`。后者包含训练、检索、调度、归一化信息和基座引用。见[加载与单回合验证](./policy.md#推理包与最小验证) |

评测五组策略时继续使用原始 `ACT_RUN`。按[实验协议](../experiments/protocol.md)先运行 `python main.py ablate pilot ACT_RUN`，核对 60 个联调回合，随后运行 `python main.py ablate run ACT_RUN`。这两条命令读取训练归档，无需提前导出推理包。

## 从轨迹到训练批次 {#batch}

[`configs/training.yaml`](https://github.com/NayukiChiba/VLA-Manipulation/blob/main/configs/training.yaml) 固定采样和更新参数。一次训练样本以 `(轨迹号, 轨迹内起始帧号)` 定位。训练集 131 条示范展开为 21,197 个时间点。每次更新在这些时间点中等概率、有放回抽取 16 个。因此较长轨迹被抽到的机会更大。

下面用随仓库的参考清单和项目中的[采样函数](https://github.com/NayukiChiba/VLA-Manipulation/blob/main/src/vla_manipulation/domain/learning/training.py)复算第 1,001 次更新。这个开发示例只读清单，不需要训练数据数组、模型或 GPU。

```python
import json

from configs import paths, training_config
from src.vla_manipulation.domain.learning.training import indices, sample_batch, window

manifest = json.loads(
    (paths.root / "tests/fixtures/reference/dataset.json").read_bytes()
)
cfg = training_config
train = indices(manifest, "train")
batch = sample_batch(train, cfg["seed"], 1001, cfg["batch_size"])
print(len(train), len(batch), batch[:2])
print(window(255, manifest["lengths"]["8"], cfg["chunk_size"]))
```

默认 Python 3.12 与默认配置下，第一行输出 `21197 16 [(1493, 5), (599, 60)]`。每步使用 `Random(f"{seed}/{step}")` 生成抽样序列，因此能直接重建第 1,001 步，无需先采样 1,000 次。这个性质只保证样本顺序，不保证跨设备数值逐比特相同。

第二行输出 `(259, 46)`。以轨迹 8 的第 255 帧（从 0 开始）为起点，剩余可用动作是第 255 至 258 帧，终点 259 不包含在窗口内。50 步的目标中有 4 步有效、46 步填充，绝不能读入下一条轨迹。

[`training_batches`](https://github.com/NayukiChiba/VLA-Manipulation/blob/main/src/vla_manipulation/infrastructure/datasets/prefetch.py) 在主进程按绝对步号生成每批索引。同步模式直接调用 `Demonstrations.batch`。开启预取后，PyTorch `DataLoader` 用 `spawn` 启动 CPU 工作进程，每个进程可预取两批，加载器使用独立的随机数生成器。主进程按采样顺序接收批次，即使后一个批次先读完，也不会颠倒更新顺序。

[`RawBatches`](https://github.com/NayukiChiba/VLA-Manipulation/blob/main/src/vla_manipulation/infrastructure/datasets/batches.py) 以只读内存映射打开轨迹数组，保留 `uint8` 双相机图像以减少跨进程传输。主进程的 `Demonstrations.prepare` 将批次移到 GPU，调用 [`Transform.observations`](https://github.com/NayukiChiba/VLA-Manipulation/blob/main/src/vla_manipulation/infrastructure/datasets/transforms.py) 变换输入。下表列出默认一个批次进入网络前的张量。

| 键 | 形状与类型 | 处理 |
| --- | --- | --- |
| `observation.images.image` | `[16, 3, 256, 256]`，float32 | 外部相机，取起始帧，HWC 转 CHW，除以 255 后按通道标准化 |
| `observation.images.image2` | `[16, 3, 256, 256]`，float32 | 腕部相机，与同一时刻外部画面同步 |
| `observation.state` | `[16, 8]`，float32 | 位置 3 维、轴角 3 维、两指关节 2 维，使用训练统计前 8 列 |
| `action` | `[16, 50, 7]`，float32 | 从当前帧开始的动作，用训练统计后 7 列标准化，再把填充位置设为 0 |
| `action_is_pad` | `[16, 50]`，bool | `True` 表示填充，对应的 7 个动作数值均不计入误差 |

图像采用 ImageNet 的 RGB 均值 `[0.485, 0.456, 0.406]`、标准差 `[0.229, 0.224, 0.225]`。状态和动作按 `(原值 − 均值) / 标准差` 变换。推理时用同一批统计执行逆变换，先乘动作标准差再加均值。默认一次预测 50 步，只取前 10 步交给[控制器](./policy.md)，环境提前成功或终止即停止。

## 一次更新如何执行 {#update}

[`make_act`](https://github.com/NayukiChiba/VLA-Manipulation/blob/main/src/vla_manipulation/infrastructure/policies/act.py) 为 LeRobot 0.7.1 的 `ACTPolicy` 配置双视角、状态和动作特征。新训练使用 `ResNet18_Weights.IMAGENET1K_V1` 初始化视觉骨干，有状态可恢复时直接加载训练权重。

1. **生成预测。** 两路相机共用 ResNet18。训练时变分编码器利用状态和有效的示范动作估计潜变量分布。Transformer 结合采样的潜变量、当前状态和视觉特征，输出 50 个七维动作。推理时潜变量取全零，无需提供未来动作。
2. **计算损失。** `train/l1_loss` 是标准化预测与目标在全部有效动作元素上的平均绝对误差。`train/kld_loss` 把相对标准正态分布的 KL 散度逐潜变量维求和，再对批次取均值。默认 `train/loss = train/l1_loss + 10 × train/kld_loss`。这是连续动作回归，仿真成功率需从独立闭环评测取得。
3. **更新参数。** [`optimize_batch`](https://github.com/NayukiChiba/VLA-Manipulation/blob/main/src/vla_manipulation/infrastructure/training/act_steps.py) 清空梯度，检查损失有限后反向传播。按全局梯度范数上限 1 裁剪，再执行 AdamW。记录的 `train/norm` 是裁剪前的范数，超过 1 本身并不表示裁剪失效。
4. **验证、保存与记录。** 到验证步先计算误差并写候选，再按保存周期写状态和索引，最后记录本步标量。时间统计来自分段训练循环，含批次读取及验证，恢复前保存的累计秒数会延续。安装、模型初始化和断开等待不计入这段时间。

| 默认配置项 | 数值 | 约束或影响 |
| --- | --- | --- |
| `seed`、`batch_size` | 42、16 | 初始化和采样使用训练种子，验证样本数必须是批量大小的整数倍 |
| `lr`、`backbone_lr`、`weight_decay` | 0.0001、0.00001、0.0001 | 主体和视觉骨干采用两组学习率 |
| `kl_weight`、`clip_norm` | 10、1 | 分别控制 KL 项权重和梯度裁剪上限 |
| `chunk_size`、`n_action_steps` | 50、10 | 实际取用的动作数须大于零且不超过预测长度 |
| `steps`、`validate_every`、`save_every` | 8,000、2,000、1,000 | 总步数是验证周期的整数倍，验证周期是保存周期的整数倍 |
| `validation_samples` | 512 | 取自留出的 5,747 个时间点，固定为 32 批 |

### 在开发机上重演一次断点恢复 {#trace}

下面调用真实的 `train_segment`，把优化、验证、落盘和上报换成只记顺序的函数。使用默认训练配置，从已完成的第 1,000 步继续到第 2,000 步。这个例子只需[轻量环境](../usage/quickstart.md#offline)，没有模型更新、文件写入或网络请求。

```python
from configs import training_config
from src.vla_manipulation.application.use_cases.training.optimization import (
    train_segment,
)

events = []
end = train_segment(
    training_config,
    1000,
    2000,
    update=lambda step: events.append(("update", step)),
    validate=lambda step: events.append(("validate", step)),
    save=lambda step: events.append(("save", step)),
    report=lambda step: events.append(("report", step)),
)
print(end, len(events))
print(events[:2])
print(events[-4:])
```

```text
2000 2002
[('update', 1001), ('report', 1001)]
[('update', 2000), ('validate', 2000), ('save', 2000), ('report', 2000)]
```

1,000 次更新各上报一次，另外验证一次、保存一次，所以共有 2,002 个事件。把终点改成 1,500 再试，程序会在第一次更新前拒绝执行，因为该步不在保存周期上。要核对检查点内的真实内容，再看[状态和索引](#run-id)。

::: details 展开实际的分段循环和选模函数

<<< ../../../src/vla_manipulation/application/use_cases/training/optimization.py

:::

## 选择规则

程序从 34 条验证轨迹中展开 5,747 个时间点，以 `Random(42).sample` 不放回抽取 512 个。第 2,000、4,000、6,000、8,000 步均使用同一组起点，验证前切换评估模式并重置策略。

`evaluate_actions` 从批次中取出目标和掩码，模型只看当前观测。对未填充位置累加标准化绝对误差，再除以有效动作元素总数 `valid_elements`。例如仅剩 4 步的窗口会贡献 28 个有效元素。这里不含 KL 项，数值与训练总损失不能直接比较。

最终按 `(l1, step)` 升序选第一份候选，误差相同时保留更早的版本。**验证误差决定选模，开发回放衡量控制效果，正式评测用于比较策略。** 后两者均不参与选模。

## 从命令定位源码 {#code}

以下路径相对于 `src/vla_manipulation/`。要调试某个阶段，先看对应行中的输入和函数。

| 排查目标 | 文件与函数 | 核对位置 |
| --- | --- | --- |
| 参数传到了哪里 | `launchers/args/training/act.py` 的 `register`、`launchers/cli.py` 的 `main` | 子命令、`--until`、运行编号、导出目录 |
| 如何测速与预取 | `infrastructure/training/benchmark.py` 的 `benchmark`、`infrastructure/datasets/prefetch.py` 的 `training_batches` | 每组预热与计时范围、采样顺序、预取深度和推荐进程数 |
| 为什么生成了新编号 | `api/_wiring.py` 的 `train`、`application/use_cases/training/session.py` 的 `train_session` | 数据摘要、有效训练配置、提交号 |
| 如何分段 | `infrastructure/training/act_training.py` 的 `fit`、`application/use_cases/training/optimization.py` 的 `train_segment` | 起止步号、更新与验证顺序、`choose_checkpoint` |
| 断点与候选如何落盘 | `infrastructure/training/checkpoints.py` 的 `save_state`、`restore`、`save_candidate` | 索引签名、状态摘要和候选文件 |
| 日志为何缺一项 | `infrastructure/reporting/training.py` 的 `training_log`、`domain/reporting/series.py` 的 `training_metrics` | 当前模式、首次更新步、模型返回的损失分项与验证间隔 |
| 权重能否使用 | `infrastructure/storage/checkpoints.py` 的 `check_act`、`infrastructure/storage/bundle.py` 的 `export_model` | 最低验证误差、权重摘要、示范统计与基座快照 |

## 常见中断 {#errors}

| 现象 | 下一步 |
| --- | --- |
| 训练终点不在预算内，或分段不能回退 | 用绝对步号。默认已到 3,000 步，再跑 1,000 步应指定 `act resume --until 4000` |
| 已存在同配置训练 | 先查归档。未完成用 `resume`，已完成用 `check`。独立重跑应使用分开的归档根目录 |
| 没有完全匹配的恢复计划 | 比较 `git rev-parse HEAD`、`plan.json`、`act data check` 和生效的 `archive_dir`。旧实验按[冻结版本说明](../../deployment/local-gpu.md#reproduce)恢复 |
| 训练中断后 `act check` 找不到结果 | 先查 `step_*.json` 确定进度。确认未在写入后恢复到完整预算，检查生成的 `result.json` |
| 恢复时提示 `loader.json` 归档冲突 | 核对原记录和 `VLA_ACT_LOADER_WORKERS` 是否一致，以原进程数恢复。不要删除或改写原记录 |
| 非有限损失或梯度 | 保留报错步号，利用采样示例复建当步轨迹和帧号，检查原数组有限性、训练统计与上次断点 |
| 导出找不到基座文件 | 在同一环境先运行 `python main.py baseline describe`。确认本机已有对应修订的 SmolVLA 文件，再执行 `act save` |

离线回归可在开发机执行 `python -m pytest -q tests/test_training.py tests/test_bundle.py`。这些测试覆盖采样、分段、选模和推理包边界。方案背景见 [Issue #9](https://github.com/NayukiChiba/VLA-Manipulation/issues/9)。实际训练、续跑和各组评测是否完成，应以对应的计划、日志、状态与回合文件核对。
