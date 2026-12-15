"""组装冻结的 Colab 基准、GPU 模型与逐回合归档。"""

import json
import subprocess
from dataclasses import asdict
from hashlib import sha256
from time import perf_counter
from uuid import uuid4

from configs import (
    controlled_config,
    evaluation_config,
    language_dev_config,
    model_config,
    paths,
    schedule_config,
    study_config,
    training_config,
)
from src.vla_manipulation.application.evaluation.episode import run_episode
from src.vla_manipulation.application.evaluation.study import execute
from src.vla_manipulation.application.policy.control import adapt
from src.vla_manipulation.domain.evaluation.controlled import instruction
from src.vla_manipulation.domain.evaluation.study import benchmark
from src.vla_manipulation.infrastructure.storage.study_store import (
    canonical,
    drive_root,
    pack,
    publish,
    unpack,
)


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
    return run_matrix(cases, protocol, "dev" if development else "benchmark", limit)


def run_matrix(cases: list, protocol: dict, prefix: str, limit: int | None) -> dict:
    """按冻结协议执行基准、配对实验或检查点开发回放。"""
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
    name = prefix + "_" + signature[:16]
    root = drive_root() / "outputs" / "studies" / name
    local = paths.output_dir / "studies" / name
    print(f"study={name} commit={protocol['commit']}", flush=True)
    publish(root / "plan.json", data)
    publish(local / "plan.json", data)
    session = uuid4().hex
    warm = set()
    act = None
    retrieve = None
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
        nonlocal actor, runtime, details, act, retrieve
        import torch

        from src.vla_manipulation.infrastructure.policies.smolvla import load_policy
        from src.vla_manipulation.infrastructure.simulation.evidence import (
            encode,
            frame,
            save_initial,
            write_json,
        )
        from src.vla_manipulation.infrastructure.simulation.libero import (
            environment,
            prepare,
            reseed,
        )

        if runtime is None:
            runtime = prepare("cuda", case.seed, paths.output_dir / "libero")
        is_act = case.group == "act"
        if is_act and act is None:
            from src.vla_manipulation.infrastructure.policies.act import load_act

            ref = protocol["act"]
            weights = drive_root() / "outputs/training" / ref["run"] / ref["file"]
            if sha256(weights.read_bytes()).hexdigest() != ref["sha256"]:
                raise ValueError("ACT 权重摘要不匹配")
            act = load_act(weights, training_config, protocol["stats"])
        if not is_act and actor is None:
            actor, details = load_policy(model_config, "cuda")
        if case.group in {"language", "combined"} and retrieve is None:
            from src.vla_manipulation.api.policies.language import make_retriever

            retrieve = make_retriever()
        settings = dict(evaluation_config)
        settings.update({k: v for k, v in asdict(case).items() if k in settings})
        path = local / "runs" / session / case.key
        path.mkdir(parents=True)
        reseed(case.seed)
        started = perf_counter()
        scale = (
            controlled_config["lighting_scale"] if case.condition == "lighting" else 1.0
        )
        diagnostics = {}
        with environment(settings, lighting_scale=scale, diagnostics=diagnostics) as (
            task,
            obs,
            advance,
        ):
            from OpenGL import GL

            renderer = GL.glGetString(GL.GL_RENDERER)
            if not renderer or b"llvmpipe" in renderer.lower():
                raise RuntimeError("未检测到 GPU 渲染，请检查 NVIDIA EGL")
            runtime["renderer"] = renderer.decode()
            config = {
                "commit": protocol["commit"],
                "runtime": runtime,
                "model": protocol["act"] if is_act else dict(model_config),
                "lighting_scale": scale,
                "evaluation": settings,
                "case": asdict(case),
                **(
                    {
                        "n_action_steps": training_config["n_action_steps"],
                        "chunk_size": training_config["chunk_size"],
                    }
                    if is_act
                    else details
                ),
            }
            write_json(path / "config.json", config)
            text = instruction(case, task, controlled_config, language_dev_config)
            decision = {
                "input": text,
                "instruction": None if is_act else text,
                "reason": "no_language" if is_act else "original",
                "retrieval_ms": 0.0,
            }
            if case.group in {"language", "combined"}:
                decision = retrieve(text)
            row = {
                **diagnostics,
                "language": decision,
                "decisions": [],
                "key": case.key,
                "signature": signature,
                "session": session,
                "task": task,
                "config": config,
                **save_initial(path, obs),
            }

            def begin():
                return act() if is_act else actor(decision["instruction"])

            if is_act not in warm:
                begin()(obs)
                torch.cuda.synchronize()
                warm.add(is_act)
            reseed(case.seed)
            infer = begin()
            if case.group in {"adaptive", "combined"}:
                infer = adapt(infer, schedule_config, row["decisions"])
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
            row["loop_seconds"] += decision["retrieval_ms"] / 1000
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
