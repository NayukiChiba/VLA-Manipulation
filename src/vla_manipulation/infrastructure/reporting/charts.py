"""将未舍入的逐种子数据与实际训练轨迹绘制为实验图表。"""

from pathlib import Path
from statistics import mean

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D
from matplotlib.ticker import MaxNLocator

from src.vla_manipulation.domain.evaluation.controlled import CONDITIONS, GROUPS
from src.vla_manipulation.domain.reporting.report import LABELS
from src.vla_manipulation.infrastructure.reporting.typography import (
    chinese_font,
    condition_label,
    group_label,
    label,
)

INK = "#191919"
BLUE = "#14568B"
ORANGE = "#AA4800"
COLORS = (BLUE, ORANGE, "#206B4B")
SUITES = ("libero_spatial", "libero_object", "libero_goal", "libero_10")


def _page():
    return plt.figure(figsize=(8, 4.5), dpi=240, facecolor="white")


def _axes(fig, rect, xgrid=False):
    ax = fig.add_axes(rect)
    ax.spines[["right", "top"]].set_visible(False)
    ax.set_axisbelow(True)
    ax.tick_params(labelsize=10, colors=INK, direction="out", length=3, pad=5)
    ax.grid(axis="x" if xgrid else "y", color="#DADADA", lw=0.55, ls=":")
    return ax


def _finish(fig, path):
    try:
        font = chinese_font()
        if font is not None:
            for text in fig.findobj(matplotlib.text.Text):
                if not text.get_text().isascii():
                    text.set_fontfamily([font.name, "DejaVu Sans"])
        fig.savefig(path)
    finally:
        plt.close(fig)


def _seeds(table, key, scale=1):
    items = table["per_seed"]
    return [scale * items[seed][key] for seed in sorted(items, key=int)]


def benchmark_chart(data: dict, path: Path):
    """40 个任务各使用 30 条回合，标注成功率和套件均值。"""
    fig = _page()
    ax = fig.add_axes([0.12, 0.32, 0.77, 0.55])
    scores = np.array(
        [
            [
                mean(_seeds(data[f"{s}/task_{i}"], "success_rate", 100))
                for i in range(10)
            ]
            for s in SUITES
        ]
    )
    mesh = ax.imshow(scores, aspect="auto", vmin=0, vmax=100, cmap="Blues")
    ax.set_xticks(range(10))
    ax.set_xlabel(
        label("任务编号（每个任务 30 回合）", "Task ID (30 episodes per task)"),
        labelpad=8,
        fontsize=11,
    )
    ax.xaxis.set_label_position("top")
    bar = fig.colorbar(
        mesh, cax=fig.add_axes([0.22, 0.17, 0.55, 0.033]), orientation="horizontal"
    )
    bar.set_label(label("任务成功率（%）", "Success rate (%)"), fontsize=11)
    bar.ax.tick_params(labelsize=10)
    ax.set_yticks(
        range(4),
        [
            label("空间关系", "Spatial"),
            label("物体识别", "Object"),
            label("目标变化", "Goal"),
            label("长程操作", "Long"),
        ],
    )
    ax.tick_params(length=0, pad=7, labelsize=10, colors=INK)
    ax.xaxis.tick_top()
    ax.spines[:].set_visible(False)
    ax.set_xticks(np.arange(0.5, 9.5), minor=True)
    ax.set_yticks(np.arange(0.5, 3.5), minor=True)
    ax.tick_params(which="minor", length=0)
    ax.grid(which="minor", color="white", linewidth=0.65)
    for y, row in enumerate(scores):
        for x, v in enumerate(row):
            ax.text(
                x,
                y,
                f"{v:.1f}",
                ha="center",
                va="center",
                fontsize=9,
                color="white" if v >= 64 else INK,
            )
        ax.text(10.13, y, f"{mean(row):.1f}", ha="center", va="center", fontsize=10)
    ax.text(10.13, -0.70, label("均值", "Mean"), ha="center", va="center", fontsize=10)
    _finish(fig, path)


