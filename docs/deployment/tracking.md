# SwanLab 实验记录

[项目看板](https://swanlab.cn/@NayukiChiba/VLA-Manipulation)中，[4090 D 基准进度](https://swanlab.cn/@NayukiChiba/VLA-Manipulation/runs/wok73vax)按清单顺序展示已核验的回合。横轴为回合序号。累计成功率会受任务先后顺序影响，完整分数按[实验协议](../project/protocol.md)另行计算。

## 训练时查看曲线

`download` 在同一个项目环境里安装 SwanLab、LeRobot 与 PyTorch，依赖锁选用 protobuf 6.33.6。无需另建解释器。在线记录需要在本机被忽略的 `.env` 或进程环境提供 `SWANLAB_API_KEY` 和 `WHU_SWANLAB_WORKSPACE`。不要把密钥写入命令、公开配置或日志。

在 [GPU 环境](./local-gpu.md)完成资源准备后，运行以下两段命令可以验证断点恢复。

```bash
python main.py act train --until 1000
python main.py act resume
```

- `configs/swanlab.yaml` 的 `training_mode: auto` 在两项凭据齐全时使用在线模式，缺少时离线保存。可显式指定 `online` 或 `offline`。在线初始化失败会报错，请核对凭据和网络后从最近的完整状态恢复。
- 每个更新步记录 `train/loss`、`train/norm`。每 2,000 步追加同一步的 `validation/l1`。终端、源代码、环境和硬件探针关闭。在线实验名来自训练编号，云端编号保存在训练目录的 `swanlab/online.id`。迁移训练时一并保留。
- 离线模式将日志写入训练目录的 `swanlab/`，按分段分别保存。登录后按 SDK 提示用 `swanlab sync 日志目录` 上传。切换在线模式不会自动补传此前离线记录。
- 已经启动的历史版本可由本地只读同步归档。旧版 ACT 每 1,000 步提交一次完整的训练历史，曲线随检查点成批更新。回合监控可能滞后于设备上的实际进度。

## 从归档复算

在已激活环境里替换下表的 `KIND` 和 `SOURCE`。默认 `mode: offline`。核对 `outputs/runs/tracking/<类型>_<摘要>/series.json` 后，在命令末尾加 `--online` 可单独上传复算结果。

```bash
python main.py track KIND SOURCE
```

| KIND | SOURCE | 横轴与验收 |
| --- | --- | --- |
| language | `outputs/runs/diagnostics/instructions/<摘要>.json` | 1，检查文件名、模型、数据与样本数 |
| training | 归档内的 `training/act_*` 目录 | 完整训练历史、更新步与定期验证 |
| benchmark | `studies/benchmark_*` 目录 | 三个种子，须核验 1,200 回合 |
| controlled | `studies/controlled_*` 目录 | 三个种子，须核验 900 回合与 60 个配对块 |

在线与离线回执分别保存。复算入口和实时训练使用不同实验，切勿将种子间的连线解释为训练进展。SwanLab 只保存选定的指标，原始日志、视频和恢复状态见[归档迁移](../project/reproduction.md)。

## 核对云端

在已登录的终端替换 `RUN_ID`。第一条查看指标名，第二条查看最新步号与统计值。

```bash
swanlab api run series NayukiChiba/VLA-Manipulation/RUN_ID
swanlab api run summary NayukiChiba/VLA-Manipulation/RUN_ID
```

[开发实验 reoxyum8](https://swanlab.cn/@NayukiChiba/VLA-Manipulation/runs/reoxyum8) 关联文件摘要 `73211803`。CLI 回读包含 12 次正确选择、0 次错误替换与 23.60 ms 的 CPU 检索中位数。该记录只检查文本选择与日志传输。
