"""在临时目录和 Drive 项目目录之间核对单回合记录。"""

import json
from pathlib import Path

from configs import paths
from src.vla_manipulation.infrastructure.storage.compare import compare
from src.vla_manipulation.infrastructure.storage.study_store import publish


def mirror(first: str, second: str, source: Path, target: Path) -> dict:
    """验证两个独立回合，再按文件白名单复制并复核。

    Args:
        first: 首次评测编号。
        second: 复跑编号。
        source: 项目源根目录。
        target: 项目目标根目录。
    """
    names = (first, second)
    if not all(n.isidentifier() and n.startswith("smolvla_") for n in names):
        raise ValueError("运行编号无效")
    local_runs = paths.runs_dir.relative_to(paths.root)
    snapshots = paths.snapshots_dir.relative_to(paths.root)
    files = []
    for name in names:
        files.extend(
            local_runs / name / file
            for file in (
                "initial.json",
                "initial.png",
                "result.json",
                "steps.jsonl",
                "episode.mp4",
                "terminal.png",
            )
        )
        files.append(snapshots / name / "config.json")
    for rel in files:
        for root in (source, target):
            full = root / rel
            if full.resolve() != root.resolve() / rel:
                raise ValueError("归档路径包含链接")
        if not (source / rel).is_file():
            raise ValueError(f"缺少文件 {rel}")
        if (target / rel).exists() and (target / rel).read_bytes() != (
            source / rel
        ).read_bytes():
            raise ValueError(f"归档冲突 {rel}")

    def verify(root):
        runs = root / local_runs
        for name in names:
            config = json.loads((root / snapshots / name / "config.json").read_bytes())
            row = json.loads((runs / name / "result.json").read_bytes())
            if config.get("run_id") != name or any(
                config[k] != row[k] for k in ("model", "evaluation", "commit")
            ):
                raise ValueError("快照不属于对应运行")
        return compare(runs / first, runs / second)

    verify(source)
    for rel in files:
        publish(target / rel, (source / rel).read_bytes())
    return {"verified_files": len(files), **verify(target)}


if __name__ == "__main__":
    from argparse import ArgumentParser

    from scripts.colab import drive_root

    cli = ArgumentParser(description="核对并同步两个单回合记录")
    cli.add_argument("first")
    cli.add_argument("second")
    cli.add_argument("--restore", action="store_true")
    args = cli.parse_args()
    local, cloud = paths.root, drive_root(paths)
    source, target = (cloud, local) if args.restore else (local, cloud)
    print(
        json.dumps(mirror(args.first, args.second, source, target), ensure_ascii=False)
    )
