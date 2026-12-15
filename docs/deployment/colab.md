# Google Colab 部署

2026 年 12 月 14 日，`vla-m1` 分配到 Tesla T4（15 GiB），系统 Python 为 3.13.18。已验证 Google Drive 挂载和项目目录读写。项目通过 uv 单独使用 Python 3.12，已验证 EGL 双视角渲染和策略执行。重新申请运行时后需要重新核对设备和挂载状态。

## 存储隔离

Drive 挂载点为 `/content/drive`。本项目仅在 `/content/drive/MyDrive/VLA-Manipulation/` 下归档，禁止向其他项目目录写入或从整个云盘根目录批量同步。挂载后先确认挂载点有效及 `MyDrive` 可见，避免误写入会话临时磁盘。

| 项目内路径 | 用途 |
| --- | --- |
| `outputs/runs/<run_id>/` | 逐步日志、回合摘要、首末帧和视频 |
| `configs/snapshots/<run_id>/` | 与同一运行编号对应的脱敏参数快照 |

保留仓库内的相对路径，按运行编号复制，遇到同名归档先核对摘要。源码、虚拟环境和模型缓存留在运行时本地。不要归档 `.env`、令牌、CLI 状态或包含本机路径的仿真器配置。创建目录不会自动同步评测产物。

## 启动与持久化

