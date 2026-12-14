# SwanLab 实验记录

原始证据优先保存在隔离的 Drive 项目目录。训练和评测不依赖跟踪服务。需要对比曲线时，在另一个干净检出里执行 `track`，程序先复核归档，再将白名单内的数值另存为 `outputs/tracking/<类型>_<摘要>/series.json`。不向 SDK 传入原始文本、图像、环境变量或路径作为指标。

## 记录环境

在 Colab 的记录工作区运行以下命令。SwanLab 0.10.7 与仿真所用的 protobuf 版本不同，两个可选组互斥。不要同步到正在评测的解释器。

```bash
export UV_PROJECT_ENVIRONMENT=/content/py-env/vla-tracking
uv sync --locked --extra tracking --no-dev --python 3.12
tracker="$UV_PROJECT_ENVIRONMENT/bin/python"
root=/content/drive/MyDrive/VLA-Manipulation/outputs
"$tracker" main.py track language "$root/language/7321180371094b13eda8e8dc9527386233c54c51cefcc0dc43e49db9601562a6.json"
```

默认离线。上传前检查本地的 `series.json`。在线时只向当前进程提供 `SWANLAB_API_KEY` 和 `WHU_SWANLAB_WORKSPACE`，在相同命令末尾加 `--online`。禁止把密钥、完整环境文件或登录凭据放进 notebook、Drive 或 Git。目标限定为独立的公开项目 `VLA-Manipulation`。终端捕获、硬件监控与环境探针关闭。

## 来源与横轴

| 类型 | 来源 | 步号 | 复核条件 |
| --- | --- | --- | --- |
| language | 一份开发记录 JSON | 1 | 文件摘要、模型配置、数据清单和样本数 |
| training | `training/act_*` 目录 | 实际更新步 | 完整训练历史和定期验证记录 |
| benchmark | `studies/benchmark_*` 目录 | 评测种子 | 全部 1,200 个包通过复算 |
| controlled | `studies/controlled_*` 目录 | 评测种子 | 900 个包与 60 个配对块全部通过复算 |

同一份来源在本地按模式分别保存回执。已有回执时直接返回。跨会话重试前先检查历史实验并恢复回执，防止重复上传。用回执的实际运行编号通过 SDK 配套的 CLI 回读。评测曲线的横轴代表不同种子，连线不表示学习进展。

```bash
"$UV_PROJECT_ENVIRONMENT/bin/swanlab" api run series "$WHU_SWANLAB_WORKSPACE/VLA-Manipulation/$RUN_ID"
```

## Colab 回读

[开发实验 reoxyum8](https://swanlab.cn/@NayukiChiba/VLA-Manipulation/runs/reoxyum8) 关联文件摘要 `73211803`。通过 CLI 的 `series` 和 `summary` 回读，五个键中包含 12 次正确选择、0 次错误替换与 23.60 ms 的 CPU 检索中位数。这一记录仅检查文本选择与日志传输。
