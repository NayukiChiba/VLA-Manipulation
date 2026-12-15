# AutoDL 单卡运行与接续

在数据盘新建实验并设好平台后，可以[一键复现](../project/usage/quickstart.md#gpu)。已有实验先核对版本和归档，避免启动第二个进程。

同一台实例上可能同时留着源码、单回合试跑、早期批次和正在执行的正式实验。接手时先找出**哪个进程在写、使用哪个提交、写到哪个目录**。看到 SSH 断开或 SwanLab 暂时没有新点，先保留现场。

## 已验证的运行与恢复范围

- [正式批次](../project/experiments/protocol.md#measured)固定同一张卡。ACT 在第 1,000 步恢复并完成 8,000 步。基准和受控回合各自保留原执行提交。
- 独立检出 `600a844` 后验证 GPU、EGL、基座和 ACT 加载。初态 47 上 ACT 与组合策略分别在第 89 和 79 步成功。另一次短训练从第 10 步恢复至 20 步。
- 独立检出 `a630fff` 后检查单次输出落在 `episodes/`。连续两次运行 `baseline run --limit 1`，同一 `eval/` 批次由 1 条增至 2 条，首条摘要不变。
- 结束前逐一比对服务器和本地 2,298 个文件的 SHA-256，含 8 份训练断点和 4 份候选权重。以上按阶段验证，新目录版本只做了短测。Colab 的跨会话恢复尚无实机结论。

## 先判断从哪里开始 {#handover}

| 当前情况 | 第一步 | 确认后再做 |
| --- | --- | --- |
| 新实例、空数据盘 | [取得已推送的提交](#checkout) | 按[初始化说明](./local-gpu.md#reproduce)安装并绑定设备 |
| SSH 断开、状态未知 | [查看进程、日志和写入变化](#monitor) | 原进程仍在运行时只观察，已停止时再核验归档 |
| 已有批次，想继续 | [核对原卡、原提交和目录](#preflight) | 为对应阶段选择[恢复命令](#resume) |
| 更换显卡、释放实例或转移到本机 | [复制并校验独立备份](#backup) | 另一台机器先做只读复核。新设备重新建档 |

下文假定本机已配置能登录该实例的 SSH 别名 `vla-autodl`，项目目录使用 AutoDL 默认值。按实际配置替换别名和目录。终端输出、SSH 地址、设备标记和原始日志只在私有环境核对。

## 把已推送的提交部署到数据盘 {#checkout}

**在本机仓库根目录**确认要运行的版本。先完成开发、测试和推送。选择已推送的完整提交号，正式运行可选择已合入 `main` 的提交。以下命令更新本机远端引用，显示当前版本以及包含它的远端分支。

```bash
git status --short
git fetch origin
git rev-parse HEAD
git branch -r --contains HEAD
```

若有尚未提交的代码，远端检出不会包含这些改动。没有看到目标远端分支时，先在本机核对提交和推送状态。记下 40 位提交号，在本机执行 `ssh vla-autodl`。

**在 AutoDL 的 Bash 终端**先确认数据盘是预期的挂载，检查 `df` 输出中的文件系统、容量和挂载位置。若目录不存在，先检查实例存储，不要手动创建同名目录。

```bash
df -h / /root/autodl-tmp
test -w /root/autodl-tmp && echo "数据盘目录可写"
```

仅在**首次部署且没有同名检出**时使用下列命令。替换 `PUSHED_COMMIT`，整段在子 shell 中执行，任一步失败就停止。克隆后直接检出记录的提交，避免远端分支移动导致版本变化。

```bash
(
  set -e
  revision=PUSHED_COMMIT
  [[ "$revision" =~ ^[0-9a-f]{40}$ ]]
  cd /root/autodl-tmp
  test ! -e VLA-Manipulation
  git clone --no-checkout https://github.com/NayukiChiba/VLA-Manipulation.git
  cd VLA-Manipulation
  git switch --detach "$revision"
  test "$(git rev-parse HEAD)" = "$revision"
  git status --short
  git rev-parse HEAD
)
```

接下来按[首次部署](./local-gpu.md#reproduce)从设置 `platform: autodl` 开始，跳过再次克隆。首次 `download --training` 需要空的专属归档目录或尚未创建的目录。初始化前不要在里面建日志或 `outputs`。

已经有实验时保留原检出。要运行另一版代码，在本机修改并推送，在数据盘的另一个空目录检出新提交，单独选择实验归档。不要在服务器改源码，也不要对正在使用的检出执行拉取、切换版本、重装依赖或清理工作区。

## 开跑前核对原卡、提交和归档 {#preflight}

先确认原进程已停止。下列命令适用于已完成初始化的项目。使用自定义环境时，把 `.venv` 换成安装器打印的 `venv` 路径。之后的项目命令默认都在同一个已激活的 AutoDL 终端里运行。

```bash
cd /root/autodl-tmp/VLA-Manipulation
source .venv/bin/activate
git rev-parse HEAD
git status --short
python - <<'PY'
from configs import paths
from scripts.autodl import configure

assert paths.platform == "autodl", "先核对平台选择"
configure(paths, initialize=False)
print("设备与归档标记一致")
print("检出", paths.root)
print("示范", paths.dataset_dir)
print("归档", paths.archive_dir)
print("运行日志", paths.runs_dir)
print("流程锁", paths.run_lock)
PY
```

[`configure()`](https://github.com/NayukiChiba/VLA-Manipulation/blob/main/scripts/autodl/__init__.py) 在 `initialize=False` 下核对已有设备标记，检查仓库和归档互相独立。若出现“归档未初始化或 GPU 已变化”，先核实实例、数据盘和路径。**不要删除或替换 `.vla-device.sha256`。** 即使型号相同，也可能已经换卡。

新设备需要独立的空归档。在新检出的 `configs/paths.local.yaml` 中指定未使用的 `autodl_archive`，再按首次部署初始化。下例为另一张卡单独保留目录。

```yaml
autodl_archive: "{autodl_disk}/VLA-Manipulation-archive-b"
```

默认的 `archive_dir` 与 `run_lock` 会跟随该根目录。若原来单独覆盖过这两项，按[路径解析规则](../project/control/configuration.md#paths)重新检查。换卡时给整批实验另起记录，不拼接旧回合或继承原设备标记。

继续原实验前先看 `git status --short`，允许为空，或仅有 `configs/platform.yaml`、`configs/parallel.yaml` 和 `configs/act_loader.yaml` 的未暂存修改。接续时保持原[评测并发设置](../project/control/configuration.md#parallel)。当前版本可执行以下两项检查。

```bash
python main.py reproduce --plan
python main.py act data check
```

- 新实验记录 `versions.benchmark`、`versions.training` 和 `versions.benchmark_signature`。清单签名的前 16 位决定 `benchmark_…` 目录名。计划预览不会读取完成进度。
- 准备 ACT 时核对 165 条示范、26,944 帧和完整数据摘要。缺数组时先查路径，再按[示范准备](../project/control/dataset.md#prepare)补齐，不要对正在读取的目录重建数组。
- 如果原始记录为 `benchmark_b6ca1929ef97b1f5`、执行提交 `db4129c`，使用[冻结批次预览与接续](./local-gpu.md#frozen)。主线检出负责调度，实际执行提交在受管工作区内。不能仅凭主线的 HEAD 判断冻结版本是否一致。

## 给回放和断点留出空间 {#capacity}

在数据盘默认布局下，可用以下命令区分系统盘和数据盘剩余空间、可创建文件数以及各目录占用。大目录递归统计会产生磁盘读取，优先在任务间隙执行。若上一步显示自定义目录，按实际位置替换。

```bash
cd /root/autodl-tmp/VLA-Manipulation
root=/root/autodl-tmp/VLA-Manipulation-archive
archive="$root/outputs"
df -h / . "$root"
df -i / . "$root"
for dir in .venv data/libero outputs/runs "$archive/eval" "$archive/training"
do
  if test -d "$dir"
  then
    du -sh "$dir"
  fi
done
```

- 解码后的双视角示范和数值数组约 9.87 GiB，此外还有 Python 环境、原始分片、模型和仿真资产。系统盘也要检查，部分上游文件可能写到用户目录。
- 评测同时有检出里的散文件和归档里的 ZIP。先观察一段已完成实验的实际增长，再预留剩余回合容量。不同任务时长不同，首批短回合无法给出整批的容量上限。
- 默认训练保留 8 份 `.pt` 状态及索引，另有 4 份验证候选。首个状态出现后可查看实际大小，预算需包含后续状态、候选、写入中的临时文件和日志。
- `df -h` 仍有余量但写失败时查 `df -i`、写权限和平台配额。容量紧张时在完整回合或检查点后暂停新增任务，先[备份并核验](#backup)。不要删除唯一一份断点、原始失败记录或正在写入的文件。

## 分段启动并留下终端日志 {#launch}

若实例已提供 `tmux`，先用 `tmux ls` 查已有会话。首次使用可运行 `tmux new -s vla-run`。进入新会话后重新进入检出并激活环境，确认平台、路径和私有配置仍然生效。没有 `tmux` 时可直接在前台运行较短的分段。前台进程是否跨断线存活，需要重新检查。

以下示例只适用于当前版本、空闲设备和已核对的归档。先做 [SwanLab 记录预检](./tracking.md#credentials)。示例用独立日志运行最多 10 个新增基准回合，保留 Python 与日志管道的退出状态。运行更长任务时，按下表替换 `python -u main.py` 后的参数，每次只启动一项。

```bash
(
  set -eo pipefail
  umask 077
  cd /root/autodl-tmp/VLA-Manipulation
  source .venv/bin/activate
  mkdir -p outputs/runs/logs
  log=$(mktemp "outputs/runs/logs/run-$(date -u +%Y%m%dT%H%M%SZ)-XXXXXX")
  echo "$log"
  git rev-parse HEAD | tee "$log"
  if python -u main.py baseline run --limit 10 2>&1 | tee -a "$log"
  then
    status=0
  else
    status=$?
  fi
  printf 'exit=%s\n' "$status" | tee -a "$log"
  exit "$status"
)
```

| 目的 | 当前版本参数 | 应记录的结果 |
| --- | --- | --- |
| 检查四套件的开发回合 | `baseline dev` | `dev_…` 与四份开发回合包 |
| 完成并核验基准 | `reproduce --through benchmark` | `benchmark_…`、已核验数量和异常记录数 |
| 首次训练到一个断点 | `act train --until 1000` | `act_…`、`checkpoint 1000` 与 SHA-256 |
| 核验选模、回放候选 | 先 `act check ACT_RUN`，再 `act curve ACT_RUN` | 完成 8,000 步后查看入选权重与 16 个开发回合 |
| 联调后跑对照 | 先 `ablate pilot ACT_RUN`，再 `ablate run ACT_RUN --limit 15` | 60 个联调回合，正式清单每次最多新增 15 个回合 |
| 依次补齐全部阶段 | `reproduce` | 依次验收基准、训练、候选回放、联调、正式对照 |

`ACT_RUN` 要换成完整的 `act_…` 训练编号。保存日志路径、当前命令及 `study=… commit=…` 行。原始终端日志可能包含本机路径和服务地址，仅供私下核对。使用 tmux 时按 `Ctrl+B`，松开后按 `D` 可暂时离开会话，任务继续依赖实例在线。

## 断线后区分等待、运行和退出 {#monitor}

在本机重新执行 `ssh vla-autodl`。如果使用了 tmux，先 `tmux ls`，用 `tmux attach -t vla-run` 进入原会话。需要查看状态时可另开一个 SSH 终端执行下面的只读命令。把 `RUN_LOG` 换成上次打印的完整相对路径。

```bash
cd /root/autodl-tmp/VLA-Manipulation
tail -n 30 RUN_LOG
ps -eo pid,ppid,stat,etime,time,comm | grep -E 'PID|python|ffmpeg|tee'
nvidia-smi --query-gpu=name,utilization.gpu,memory.used,memory.total --format=csv
nvidia-smi --query-compute-apps=pid,used_memory --format=csv
```

不确定是哪次实验时，用 `readlink /proc/PID/cwd` 核对进程工作目录，把 `PID` 换成数字。完整流程会有父进程与实际执行的子进程。冻结版本的子进程目录可能在 `outputs/runs/worktrees/` 下。查看日志尾部可用 `tail -f RUN_LOG`，在这个观察终端按 `Ctrl+C` 只停止跟读。

| 看到的信号 | 怎样判断 |
| --- | --- |
| `study=…` 后一段时间没有新回合 | 恢复时会读取旧包。加载权重、计算、视频编码、回读和归档也需要时间。[回合执行代码](https://github.com/NayukiChiba/VLA-Manipulation/blob/main/src/vla_manipulation/infrastructure/simulation/rollout.py)在完整包保存后才打印回合键、原因、步数和耗时 |
| 日志出现 `timeout`、`terminated` | 这是一个回合的结束原因。若程序仍在继续写下一项，保留该回合并照常统计 |
| 训练步号并非每步更新 | 当前版在本段第一步、每 100 步和验证步打印标量。默认每 1,000 步保存状态，每 2,000 步增加验证与候选写入 |
| GPU 利用率短时为零 | 比较前后两次采样的 CPU 时间、日志、磁盘写入与新包。读取旧归档、核验结果和编码视频时 GPU 可以空闲 |
| SwanLab 无曲线或曲线停留 | 查开头的 `SwanLab online/offline` 和当前阶段。SmolVLA 评测只写回合数据，当前版 ACT 才逐步记录训练损失 |
| 有 `exit=0` | 本段命令返回成功。还应核对预算、归档数或最后保存步号 |
| 有非零退出、异常或原进程已不存在 | 找到最后的完整包或索引和报错行，先处理设备、网络、磁盘或文件冲突，再按下面的步骤恢复 |

若进程还在、连续多次观察均无变化，结合前面相同阶段的正常耗时检查。可查看 `cat /proc/PID/io` 的读写计数和 `df -h`、`df -i`。记录最后一行日志、进程状态与时间。单次空闲、日志暂时静止或 `.reproduce.lock` 文件存在均不足以判定卡死。

不要为试探进度再启动一个写进程，也不要删锁文件。[`exclusive()`](https://github.com/NayukiChiba/VLA-Manipulation/blob/main/src/vla_manipulation/infrastructure/runtime/runner.py)只保护同一锁路径上的 `reproduce` 流程，进程退出后系统自动释放锁。

## 从最后一份完整记录接续 {#resume}

原进程已停止，完成[设备和版本核对](#preflight)后，在已激活的项目根目录执行。将 `STUDY_NAME` 换成上次日志里的 `benchmark_…`、`controlled_…`、`pilot_…` 或 `curve_…`。这段代码会读取整批已有的 ZIP，适合在任务停下后核验。

```bash
python - STUDY_NAME <<'PY'
import sys

from configs import paths
from src.vla_manipulation.api import audit

name = sys.argv[1]
assert name.isidentifier()
status = audit(paths.archive_dir / "eval" / name, progress=True)
for key in ("commit", "signature", "verified", "total", "errors", "next"):
    print(key, status[key])
PY
```

对照原执行提交和计划摘要。`verified` 是通过清单和文件核验的回合数，`next` 为首个缺包的回合键。早期异常记录可以在补测成功后继续保留，`errors` 与缺失数量分别查看。恢复时沿用原来的入口。

| 中断位置 | 当前版本的处理方式 |
| --- | --- |
| 手动运行基准或五组对照 | 重新执行原来的 `baseline run` 或 `ablate run ACT_RUN`。已完整发布的包会被校验并跳过，未完成的回合从初态开始 |
| ACT 训练 | 先[核对训练计划与最新索引](../project/control/act.md#run-id)。若最后完整索引为 `step_03000.json`，中断于 3,450 步，执行 `python main.py act resume --until 4000` 时从第 3,001 步重新计算 |
| 训练只有 `plan.json` | 完整计划与当前配置逐字节相符时，`act resume` 会从第 1 步开始。已有计划时不要再用 `act train` |
| 自动流程 | 再次运行原来的 `reproduce`，保留原平台、实验参数与 `--through` 终点。若是历史批次，按[冻结命令](./local-gpu.md#frozen)执行 |
| ZIP 或最新训练索引引用的状态损坏 | 保留损坏副本，先查备份。不要编辑计划、跳过索引或把另一次训练的权重填进来 |

训练恢复会比对状态摘要、训练签名和步号。仅有 `.safetensors` 或 SwanLab 曲线时，无法恢复优化器与随机数状态。默认 8,000 步完成后再用 `act check ACT_RUN` 检查入选权重。详细选模与恢复规则见 [ACT](../project/control/act.md#resume)。

## 复制到独立磁盘并回读 {#backup}

先让写进程完成当前分段，记录提交、命令、非敏感配置覆盖、当前批次和训练编号。不要在回合归档或保存模型的同时搬动目录。以下示例在**本机 Bash 终端**运行，要求两端均有 `rsync`，目标目录位于本机私有磁盘且空间足够。按实际设置修改别名和远端根目录。每次创建新的备份目录，不覆盖旧快照。

```bash
set -e
umask 077
host=vla-autodl
remote=/root/autodl-tmp/VLA-Manipulation-archive
mkdir -p "$HOME/vla-backups"
backup=$(mktemp -d "$HOME/vla-backups/autodl-XXXXXXXX")
echo "$backup"
rsync -rt --partial --exclude='.env*' --exclude='.reproduce.lock' \
  "$host:$remote/" "$backup/archive/"
test -s "$backup/archive/.vla-device.sha256"
rsync -rcni --exclude='.env*' --exclude='.reproduce.lock' \
  "$host:$remote/" "$backup/archive/"
```

远端路径末尾的 `/` 会复制该目录内的内容，包括原始设备标记。第二次 `rsync` 只比较内容，不写文件。确认退出成功且没有待传输项，随后在本机对 `$backup/archive/outputs/eval/<批次>` 做[只读核验](../project/usage/reproduction.md#inspect)，比较两侧的签名和已验证数。传输中断时复用已打印的 `backup` 目录，重新执行复制与比较两步。不要使用删除选项，也不要在另一张卡重写标记。

**独立归档以外的资料要另存。** 在同一个本机终端中，可按需复制已经核对过的运行日志。下例假设此前使用了本页的日志目录。

```bash
repo=/root/autodl-tmp/VLA-Manipulation
rsync -rt "$host:$repo/outputs/runs/logs/" "$backup/logs/"
rsync -rcni "$host:$repo/outputs/runs/logs/" "$backup/logs/"
```

同样检查 `outputs/runs/audits/`、`outputs/runs/swanlab/`、`outputs/figures/`。需要单回合时按编号成对保存 `outputs/runs/episodes/<run_id>/` 和 `configs/snapshots/<run_id>/`。不要整仓复制 `.env`、Python 环境、SSH 配置或带私人信息的未筛选文件。备份前后都要保留原件，核实可读后再决定实例的后续安排。
