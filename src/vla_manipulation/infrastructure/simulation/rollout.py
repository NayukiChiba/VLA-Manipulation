"""创建会话内复用模型、每回合独立创建仿真器的回放适配器。"""

import json
from collections.abc import Callable, Mapping
from dataclasses import asdict, dataclass
from functools import cached_property
from hashlib import sha256
from pathlib import Path
from time import perf_counter

from src.vla_manipulation.application.ports.evaluation import Rollout
from src.vla_manipulation.application.use_cases.evaluation.episode import run_episode
from src.vla_manipulation.application.use_cases.policy.control import adapt
from src.vla_manipulation.application.use_cases.policy.instruction import policy_input
from src.vla_manipulation.domain.evaluation.study import Case
from src.vla_manipulation.infrastructure.storage.studies import StudyArchive
from src.vla_manipulation.infrastructure.storage.study_store import archive_root


@dataclass
class RolloutSession:
    """传递可序列化的工厂，每个进程第一次接到回合时才建立策略会话。"""

    build: Callable[[], Rollout]

    @cached_property
    def evaluate(self) -> Rollout:
        """在本进程后续回合中复用策略和预热状态。"""
        return self.build()

    def __call__(self, case: Case) -> None:
        self.evaluate(case)


def create_rollout(
    protocol: dict,
    archive: StudyArchive,
    make_retriever: Callable,
    libero_dir: Path,
    controlled_config: Mapping,
    language_dev_config: Mapping,
    schedule_config: Mapping,
    training_config: Mapping,
) -> Rollout:
    """绑定冻结协议与归档，在首个待执行样本到来后才加载 CUDA 实现。

    Args:
        protocol: 含基座、评测参数和执行版本的清单。
        archive: 此次运行的证据目录。
        make_retriever: 按需创建指令检索器。
        libero_dir: 本次检出的场景配置目录。
        controlled_config: 受控光照和正式表达。
        language_dev_config: 独立开发表达。
        schedule_config: 动作前缀触发条件。
        training_config: ACT 归一化与动作块参数。
    """
    model_config = protocol["model"]
    evaluation_config = protocol["evaluation"]
    warm = set()
    act = None
    retrieve = None
    actor = None
    runtime = None
    details = None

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
            runtime = prepare("cuda", case.seed, libero_dir)
        is_act = case.group == "act"
        if is_act and act is None:
            from src.vla_manipulation.infrastructure.policies.act import load_act

            ref = protocol["act"]
            weights = archive_root() / "training" / ref["run"] / ref["file"]
            if sha256(weights.read_bytes()).hexdigest() != ref["sha256"]:
                raise ValueError("ACT 权重摘要不匹配")
            act = load_act(weights, training_config, protocol["stats"])
        if not is_act and actor is None:
            actor, details = load_policy(model_config, "cuda")
        if case.group in {"language", "combined"} and retrieve is None:
            retrieve = make_retriever()
        settings = dict(evaluation_config)
        settings.update({k: v for k, v in asdict(case).items() if k in settings})
        path = archive.local / "runs" / archive.session / case.key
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
                **(
                    {"parallel": protocol["parallel"]} if "parallel" in protocol else {}
                ),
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
            decision = policy_input(
                case, task, controlled_config, language_dev_config, retrieve
            )
            row = {
                **diagnostics,
                "language": decision,
                "decisions": [],
                "key": case.key,
                "signature": archive.signature,
                "session": archive.session,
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
        archive.save(case, path)
        print(
            case.key,
            row["reason"],
            row["steps"],
            round(row["elapsed_seconds"], 2),
            flush=True,
        )

    return evaluate
