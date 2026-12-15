# Colab 环境部署

<span id="google-colab-部署"></span>

第一次使用 Colab，先完成一个能带走结果的小实验。连接一张 GPU，挂载 Drive，在同一台机器上独立执行两次 SmolVLA，最后从 Drive 读回两个回合的文件。检查都通过后，再决定是否训练 ACT 或运行四套件基准。

在本机开发、测试和提交代码。Colab 运行已提交的版本，临时磁盘保存环境、模型和训练示范。Google Drive 保存检查点和回合包，[SwanLab](./tracking.md) 用于查看训练曲线。运行时被回收后，临时磁盘里的内容需要重建。

## 从现有进度开始

| 手上已有的条件 | 下一步 | 可以继续的标志 |
| --- | --- | --- |
| 本机有终端或浏览器 | [连接 Colab GPU](./colab/connect-gpu.md) | 确定正在使用的会话，能在远端看到一张 NVIDIA 卡 |
| 已有 GPU 会话 | [挂载 Google Drive](./colab/mount-drive.md) | 项目目录能独立写入、读回和清理测试文件 |
| Drive 已就绪 | [运行 SmolVLA 与训练 ACT](./colab/robot-training.md) | 看见双视角回放、独立运行编号，或首个 ACT 检查点 |
| 上次记录了运行编号 | [核验归档与断点续训](./colab/resume-training.md) | 能读回两个回合、核对批次签名或找到完整训练状态 |
| 需要逐个执行 notebook 单元格 | [Notebook 验证与历史预实验](./colab/notebooks.md) | 确认文件对应的代码版本和验证范围 |

## 第一次跑通两个回合

### 申请会话后立即授权 {#mount}

接入已有运行时先确认会话名。下面两种方式任选一种。

- <span id="用本机-colab-cli"></span>[本机 CLI](./colab/connect-gpu.md#cli) 用户在本机执行 `colab drivemount -s vla-demo /content/drive`，将 `vla-demo` 换成实际名称。
- <span id="直接使用-colab-notebook"></span>[Colab 网页或 VS Code](./colab/connect-gpu.md#notebook) 用户在该运行时执行[挂载单元格](./colab/mount-drive.md#authorize)。

### 确认写入位置 {#storage}

先在远端[检查挂载点和项目标志](./colab/mount-drive.md#check)，再运行[读写测试](./colab/mount-drive.md#probe)。默认只向 Drive 下的 `MyDrive/VLA-Manipulation/` 写项目文件。换卡前先看[如何隔离两次实验](./colab/mount-drive.md#isolate)。

### 安装项目环境 {#install}

[在临时磁盘取得代码并选择平台](./colab/robot-training.md#install)。确认 `download --dry-run` 打印 `platform=colab`，再用 `download --training` 检查 CUDA、NVIDIA EGL、模型、示范和一个预留回合。此时 ACT 还没有开始更新参数。

<span id="平台脚本检查什么"></span>出现挂载或渲染错误时，分别查看[平台脚本的目录检查](./colab/mount-drive.md#check)和[渲染环境检查](./colab/robot-training.md#preflight)。

### 运行两次 SmolVLA {#runs}

在[同一个 GPU 会话](./colab/robot-training.md#runs)里先看首帧，再执行两次 `baseline eval`，保存各自的 `run_id`。两个目录里都应有可播放的视频。用 `baseline verify` 比较条件、步数和首次轨迹差异。

### 把两个回合带走 {#mirror}

[按两个编号同步到 Drive](./colab/resume-training.md#mirror)。返回的 `verified_files` 应为 14。批量评测和 ACT 训练直接向 Drive 归档，单回合同步脚本只接收两次完整的 `eval`。

<span id="新会话恢复两次单回合"></span>在新会话中用原编号[从 Drive 恢复两个回合](./colab/resume-training.md#restore)，再比较视频与动作。

## 开始长任务或恢复进度 {#resume}

- 新实验按[分段评测与训练](./colab/robot-training.md#batch)操作。想先测试断点，可训练到第 1,000 步，核对状态后再续到第 2,000 步。
- 断线后先[判断原会话是否还在写入](./colab/resume-training.md#reconnect)。恢复需要原提交、配置、归档和相同设备。换卡时独立建档，已有结果可做只读核验。
- 准备结束会话时，按[离开前的核对项](./colab/resume-training.md#finish)保存需要的日志、索引和回放。

## 历史 T4 预实验 {#reproduce}

`notebooks/colab/main.ipynb` 锁定早期基准提交 `0f304fc`。只有复核 `benchmark_df9d250036fed68d` 时才使用[历史 notebook 与冻结版本说明](./colab/notebooks.md#frozen)。当前版使用上面的项目命令。AutoDL 的[正式冻结批次](./local-gpu.md#frozen)单独保留。
