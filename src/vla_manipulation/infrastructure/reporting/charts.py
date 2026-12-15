"""将未舍入的逐种子数据与实际训练轨迹排版为课程插图。"""

from pathlib import Path
from statistics import mean

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from src.vla_manipulation.domain.evaluation.controlled import CONDITIONS, GROUPS
from src.vla_manipulation.domain.reporting.report import LABELS

INK = "#132F43"
GRAY = "#476075"
TEAL = "#007970"
ORANGE = "#AE431C"
BLUE = "#315BA6"
COLORS = (TEAL, BLUE, ORANGE)
NAMES = ("Standard", "Paraphrase", "Dim lighting")
SUITES = ("libero_spatial", "libero_object", "libero_goal", "libero_10")


def _page(title, subtitle):
    fig = plt.figure(figsize=(16, 9), dpi=120, facecolor="white")
    fig.text(0.052, 0.909, title, fontsize=27, weight="bold", color=INK)
    fig.text(0.052, 0.85, subtitle, fontsize=15, color=GRAY)
    return fig


def _axes(fig, rect, xgrid=False):
    ax = fig.add_axes(rect)
    ax.spines[:].set_visible(False)
    ax.set_axisbelow(True)
    ax.tick_params(labelsize=13, colors=GRAY, length=0, pad=8)
    ax.grid(axis="x" if xgrid else "y", color="#DDE6E9", lw=1)
    return ax


def _finish(fig, path, note):
    fig.text(0.052, 0.045, note, color=GRAY, fontsize=13)
    fig.savefig(path)
    plt.close(fig)


def _seeds(table, key, scale=1):
    return [scale * item[key] for item in table["per_seed"].values()]


def benchmark_chart(data: dict, path: Path):
    """40 个任务各使用 30 条回合，标注成功率和套件均值。"""
    fig = _page(
        "SmolVLA   /   Full LIBERO benchmark",
        "Success rate (%)     ·     40 tasks     ·     30 episodes per task     ·     1,200 episodes",
    )
    ax = fig.add_axes([0.14, 0.22, 0.74, 0.54])
    scores = np.array(
        [
            [
                mean(_seeds(data[f"{s}/task_{i}"], "success_rate", 100))
                for i in range(10)
            ]
            for s in SUITES
        ]
    )
    cmap = matplotlib.colors.LinearSegmentedColormap.from_list(
        "rate", ["#EFF6F5", "#70BCB0", "#00544D"]
    )
    ax.imshow(scores, aspect="auto", vmin=0, vmax=100, cmap=cmap)
    ax.set_xticks(range(10), [f"T{i}" for i in range(10)])
    ax.set_yticks(range(4), ["Spatial", "Object", "Goal", "Long"])
    ax.tick_params(length=0, pad=12, labelsize=15, colors=INK)
    ax.xaxis.tick_top()
    ax.spines[:].set_visible(False)
    for y, row in enumerate(scores):
        for x, v in enumerate(row):
            ax.text(
                x,
                y,
                f"{v:.1f}",
                ha="center",
                va="center",
                fontsize=15,
                weight="bold",
                color="white" if v > 63 else INK,
            )
        ax.text(
            10.15,
            y,
            f"{mean(row):.1f}%",
            ha="center",
            va="center",
            fontsize=15,
            weight="bold",
            color=INK,
        )
    ax.text(10.15, -0.7, "Mean", ha="center", va="center", fontsize=15, color=GRAY)
    _finish(
        fig,
        path,
        "All tasks use original instructions. Darker cells indicate higher success. Timeouts count as failures.",
    )


def training_chart(
    history: list, validation: list, curve: list, selected: int, path: Path
):
    """保留原始损失轨迹，用验证误差和四个开发状态解释选模。"""
    fig = _page(
        "ACT   /   Training and validation",
        "One shared policy     ·     131 training demonstrations     ·     34 held out     ·     seed 42",
    )
    ax = _axes(fig, [0.075, 0.20, 0.43, 0.53])
    losses = np.array([r["loss"] for r in history])
    steps = np.arange(1, len(losses) + 1)
    ax.plot(steps, losses, lw=0.65, color="#B4CAD6", label="Per update")
    ax.plot(
        steps[99:],
        np.convolve(losses, np.ones(100) / 100, mode="valid"),
        lw=2.3,
        color=TEAL,
        label="Trailing 100",
    )
    ax.set_title("Training objective", loc="left", fontsize=16, color=INK, pad=14)
    ax.set_xlabel("Update", fontsize=13, color=GRAY)
    ax.legend(frameon=False, fontsize=12)
    for i, (label, values) in enumerate(
        [
            ("Validation action L1", [v["l1"] for v in validation]),
            ("Development success (%)", [100 * v["success_rate"] for v in curve]),
        ]
    ):
        ax = _axes(fig, [0.60, 0.565 - 0.37 * i, 0.34, 0.165])
        x = [v["step"] for v in validation]
        ax.plot(x, values, "o-", color=BLUE, ms=8, lw=2.3)
        ax.scatter(
            [selected],
            [values[x.index(selected)]],
            s=180,
            facecolors="none",
            edgecolors=ORANGE,
            linewidth=2,
        )
        ax.set_xticks(x)
        ax.set_title(label, loc="left", fontsize=16, color=INK, pad=14)
        ax.margins(x=0.08, y=0.24)
        if i:
            ax.set_ylim(-8, 108)
            ax.set_yticks([0, 50, 100])
    _finish(
        fig,
        path,
        "Ring = minimum validation L1 on 512 fixed frames. Each development point uses four episodes and does not determine selection.",
    )


