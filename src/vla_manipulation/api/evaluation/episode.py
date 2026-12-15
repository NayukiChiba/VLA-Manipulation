"""将配置、仿真器、模型与证据目录绑定到独立运行编号。"""

import json
import os
import subprocess
from datetime import UTC, datetime
from time import perf_counter

from configs import evaluation_config, model_config, paths
from src.vla_manipulation.application.use_cases.evaluation.episode import run_episode


def run(command: str, device: str | None = None) -> dict:
    """执行设备与首帧检查或单个评测回合。

    Args:
        command: setup 只取首帧，eval 继续进行策略推理与视频回读。
        device: 可选 CLI 设备覆盖。

    Returns:
        已保存到输出目录的运行摘要。

    Raises:
        ValueError: 参数不符合当前基座要求。
        RuntimeError: 环境、权重、推理或证据写入失败。
    """
    if command not in {"setup", "eval"}:
        raise ValueError("仅支持 setup 和 eval")
    model = dict(model_config)
    if device is not None:
        model["device"] = device
    if model["device"] not in ("cuda", "cpu"):
        raise ValueError("请显式选择 cuda 或 cpu，禁止自动切换设备")
    settings = dict(evaluation_config)
    if settings["suite"] != "libero_spatial" or not 0 <= settings["task_id"] < 10:
        raise ValueError("单回合检查仅支持 Spatial 任务 0–9")
    if settings["max_steps"] <= 0 or settings["control_hz"] <= 0:
        raise ValueError("max_steps 和 control_hz 必须为正")
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S%fZ")
    run_id = f"smolvla_{settings['suite']}_s{settings['seed']}_{stamp}"
    directory = paths.output_dir / "runs" / run_id
    directory.mkdir(parents=True)
    snapshot = paths.snapshots_dir / run_id
    snapshot.mkdir(parents=True)
    print(f"run_id={run_id}", flush=True)
    started = perf_counter()
    code = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=paths.config_dir.parent,
        capture_output=True,
        text=True,
    )
    result = {
        "run_id": run_id,
        "command": command,
        "commit": code.stdout.strip() or None,
        "model": model,
        "evaluation": settings,
    }
    stage = "dependencies"
    try:
        import torch

        from src.vla_manipulation.infrastructure.policies.smolvla import load_predictor
        from src.vla_manipulation.infrastructure.simulation.evidence import (
            encode,
            frame,
            save_initial,
            write_json,
        )
        from src.vla_manipulation.infrastructure.simulation.libero import (
            environment,
            prepare,
        )

        stage = "device"
        runtime = prepare(
            model["device"], settings["seed"], paths.output_dir / "libero"
        )
        result["runtime"] = runtime
        write_json(snapshot / "config.json", result)
        stage = "environment"
        with environment(settings) as (task, obs, advance):
            runtime["renderer"] = os.environ["MUJOCO_GL"]
            result.update(task=task, **save_initial(directory, obs))
            write_json(directory / "initial.json", result)
            if command == "eval":
                stage = "model"
                predict, details = load_predictor(model, runtime["device"], task)
                result.update(details)
                frames = [frame(obs)]
                stage = "episode"
                with (directory / "steps.jsonl").open("x", encoding="utf-8") as stream:

                    def record(current, row):
                        row["state"] = current["observation.state"].tolist()
                        stream.write(json.dumps(row, allow_nan=False) + "\n")
                        stream.flush()
                        frames.append(frame(current))

                    result.update(
                        run_episode(
                            obs,
                            settings["max_steps"],
                            predict=predict,
                            advance=advance,
                            record=record,
                        )
                    )
                if runtime["device"] == "cuda":
                    result["peak_allocated_bytes"] = torch.cuda.max_memory_allocated()
                stage = "video"
                result.update(encode(directory, frames, settings["control_hz"]))
        result["elapsed_seconds"] = perf_counter() - started
        write_json(directory / "result.json", result)
        return result
    except (Exception, KeyboardInterrupt) as exc:
        # 不将可能包含授权头、签名 URL 或个人路径的第三方异常消息写入归档。
        (directory / "error.json").write_text(
            json.dumps(
                {**result, "stage": stage, "error": type(exc).__name__}, indent=2
            )
        )
        if isinstance(exc, KeyboardInterrupt):
            raise
        hints = {
            "dependencies": "用 uv sync --locked --extra simulation 安装仿真依赖",
            "device": "核对 CUDA 可用性、驱动和 PyTorch 构建",
            "environment": "检查 EGL、场景资源与初始状态编号",
            "model": "检查模型缓存、处理器版本和显存",
            "episode": "检查观测、动作和最后一条逐步记录",
            "video": "检查视频编码器和剩余空间",
        }
        raise RuntimeError(
            f"{stage} 失败 ({type(exc).__name__})，{hints[stage]}。记录见 outputs/runs/{run_id}/error.json"
        ) from exc


def verify(first: str, second: str) -> dict:
    """核对两份已完成的评测记录。

    Args:
        first: 首次运行编号。
        second: 独立复跑编号。
    """
    from src.vla_manipulation.infrastructure.storage.compare import compare

    runs = paths.output_dir / "runs"
    if not all(name.isidentifier() for name in (first, second)):
        raise ValueError("请提供两个运行编号，不能包含路径")
    return compare(runs / first, runs / second)
