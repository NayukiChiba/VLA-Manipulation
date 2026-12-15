"""将命令行参数传给应用入口。"""

import json
import subprocess
import sys
from pathlib import Path

from src.vla_manipulation.launchers.args import parser


def main() -> None:
    """解析命令并显示运行摘要，错误时返回非零状态。"""
    cli = parser()

    args = cli.parse_args()
    try:
        if args.command == "download":
            from src.vla_manipulation.launchers.bootstrap import install_training

            install_training(
                dry_run=args.dry_run,
                deps_only=args.deps_only,
                require_gpu=args.training,
            )
            return
        from src.vla_manipulation.api import (
            ablate,
            audit,
            check_act,
            check_language,
            check_schedule,
            describe_model,
            export_model,
            figures,
            media,
            prepare_data,
            prepare_training,
            reproduce,
            run,
            serve,
            smoke,
            study,
            track,
            train,
            verify,
        )

        if args.command == "prepare":
            result = prepare_training()
        elif args.command == "figures":
            result = figures(Path(args.root), args.study)
        elif args.command == "media":
            result = media(Path(args.directory), args.development)
        elif args.command == "reproduce":
            result = reproduce(args.through, args.plan)
        elif args.command == "track":
            result = track(args.kind, Path(args.source), args.online)
        elif args.command == "verify-model":
            result = smoke(Path(args.directory), args.group)
        elif args.command == "serve":
            from contextlib import redirect_stdout

            sink = sys.stdout
            with redirect_stdout(sys.stderr):
                serve(Path(args.directory), args.group, sys.stdin, sink)
            return
        elif args.command == "ablate":
            if args.step == "plan":
                result = ablate(plan=True)
            else:
                result = ablate(
                    args.act_run, development=args.step == "pilot", limit=args.limit
                )
        elif args.command == "check-language":
            result = check_language()
        elif args.command == "check-schedule":
            result = check_schedule(Path(args.directory))
        elif args.command == "act":
            if args.step in {"train", "resume"}:
                result = train(resume=args.step == "resume", until=args.until)
            elif args.step == "check":
                result = check_act(args.act_run)
            elif args.step == "curve":
                result = ablate(args.act_run, development=True, curve=True)
            else:
                result = export_model(args.act_run, Path(args.directory))
        elif args.command == "data":
            result = prepare_data(check=args.step == "check")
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
                result = study(development=args.step == "dev", limit=args.limit)
        elif args.command == "audit":
            result = audit(Path(args.directory), args.progress)
        else:
            cli.error("未知命令")
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except (ValueError, RuntimeError, OSError, subprocess.SubprocessError) as exc:
        cli.exit(1, f"{exc}\n")


if __name__ == "__main__":
    main()