def training_chart(
    history: list, validation: list, curve: list, selected: int, path: Path
):
    """保留原始损失轨迹，用验证误差和四个开发状态解释选模。"""
    fig = _page()
    ax = _axes(fig, [0.10, 0.16, 0.415, 0.73])
    losses = np.array([r["loss"] for r in history])
    steps = np.arange(1, len(losses) + 1)
    ax.plot(
        steps, losses, lw=0.45, color="#A2B6C6", label=label("逐步损失", "Per update")
    )
    if len(losses) >= 100:
        ax.plot(
            steps[99:],
            np.convolve(losses, np.ones(100) / 100, mode="valid"),
            lw=1.25,
            color=INK,
            label=label("近 100 步均值", "Trailing 100"),
        )
    if (losses > 0).all():
        ax.set_yscale("log")
    ax.set_title(label("(a) 训练总损失", "(a) Training loss"), fontsize=11, pad=9)
    ax.set_xlabel(label("参数更新步数", "Update"), fontsize=10)
    ax.set_ylabel(label("损失值", "Loss"), fontsize=10)
    ax.xaxis.set_major_locator(MaxNLocator(4, integer=True, steps=[1, 2, 5, 10]))
    ax.legend(frameon=False, fontsize=9, loc="upper right")
    for i, (panel_title, values) in enumerate(
        [
            (
                label("(b) 验证集动作误差 L1", "(b) Validation action L1"),
                [v["l1"] for v in validation],
            ),
            (
                label(
                    "(c) 开发回合成功率（%，每次 4 回合）",
                    "(c) Development success (%, n = 4)",
                ),
                [100 * v["success_rate"] for v in curve],
            ),
        ]
    ):
        ax = _axes(fig, [0.634, 0.625 - 0.465 * i, 0.33, 0.265])
        x = [v["step"] for v in validation]
        ax.plot(x, values, "o-", color=BLUE, ms=4, lw=1.1)
        ax.scatter(
            [selected],
            [values[x.index(selected)]],
            s=85,
            facecolors="none",
            edgecolors=INK,
            linewidth=1,
        )
        ax.set_xticks(x)
        ax.set_title(panel_title, fontsize=10, pad=9)
        ax.margins(x=0.08, y=0.24)
        if i:
            ax.set_ylim(-10, 110)
            ax.set_yticks([0, 50, 100])
            ax.set_xlabel(label("参数更新步数", "Update"), fontsize=10)
        else:
            ax.yaxis.set_major_locator(MaxNLocator(3))
            ax.ticklabel_format(useOffset=False, axis="y")
    _finish(fig, path)


def _condition_axes(fig, j, condition):
    ax = _axes(fig, [0.14 + 0.286 * j, 0.21, 0.247, 0.66], True)
    ax.set_title(f"({chr(97 + j)}) {condition_label(condition)}", fontsize=11, pad=10)
    ax.set_yticks(
        range(len(GROUPS)),
        [group_label(g, LABELS[g]) for g in GROUPS] if j == 0 else [""] * len(GROUPS),
    )
    ax.set_ylim(len(GROUPS) - 0.5, -0.5)
    ax.xaxis.set_major_locator(MaxNLocator(4))
    return ax


def _legend(fig, handles, title):
    fig.legend(
        handles=handles,
        loc="lower center",
        bbox_to_anchor=(0.55, 0.006),
        ncol=len(handles),
        frameon=False,
        fontsize=9,
    )
    fig.text(0.55, 0.093, title, ha="center", fontsize=11)


def controlled_chart(data: dict, metric: str, path: Path):
    """对比相同条件下五组的种子范围、单种子值和均值。"""
    success = metric == "success_rate"
    title = (
        label("任务成功率（%）", "Success rate (%)")
        if success
        else label("有效控制频率（Hz）", "Effective control frequency (Hz)")
    )
    fig = _page()
    max_value = max(
        max(_seeds(data[c]["groups"][g]["all"], metric))
        for c in CONDITIONS
        for g in GROUPS
    )
    for j, c in enumerate(CONDITIONS):
        ax = _condition_axes(fig, j, c)
        for i, g in enumerate(GROUPS):
            values = _seeds(data[c]["groups"][g]["all"], metric, 100 if success else 1)
            ax.hlines(i, min(values), max(values), colors=INK, lw=1.0)
            ax.scatter(
                values,
                [i - 0.29, i - 0.14, i + 0.15],
                s=16,
                facecolors="white",
                edgecolors=BLUE,
                linewidth=0.85,
            )
            ax.scatter([mean(values)], [i], marker="D", color=INK, s=22)
        if success:
            ax.set_xticks([0, 25, 50, 75, 100])
            ax.set_xlim(-4, 104)
        else:
            ax.set_xlim(0, max_value * 1.08)
    _legend(
        fig,
        [
            Line2D(
                [],
                [],
                ls="none",
                marker="o",
                ms=4,
                color=BLUE,
                mfc="white",
                label=label("单种子值", "Individual seed"),
            ),
            Line2D(
                [],
                [],
                marker="D",
                ms=4,
                color=INK,
                lw=1,
                label=label("三种子均值及最小至最大值", "Mean and min–max"),
            ),
        ],
        title,
    )
    _finish(fig, path)


