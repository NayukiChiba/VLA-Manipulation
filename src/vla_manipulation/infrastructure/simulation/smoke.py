"""在开发初态核验导出策略，独立于训练和正式评测目录。"""

import json
from hashlib import sha256
from pathlib import Path
from uuid import uuid4

from configs import evaluation_config, paths
from src.vla_manipulation.application.use_cases.evaluation.episode import run_episode
from src.vla_manipulation.domain.evaluation.metrics import seed_metrics
from src.vla_manipulation.infrastructure.policies.inference import load_agent


def smoke(folder: Path, group: str) -> dict:
    """加载一个交付策略，完成一回合并回读视频。

    Args:
        folder: export-model 生成的目录。
        group: act、smolvla 或 combined，每次只运行一组。
    """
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

    settings = dict(evaluation_config, initial_state=47)
    runtime = prepare("cuda", settings["seed"], paths.output_dir / "libero")
    agent = load_agent(folder, group)
    run = f"smoke_{group}_{uuid4().hex}"
    output = paths.output_dir / "runs" / run
    output.mkdir(parents=True)
    with environment(settings) as (text, obs, step):
        instruction = None if group == "act" else text
        agent(instruction)(obs)
        predict = agent(instruction)
        info = {
            "run_id": run,
            "group": group,
            "evaluation": settings,
            "runtime": runtime,
            "instruction": instruction,
            "task": text,
            "policy_sha256": sha256((folder / "policy.json").read_bytes()).hexdigest(),
            **save_initial(output, obs),
        }
        frames = [frame(obs)]
        with (output / "steps.jsonl").open("x") as log:

            def record(current, row):
                row["state"] = current["observation.state"].tolist()
                log.write(json.dumps(row, allow_nan=False) + "\n")
                frames.append(frame(current))

            info.update(
                run_episode(
                    obs,
                    settings["max_steps"],
                    predict=predict,
                    advance=step,
                    record=record,
                )
            )
    info.update(encode(output, frames, settings["control_hz"]))
    info["metrics"] = seed_metrics([info])
    write_json(output / "result.json", info)
    return info
