"""只用构造数据测试画布和图元，内存中的检查图不落盘。"""

from io import BytesIO
from itertools import product


def check_canvas():
    """在已安装可选依赖的 Colab 解释器上逐图检查输出与画布。"""
    from PIL import Image

    from src.vla_manipulation.domain.evaluation.controlled import CONDITIONS, GROUPS
    from src.vla_manipulation.infrastructure.reporting import charts

    def table():
        return {
            "per_seed": {
                i: {
                    "success_rate": i / 2,
                    "effective_hz": i + 2,
                    "inference_median_ms": 1,
                    "inference_p95_ms": 2,
                    "delta": (i - 1) / 4,
                }
                for i in range(3)
            }
        }

    contrasts = (
        "language_minus_smolvla",
        "adaptive_minus_smolvla",
        "combined_minus_smolvla",
        "combined_minus_language",
        "combined_minus_adaptive",
        "interaction",
    )
    data = {
        c: {
            "groups": {g: {"all": table()} for g in GROUPS},
            "contrasts": {k: table() for k in contrasts},
        }
        for c in CONDITIONS
    }
    baseline = {f"{s}/task_{t}": table() for s, t in product(charts.SUITES, range(10))}
    history = [{"loss": 1 / n} for n in range(1, 201)]
    val = [{"step": x, "l1": 1 / x} for x in (50, 100, 150, 200)]
    curve = [{"success_rate": i / 4} for i in range(4)]
    for draw, args in (
        (charts.training_chart, (history, val, curve, 200)),
        (charts.benchmark_chart, (baseline,)),
        (charts.controlled_chart, (data, "success_rate")),
        (charts.controlled_chart, (data, "effective_hz")),
        (charts.latency_chart, (data,)),
        (charts.ablation_chart, (data,)),
    ):
        with BytesIO() as buf:
            draw(*args, buf)
            buf.seek(0)
            with Image.open(buf) as img:
                assert img.format == "PNG" and img.size == (1920, 1080)
                img.verify()
    assert not charts.plt.get_fignums()


def test_canvas():
    import pytest

    pytest.importorskip("matplotlib")
    check_canvas()


if __name__ == "__main__":
    check_canvas()