1. 选择 GPU 运行时，在首次导入仿真包前为独立进程设置 `MUJOCO_GL=egl` 和 `MPLBACKEND=Agg`。检查 Python、驱动、PyTorch 和设备可见性。
2. 将代码和解压后的缓存放在会话本地磁盘。挂载个人 Drive，建立独立实验目录，先写入并重新读取一个小文件。
3. 按[上游说明](https://huggingface.co/docs/lerobot/libero)准备 LeRobot、SmolVLA 与 LIBERO。锁定版本后重启内核，复核加载的包路径与 EGL 设置。
4. 运行[单回合验收](../course/plan/m1-environment.md)，将完成的配置、日志和回放复制到持久目录，比较文件大小和摘要。

### 在独立环境中启动

Colab 内核会向子进程传递 `MPLBACKEND=module://matplotlib_inline.backend_inline`。只有运行依赖的虚拟环境缺少该内核插件，LIBERO 导入 Matplotlib 时会报 `ValueError: Key backend`。在子进程内指定无界面的 Agg 后端，内核本身仍可显示图表。EGL 单独负责 MuJoCo 渲染。

在运行时本地的仓库根目录执行以下命令。若使用 notebook，将它们放入同一个 `%%bash` 单元格，环境变量不会传递到后续单元格。

```bash
export UV_PROJECT_ENVIRONMENT=/content/py-env/VLA-Manipulation
export MUJOCO_GL=egl MPLBACKEND=Agg TOKENIZERS_PARALLELISM=false
uv sync --locked --extra simulation --no-dev --python 3.12
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
export __EGL_VENDOR_LIBRARY_FILENAMES=/content/vla-nvidia-egl.json
printf '%s\n' '{"file_format_version":"1.0.0","ICD":{"library_path":"libEGL_nvidia.so.0"}}' > "$__EGL_VENDOR_LIBRARY_FILENAMES"
"$UV_PROJECT_ENVIRONMENT/bin/python" main.py setup
```

### 确认实际渲染器

本次运行时具备 `libEGL_nvidia.so.0`，但系统 EGL 供应商目录只有 Mesa 配置。只看 `nvidia-smi` 或 `MUJOCO_GL` 无法确认图像由谁渲染。上面的 GLVND 配置仅供本项目子进程读取，无需改动系统文件。用相同环境核对以下输出，本次是 `Tesla T4/PCIe/SSE2`。如果返回软件设备、初始化报错或没有驱动库，暂停计时实验并检查运行时。

```bash
"$UV_PROJECT_ENVIRONMENT/bin/python" - <<'PY'
import mujoco
from OpenGL import GL

context = mujoco.GLContext(256, 256)
try:
    context.make_current()
    print(GL.glGetString(GL.GL_RENDERER))
finally:
    context.free()
PY
```

场景和权重均已按修订缓存后，可在独立进程中加 `HF_HUB_OFFLINE=1` 复跑，避免在每次重置前重新检查远端资源。

## 笔记本与证据回读

- `tests/colab/test_drive_mount.ipynb` 在项目内写入、读取、清理唯一探针。首次接入新盘时先在 MyDrive 内建立 `VLA-Manipulation/README.txt` 项目标志。不要使用其他课程的标志文件。
- `tests/colab/test_gpu.ipynb` 在安装完锁定环境后检查 CUDA 张量与渲染设备。
- `notebooks/colab/main.ipynb` 单独检出 PR #5 的原始提交 `0f304fc`。按顺序执行，默认只列出清单。确认没有运行中的写入进程，再选择开发或正式模式。详见[实验协议](../project/protocol.md)。

M1 分支合入后可用以下命令双向同步两次独立评测。命令需在包含 `archive` 的主线工作区执行，冻结的基准提交不含该命令。只接受运行编号，每次检查 14 个文件。两边已有的文件必须相同。新目录恢复时先执行带 `--restore` 的命令。

```bash
first=smolvla_libero_spatial_s42_20261214T153544449552Z
second=smolvla_libero_spatial_s42_20261214T153657015265Z
"$UV_PROJECT_ENVIRONMENT/bin/python" main.py archive "$first" "$second"
"$UV_PROJECT_ENVIRONMENT/bin/python" main.py archive "$first" "$second" --restore
```

### 已验证边界

当前 T4 的独立工作目录双向复核通过。归档时会拒绝缺文件、目标冲突和符号链接。Drive 检查单元执行通过，GPU 探针和评测命令已在独立进程执行。完整笔记本串行重跑和新运行时恢复仍待验证。不要在计时实验中重装环境或额外启动 GPU 作业。

## 中断与恢复

新会话先核对代码与权重修订、任务表、配置和种子。仅跳过已有完整终止记录和可读视频的回合。残缺记录单独保留，按原条件重跑。训练续跑需验证优化器状态和更新步数。凭据通过运行时秘密管理注入，保存 notebook 前清查输出。


## Colab 历史试跑的串行复跑 {#reproduce}

以下仅用于核对 T4 的原计划。使用前执行 `export VLA_EXPERIMENT=colab` 选择旧清单。正式实验统一使用 [AutoDL 单卡版本](./local-gpu.md#reproduce)。

在完整克隆的主线目录内先执行 `git fetch origin refs/pull/5/head`，以获取合并前的基准提交。按上文设置独立解释器与 EGL。主线命令 `python main.py reproduce --plan` 可离线查看版本，不访问 GPU 或 Drive。去掉 `--plan` 后会执行下表各阶段，`--through` 的值指定最后一个阶段，默认到 `controlled`。

| 阶段 | 提交 | 执行与复核 |
| --- | --- | --- |
| benchmark | `0f304fc` | 从同名归档恢复，用 [audit](../project/protocol.md) 检查完整 1,200 条与计划摘要 |
| training | `3ca7d5c` | 重用或重新准备 165 条示范，核对训练统计。首次在 1,000 步停止，从新进程恢复至 8,000 步。校验选中权重 |
| curve | `548989d` | 验收每个验证权重的 4 个开发初态 |
| pilot | `548989d` | 复核开发初态下的 60 个包及配对一致性 |
| controlled | `548989d` | 恢复并复算正式 900 条，每个完整块包含 15 个包 |

程序在当前仓库的 `outputs/reproduction/<提交号>` 下用 Git worktree 建立三个独立检出。训练与配对共用本机 `outputs/dataset` 缓存，训练编号根据登记提交、配置与缓存摘要计算。本次缓存预期编号为 `act_016775eb06a99149`。重启后需恢复或重建本地示范缓存。不要在实验检出中放置 dotenv 文件或更改代码。调用前清除其他实验覆盖，仅保留 `VLA_EXPERIMENT=colab`。

每个子进程退出后才进入下一项。程序检查项目挂载标志，复核归档时将统计写入本机 `outputs/audits`。每份正式输出按回合或检查点持久化，完整目录在 Drive 的 `outputs/studies` 和 `outputs/training` 下。流程遇到损坏包、版本不一致或模型加载问题时立即停止，保留原始材料。运行时断开后再次调用同一命令。进程锁仅协调当前 Colab 上的 `reproduce`，无法拦截另一台机器或单独调用的 `study`、`train`、`ablate`。