def controlled_chart(data: dict, metric: str, path: Path):
    """对比相同条件下五组的种子范围、单种子值和均值。"""
    success = metric == "success_rate"
    title = "Success rate (%)" if success else "Effective control frequency (Hz)"
    fig = _page(
        "Paired evaluation   /   " + title,
        "Task 0 in each suite     ·     60 episodes per policy and condition     ·     3 evaluation seeds",
    )
    max_value = max(
        max(_seeds(data[c]["groups"][g]["all"], metric))
        for c in CONDITIONS
        for g in GROUPS
    )
    for j, c in enumerate(CONDITIONS):
        ax = _axes(fig, [0.145 + 0.288 * j, 0.18, 0.245, 0.54], True)
        ax.set_title(NAMES[j], fontsize=17, color=COLORS[j], loc="left", pad=16)
        for i, g in enumerate(GROUPS):
            values = _seeds(data[c]["groups"][g]["all"], metric, 100 if success else 1)
            ax.hlines(i, min(values), max(values), colors=COLORS[j], lw=2)
            ax.scatter(
                values, [i - 0.08, i, i + 0.08], s=37, color=COLORS[j], alpha=0.55
            )
            ax.scatter([mean(values)], [i], marker="D", color=INK, s=56)
        ax.set_yticks(range(5), [LABELS[g] for g in GROUPS] if j == 0 else [""] * 5)
        ax.set_ylim(4.55, -0.55)
        if success:
            ax.set_xticks([0, 25, 50, 75, 100])
            ax.set_xlim(-3, 103)
        else:
            ax.set_xlim(0, max_value * 1.08)
    _finish(
        fig,
        path,
        "Diamond = mean. Colored dots = seeds 42, 43 and 44. Lines span the observed seed range.",
    )


def ablation_chart(data: dict, path: Path):
    """同初态差值按百分点作图，保留负值和零点。"""
    fig = _page(
        "Ablation   /   Paired change in success",
        "First policy minus second policy     ·     percentage points     ·     differences computed within each seed",
    )
    ax = _axes(fig, [0.29, 0.18, 0.63, 0.565], True)
    ax.axvline(0, color=INK, lw=1.5)
    keys = (
        "language_minus_smolvla",
        "adaptive_minus_smolvla",
        "combined_minus_smolvla",
        "combined_minus_language",
        "combined_minus_adaptive",
        "interaction",
    )
    labels = (
        "Language − SmolVLA",
        "Adaptive − SmolVLA",
        "Combined − SmolVLA",
        "Combined − Language",
        "Combined − Adaptive",
        "Interaction",
    )
    bound = 5
    for j, c in enumerate(CONDITIONS):
        for i, k in enumerate(keys):
            values = _seeds(data[c]["contrasts"][k], "delta", 100)
            bound = max(bound, *map(abs, values))
            y = i + (j - 1) * 0.22
            ax.hlines(y, min(values), max(values), color=COLORS[j], lw=2)
            ax.scatter(
                [mean(values)],
                [y],
                s=58,
                color=COLORS[j],
                marker=("o", "s", "D")[j],
                label=NAMES[j] if i == 0 else None,
            )
    ax.legend(
        loc="lower center", bbox_to_anchor=(0.5, 1), ncol=3, frameon=False, fontsize=13
    )
    ax.set_xlim(-bound * 1.12, bound * 1.12)
    ax.set_yticks(range(6), labels)
    ax.set_ylim(5.5, -0.5)
    _finish(
        fig,
        path,
        "Markers = three-seed means. Lines = seed ranges. Interaction = Combined − Language − Adaptive + SmolVLA.",
    )


def latency_chart(data: dict, path: Path):
    """分别给出三条件中位延迟和第九十五百分位的跨种子均值。"""
    fig = _page(
        "Inference latency   /   Milliseconds per action chunk",
        "Synchronized device timing     ·     preprocessing, policy and postprocessing     ·     warm-up excluded",
    )
    bound = max(
        mean(_seeds(data[c]["groups"][g]["all"], "inference_p95_ms"))
        for c in CONDITIONS
        for g in GROUPS
    )
    for j, c in enumerate(CONDITIONS):
        ax = _axes(fig, [0.145 + 0.288 * j, 0.18, 0.245, 0.54], True)
        ax.set_title(NAMES[j], fontsize=17, color=COLORS[j], loc="left", pad=16)
        for i, g in enumerate(GROUPS):
            values = [
                mean(_seeds(data[c]["groups"][g]["all"], "inference_" + k + "_ms"))
                for k in ("median", "p95")
            ]
            ax.hlines(i, *values, color=COLORS[j], lw=2)
            ax.scatter(values[0], i, color=COLORS[j], s=75)
            ax.scatter(
                values[1],
                i,
                facecolors="white",
                edgecolors=COLORS[j],
                s=75,
                linewidth=2,
            )
        ax.set_yticks(range(5), [LABELS[g] for g in GROUPS] if j == 0 else [""] * 5)
        ax.set_ylim(4.55, -0.55)
        ax.set_xlim(0, bound * 1.08)
    _finish(
        fig,
        path,
        "Filled marker = mean of seed medians. Hollow marker = mean of seed P95 values. One-time language retrieval is timed separately.",
    )