def ablation_chart(data: dict, path: Path):
    """同初态差值按百分点作图，保留负值和零点。"""
    fig = _page()
    ax = _axes(fig, [0.24, 0.155, 0.715, 0.735], True)
    ax.axvline(0, color=INK, lw=0.85, ls="--")
    keys = (
        "language_minus_smolvla",
        "adaptive_minus_smolvla",
        "combined_minus_smolvla",
        "combined_minus_language",
        "combined_minus_adaptive",
        "interaction",
    )
    labels = (
        label("仅指令 − SmolVLA", "Language − SmolVLA"),
        label("仅调度 − SmolVLA", "Adaptive − SmolVLA"),
        label("组合 − SmolVLA", "Combined − SmolVLA"),
        label("组合 − 仅指令", "Combined − Language"),
        label("组合 − 仅调度", "Combined − Adaptive"),
        label("交互效应", "Interaction"),
    )
    bound = 5
    for j, c in enumerate(CONDITIONS):
        for i, k in enumerate(keys):
            values = _seeds(data[c]["contrasts"][k], "delta", 100)
            bound = max(bound, *map(abs, values))
            y = i + (j - 1) * 0.245
            ax.hlines(y, min(values), max(values), color=COLORS[j], lw=1)
            ax.scatter(
                [mean(values)],
                [y],
                s=22,
                color=COLORS[j],
                marker=("o", "s", "^")[j],
                label=condition_label(c) if i == 0 else None,
            )
    ax.legend(
        loc="lower center", bbox_to_anchor=(0.5, 1), ncol=3, frameon=False, fontsize=10
    )
    ax.set_xlim(-bound * 1.1, bound * 1.1)
    ax.set_yticks(range(6), labels)
    ax.set_ylim(5.5, -0.5)
    ax.set_xlabel(
        label(
            "配对成功率差（百分点，三种子均值及最小至最大值）",
            "Paired difference (percentage points, mean and range of 3 seeds)",
        ),
        fontsize=10,
        labelpad=6,
    )
    _finish(fig, path)


def latency_chart(data: dict, path: Path):
    """分别给出三条件中位延迟和第九十五百分位的跨种子均值。"""
    fig = _page()
    bound = max(
        mean(_seeds(data[c]["groups"][g]["all"], "inference_p95_ms"))
        for c in CONDITIONS
        for g in GROUPS
    )
    for j, c in enumerate(CONDITIONS):
        ax = _condition_axes(fig, j, c)
        for i, g in enumerate(GROUPS):
            median, p95 = [
                mean(_seeds(data[c]["groups"][g]["all"], "inference_" + k + "_ms"))
                for k in ("median", "p95")
            ]
            ax.hlines(i, median, p95, color=INK, lw=1)
            ax.scatter(median, i, color=BLUE, s=23)
            ax.scatter(p95, i, marker="|", color=ORANGE, s=95, linewidth=1.5)
        ax.set_xlim(0, bound * 1.08)
    _legend(
        fig,
        [
            Line2D(
                [],
                [],
                ls="none",
                marker="o",
                ms=5,
                color=BLUE,
                label=label("种子内中位数的均值", "Mean of medians"),
            ),
            Line2D(
                [],
                [],
                ls="none",
                marker="|",
                ms=9,
                color=ORANGE,
                mew=1.5,
                label=label("种子内 P95 的均值", "Mean of P95 values"),
            ),
        ],
        label("动作块推理延迟（ms）", "Inference latency per chunk (ms)"),
    )
    _finish(fig, path)
