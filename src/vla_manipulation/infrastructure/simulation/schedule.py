"""只用开发样本的既有动作检查触发位置，不模拟新观测。"""

import json
import subprocess
from collections import Counter
from dataclasses import asdict
from hashlib import sha256
from io import BytesIO
from itertools import groupby
from pathlib import Path
from zipfile import ZipFile

from configs import paths, schedule_config, study_config
from src.vla_manipulation.domain.evaluation.study import benchmark
from src.vla_manipulation.domain.policy.schedule import gripper_sign, schedule
from src.vla_manipulation.infrastructure.storage.study_store import (
    canonical,
    publish,
    unpack,
)


def check_schedule(directory: Path) -> dict:
    """核对开发回合，以原始执行历史诊断每个动作块的触发机会。"""
    plan = (directory / "plan.json").read_bytes()
    signature = sha256(plan).hexdigest()
    cases = benchmark(study_config, True)
    if directory.name != "dev_" + signature[:16] or json.loads(plan)["cases"] != [
        asdict(c) for c in cases
    ]:
        raise ValueError("仅允许独立开发数据")
    records = {}
    summary = {}
    for case in cases:
        packet = (directory / (case.key + ".zip")).read_bytes()
        result = unpack(packet, case.key, signature)
        if result["config"]["case"] != asdict(case):
            raise ValueError("开发样本与回合条件不一致")
        with ZipFile(BytesIO(packet)) as archive:
            rows = [
                json.loads(line) for line in archive.read("steps.jsonl").splitlines()
            ]
        sign = 0
        decisions = []
        for index, block in groupby(rows, key=lambda r: r["chunk"]):
            actions = [r["raw"] for r in block]
            proposed = schedule(actions, sign, schedule_config)
            decisions.append({"chunk": index, **proposed})
            # 反事实只看当前块，下一块仍按原始策略真实执行过的全部动作计算历史。
            for action in actions:
                sign = gripper_sign(
                    action[6], sign, schedule_config["gripper_threshold"]
                )
        records[case.key] = decisions
        shortened = Counter(
            d["reason"] for d in decisions if d["steps"] < d["available"]
        )
        summary[case.suite] = {"chunks": len(decisions), "shortened": dict(shortened)}
    commit = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=paths.config_dir.parent, text=True
    ).strip()
    info = {
        "commit": commit,
        "study": signature,
        "schedule": dict(schedule_config),
        "summary": summary,
    }
    data = canonical({**info, "records": records})
    digest = sha256(data).hexdigest()
    publish(
        paths.output_dir / "runs/diagnostics/action_chunks" / f"{digest}.json", data
    )
    return {"sha256": digest, **info}
