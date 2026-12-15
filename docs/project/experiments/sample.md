<script setup>
import EpisodeComparison from '../../.vitepress/components/EpisodeComparison.vue'
</script>

# 单任务回放与复算示例

::: info 完整评测仍在进行
本页只取 SmolVLA 基准中已归档的 **Spatial 任务 0**，用 30 条记录演示读视频和复算指标。四套件 1,200 个基准回合和 900 个受控回合已分别核验。改进效果见[配对实测](./protocol.md#measured)。
:::

在这一项任务的标准条件下，SmolVLA 成功 28 次，初态 2 和 11 超时。下面先看其中两条轨迹，再用这个任务的完整分母[复算样本统计](#recompute)。

## 并排回放一次成功和一次超时 {#compare}

两次都要求把盘子和小瓷碗之间的黑碗放到盘子上。策略、英文原句、评测种子 42 和 20 Hz 仿真频率相同，**初始布局不同**。各段画面的左半为外部相机，右半为腕部相机。

<EpisodeComparison />

| 定位到 | 初态 1 | 初态 2 | 可以判断什么 |
| --- | --- | --- | --- |
| 初始画面 | 找到盘子、小瓷碗和目标碗 | 按相同关系重新找一次 | 先比较物体布局。不能将两次回放当成同一初态下的策略对照 |
| 第 38 步 | 夹爪控制量约 −0.99 | 第一次从负变正，约 +1.00 | 第二次较早发出了闭合命令，指令符号不能证明已经夹住物体 |
| 第 42 步 | 第一次变正，两指位置约 +39.42、−39.41 mm | 两指位置已到约 +25.41、−25.34 mm | 发出命令和物理运动有时间差。见[闭合动作原始记录](./evidence.md#gripper) |
| 第 83 步 | 环境报告成功，轨迹结束 | 还在运行 | 这之后只剩第二条轨迹有新观测。第一段会保持末帧 |
| 第 95、280 步 | 已结束 | 第 95 步夹爪命令为负，后面还有多次开合。第 280 步达到上限 | 超时是任务失败，属于有效样本。没有异常或缺包的含义 |

视频来自 `benchmark_b6ca1929ef97b1f5`，执行提交 [`db4129c`](https://github.com/NayukiChiba/VLA-Manipulation/commit/db4129c0707a7384407049fe6640235c7a4dad71)，AutoDL RTX 4090 D，原始 H.264 视频未裁剪。第 0 帧为初始观测。第 `k` 帧是执行第 `k` 步后输出的观测，帧起点是 `k / 20` 秒。要确定模型下决定时看到的画面，还要[回到动作块首帧](./evidence.md#frames)。

## 回到同一任务的全部初态 {#sample}

按基准清单取 `libero_spatial` 中的 `task_id=0`，完整保留各个种子对应的 10 个初态。每格是回合的实际控制步数。列号为组内次序，第二行第 1 列对应初态 11。加粗的两格均为 `timeout`，其余为 `success`。

| 种子与初态 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 42 · 1–10 | 83 | **280** | 82 | 106 | 79 | 76 | 78 | 81 | 76 | 76 |
| 43 · 11–20 | **280** | 77 | 83 | 76 | 76 | 80 | 72 | 81 | 77 | 76 |
| 44 · 21–30 | 78 | 79 | 74 | 74 | 75 | 78 | 79 | 72 | 74 | 79 |

| 评测种子 | 成功数 | 成功率 | 成功回合平均步数 | 推理中位数 / P95（ms） | 控制吞吐量（Hz） |
| --- | ---: | ---: | ---: | ---: | ---: |
| 42 | 9/10 | 90% | 81.89 | 163.60 / 253.60 | 22.37 |
| 43 | 9/10 | 90% | 77.56 | 245.58 / 260.64 | 17.96 |
| 44 | 10/10 | 100% | 76.20 | 169.25 / 241.40 | 22.23 |
| 三个种子等权均值 | 合计 28/30 | 93.33% | 78.55 | 192.81 / 251.88 | 20.85 |

- **成功率**。`(0.9 + 0.9 + 1.0) / 3` 得到 0.9333，三个比例的样本方差为 0.003333。每个分母都是 10，所以合并计数同样得到 28/30。
- **成功步数**。每个种子内先排除失败，再算三组均值。直接平均 28 条成功轨迹得到 78.46，和表中 78.55 有差别，因为三组成功数不同。
- **推理时延与吞吐量**。30 条轨迹共 2,757 个控制步、288 次模型调用。延迟分布按调用统计，吞吐量在每个种子内用总步数除以控制循环总用时。不能把三组中位数的均值读作 288 次调用的总体中位数。

## 夹爪反复开合能解释超时吗 {#failure}

逐步读取 `steps.jsonl` 的第七维 `action[6]`。如果 `action[6] > 0` 的真假与上一步不同，登记这一步。两次超时的初态 2、11 分别切换 15、14 次。28 次成功中 26 次只切换一次，另外两次分别切换 3 次和 2 次。

这是一个**回看失败录像的线索**。超时轨迹长达 280 步，成功轨迹最短只有 72 步，观察时间本身会影响次数。它也不同于[动作调度器](./improvement.md#阈值与边界)使用的带死区判断。要证明调度改变了成功率，需要固定初态、模型和输入文本，检查 `adaptive` 相对 `smolvla` 的配对变化。

## 用仓库内的底表复算 {#recompute}

按[轻量环境步骤](../usage/quickstart.md#offline)准备 Python，在仓库根目录执行。这里读取[30 条匿名摘要](https://github.com/NayukiChiba/VLA-Manipulation/blob/main/docs/project/figures/spatial-task0.json)。每行只保留回合键、种子、初态、终止、步数、计时、夹爪变号步及原 ZIP 和视频的摘要。原始大批量归档独立保存。

`summarize` 是项目内部的纯统计函数。下面特意只把一个任务的行交给它，并检查清单正好覆盖该任务的 30 个位置。完整基准需要走[全量核验](./protocol.md#读取自己的归档)。

```python
import json
from hashlib import sha256

from configs import paths
from src.vla_manipulation.domain.evaluation.metrics import summarize

root = paths.root / "docs/project/figures"
sample = json.loads((root / "spatial-task0.json").read_bytes())
plan = paths.root / "tests/fixtures/reference" / sample["study"] / "plan.json"
assert sha256(plan.read_bytes()).hexdigest() == sample["signature"]
protocol = json.loads(plan.read_bytes())
assert protocol["commit"] == sample["commit"]
cases = [
    c for c in protocol["cases"] if c["suite"] == "libero_spatial" and c["task_id"] == 0
]
assert len(cases) == len(sample["rows"]) == 30
rows = []
for case, row in zip(cases, sample["rows"], strict=True):
    seed, state = case["seed"], case["initial_state"]
    assert (seed, state) == (row["seed"], row["initial_state"])
    assert row["key"] == f"smolvla_standard_libero_spatial_t0_s{seed}_i{state}"
    assert row["success"] == (row["reason"] == "success")
    rows.append({**row, "config": {"case": case}})
    if state in (1, 2):
        movie = (root / f"spatial-i{state}.mp4").read_bytes()
        assert sha256(movie).hexdigest() == row["video_sha256"]

table = summarize(rows, [42, 43, 44])["libero_spatial/task_0"]
for seed, values in table["per_seed"].items():
    print(
        seed, values["successes"], values["episodes"], round(values["effective_hz"], 2)
    )
print(round(table["aggregate"]["success_rate"]["mean"], 4))
print(
    [
        (r["initial_state"], len(r["gripper_transitions"]))
        for r in rows
        if not r["success"]
    ]
)
```

```text
42 9 10 22.37
43 9 10 17.96
44 10 10 22.23
0.9333
[(2, 15), (11, 14)]
```

底表能复算本页统计。要独立验证每一个动作与原始计时，需要同批次 ZIP。仓库附带初态 1 的完整包，见[逐帧复核](./evidence.md)。有其余原始包时，将下例接在上个代码块后运行。只读归档，默认只检查仓库里的初态 1。将 `folder` 按注释改为你的同批次备份后，可以逐条回查。

```python
from zipfile import ZipFile

folder = plan.parent
# 完整备份位于当前归档根时，可改为 paths.archive_dir / "eval" / sample["study"]
verified = 0
for row in rows:
    path = folder / (row["key"] + ".zip")
    if not path.exists():
        continue
    assert sha256(path.read_bytes()).hexdigest() == row["archive_sha256"]
    with ZipFile(path) as archive:
        result = json.loads(archive.read("result.json"))
        steps = [json.loads(line) for line in archive.read("steps.jsonl").splitlines()]
    assert result["signature"] == sample["signature"]
    assert result["key"] == row["key"]
    for field in ("steps", "reason", "chunks", "loop_seconds", "inference_ms"):
        assert row[field] == result[field]
    closing = [s["action"][6] > 0 for s in steps]
    changes = [k + 1 for k in range(1, len(steps)) if closing[k - 1] != closing[k]]
    assert changes == row["gripper_transitions"]
    verified += 1
print(verified, "/", len(rows))
```

仓库默认打印 `1 / 30`。完整任务备份应打印 `30 / 30`。缺失条目不能按失败补零。

## 完整对照还需要哪些证据 {#interpret}

| 手头证据 | 能回答的问题 | 还缺什么 |
| --- | --- | --- |
| [两次 T4 重放](../control/baseline.md#verify)，同一预留初态均在第 77 步成功 | 相同条件下动作记录和视频能否复现 | 不同初态上的任务成功率 |
| 本页 30 条原句记录 | 一个固定任务、固定策略下的表现与超时现象 | 另外 39 个任务，及改写、光照和其他策略 |
| [指令开发集](./improvement.md#指令开发验证)的 12 条正例与 16 条负例 | 是否选对候选或保留原文 | 指令进入闭环后是否改善抓取 |
| [四条开发轨迹](./improvement.md#开发回放与冻结判据)中 75 个动作块有 21 个可缩短 | 规则会在什么情况下触发 | 提前观察后重新生成的动作、成功率和计算代价 |

完成受控批次后，按[配对差值](./protocol.md#如何读配对差值)分别比较三种条件。每个条件下先看 60 个初态的改善数和退步数，再检查两个单项与组合。如果组合成功率上升却明显降低有效频率，报告时应同时给出代价。ACT 的入选依据单独看[固定验证集误差](../control/act.md#选择规则)，避免用测试表现重新选模。
