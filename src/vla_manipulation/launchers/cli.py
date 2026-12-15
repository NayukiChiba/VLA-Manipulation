"""将命令行参数传给应用入口。"""

import json
import subprocess
from pathlib import Path
from time import perf_counter

from src.vla_manipulation.launchers.args import parser
from src.vla_manipulation.launchers.download import (
    configure_runtime,
    install_training,
    setup_and_reproduce,
)


def _evaluate(run, *args, **kwargs):
    """按评测入口的墙钟时间计算吞吐，只计本次新归档的回合。"""
    started = perf_counter()
    result = run(*args, **kwargs)
    elapsed = perf_counter() - started
    if result and elapsed > 0:
        batches = result.get("checkpoints", [result])
        completed = sum(batch["completed"] for batch in batches)
        if completed:
            print(
                f"batch_seconds={elapsed:.2f} "
                f"episodes_per_min={60 * completed / elapsed:.2f}",
                flush=True,
            )
    return result


def main() -> None:
    """解析命令并显示运行摘要，错误时返回非零状态。"""
    cli = parser()

    args = cli.parse_args()
    try:
        if args.command == "download":
            install_training(
                dry_run=args.dry_run,
                deps_only=args.deps_only,
                require_gpu=args.training,
            )
            return
        if args.command == "reproduce" and args.setup:
            setup_and_reproduce(args.through)
            return
        preview = getattr(args, "plan", False) or getattr(args, "step", None) in {
            "plan",
            "describe",
            "verify",
        }
        if not preview:
            configure_runtime()
        from src.vla_manipulation.api import (
            ablate,
            benchmark_act,
            check_act,
            describe_model,
            export_model,
            prepare_data,
            reproduce,
            run,
            study,
            train,
            verify,
        )

        if args.command == "reproduce":
            result = reproduce(args.through, args.plan)
        elif args.command == "ablate":
            if args.step == "plan":
                result = ablate(plan=True)
            else:
                result = _evaluate(
                    ablate,
                    args.act_run,
                    development=args.step == "pilot",
                    limit=args.limit,
                )
        elif args.command == "act":
            if args.step == "data":
                result = prepare_data(check=args.data_step == "check")
            elif args.step == "benchmark":
                result = benchmark_act()
            elif args.step in {"train", "resume"}:
                result = train(resume=args.step == "resume", until=args.until)
            elif args.step == "check":
                result = check_act(args.act_run)
            elif args.step == "curve":
                result = _evaluate(ablate, args.act_run, development=True, curve=True)
            else:
                result = export_model(args.act_run, Path(args.directory))
        elif args.command == "baseline":
            if args.step in {"setup", "eval"}:
                result = run(args.step, args.device)
            elif args.step == "verify":
                result = verify(args.first, args.second)
            elif args.step == "describe":
                result = describe_model()
            elif args.step == "plan":
                result = study(plan=True)
            else:
                result = _evaluate(
                    study, development=args.step == "dev", limit=args.limit
                )
        else:
            cli.error("未知命令")
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except (ValueError, RuntimeError, OSError, subprocess.SubprocessError) as exc:
        cli.exit(1, f"{exc}\n")


if __name__ == "__main__":
    main()
