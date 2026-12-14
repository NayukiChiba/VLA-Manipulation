"""组装冻结的 Colab 基准、GPU 模型与逐回合归档。"""

import json
import subprocess
from dataclasses import asdict
from hashlib import sha256
from time import perf_counter
from uuid import uuid4

from configs import evaluation_config, model_config, paths, study_config

from ..application.episode import run_episode
from ..application.study import execute
from ..domain.study import benchmark
from ..infrastructure.study_store import canonical, drive_root, pack, publish, unpack


def study(
    development: bool = False, limit: int | None = None, plan: bool = False
) -> dict:
    """列出离线清单或在已挂载的 Colab 上运行。

    Args:
        development: 仅评估独立开发样本。
        limit: 单次进程新回合预算。
        plan: 仅返回预登记内容，不加载仿真依赖。
    """
    cases = benchmark(study_config, development)
    protocol = {
        "model": dict(model_config),
        "evaluation": dict(evaluation_config),
        "cases": [asdict(c) for c in cases],
    }
    if plan:
        return protocol
    if model_config["device"] != "cuda" or evaluation_config["control_hz"] != 20:
        raise ValueError("正式方案仅支持 CUDA 和 20 Hz 控制")
    repo = paths.config_dir.parent

    def git(*args):
        return subprocess.check_output(["git", *args], cwd=repo, text=True).strip()

    if git("status", "--porcelain"):
        raise ValueError("运行前请先提交代码或使用干净检出")
    protocol["commit"] = git("rev-parse", "HEAD")
    data = canonical(protocol)
    signature = sha256(data).hexdigest()
    name = ("dev_" if development else "benchmark_") + signature[:16]
    root = drive_root() / "outputs" / "studies" / name
    local = paths.output_dir / "studies" / name
    print(f"study={name} commit={protocol['commit']}", flush=True)
    publish(root / "plan.json", data)
    publish(local / "plan.json", data)
    session = uuid4().hex
    warm = False
    actor = None
    runtime = None
    details = None

    def existing(case):
        target = root / (case.key + ".zip")
        if not target.exists():
            return False
        unpack(target.read_bytes(), case.key, signature)
        return True

    def failure(case, error):
        record = {
            "case": asdict(case),
            "session": session,
            "error": error,
            "signature": signature,
        }
        publish(root / "errors" / f"{case.key}_{session}.json", canonical(record))

    def evaluate(case):
        nonlocal actor, runtime, details, warm
        import torch

        from ..infrastructure.evidence import encode, frame, save_initial, write_json
        from ..infrastructure.libero import environment, prepare, reseed
        from ..infrastructure.smolvla import load_policy

        if actor is None:
            runtime = prepare("cuda", case.seed, paths.output_dir / "libero")
            actor, details = load_policy(model_config, "cuda")
        settings = dict(evaluation_config)
        settings.update({k: v for k, v in asdict(case).items() if k in settings})
        path = local / "runs" / session / case.key
        path.mkdir(parents=True)
        reseed(case.seed)
        started = perf_counter()
        with environment(settings) as (task, obs, advance):
            from OpenGL import GL

            renderer = GL.glGetString(GL.GL_RENDERER)
            if not renderer or b"llvmpipe" in renderer.lower():
                raise RuntimeError("未检测到 GPU 渲染，请检查 NVIDIA EGL")
            runtime["renderer"] = renderer.decode()
            config = {
                "commit": protocol["commit"],
                "runtime": runtime,
                "model": dict(model_config),
                "evaluation": settings,
                "case": asdict(case),
                **details,
            }
            write_json(path / "config.json", config)
            row = {
                "key": case.key,
                "signature": signature,
                "session": session,
                "task": task,
                "config": config,
                **save_initial(path, obs),
            }
            if not warm:
                actor(task)(obs)
                torch.cuda.synchronize()
                warm = True
            reseed(case.seed)
            infer = actor(task)
            torch.cuda.reset_peak_memory_stats()
            frames = [frame(obs)]

            def predict(current):
                torch.cuda.synchronize()
                result = infer(current)
                torch.cuda.synchronize()
                return result

            with (path / "steps.jsonl").open("x") as stream:

                def record(current, step):
                    step["state"] = current["observation.state"].tolist()
                    stream.write(json.dumps(step, allow_nan=False) + "\n")
                    frames.append(frame(current))

                row.update(
                    run_episode(
                        obs,
                        case.max_steps,
                        predict=predict,
                        advance=advance,
                        record=record,
                    )
                )
            row["peak_allocated_bytes"] = torch.cuda.max_memory_allocated()
        before_encode = perf_counter()
        row.update(encode(path, frames, settings["control_hz"]))
        row.update(
            encode_seconds=perf_counter() - before_encode,
            elapsed_seconds=perf_counter() - started,
        )
        write_json(path / "result.json", row)
        packet = pack(path)
        unpack(packet, case.key, signature)
        publish(root / (case.key + ".zip"), packet)
        print(
            case.key,
            row["reason"],
            row["steps"],
            round(row["elapsed_seconds"], 2),
            flush=True,
        )

    return {"study": name, **execute(cases, existing, evaluate, failure, limit)}
