"""将命令行参数传给应用入口。"""

import json
from pathlib import Path

from .args.m1 import parser


def main() -> None:
    """解析命令并显示运行摘要，错误时返回非零状态。"""
    cli = parser()
    args = cli.parse_args()
    try:
        from ..api import (
            ablate,
            archive,
            audit,
            check_language,
            check_schedule,
            describe_model,
            download_release,
            export_model,
            figures,
            freeze,
            media,
            play,
            prepare_data,
            reproduce,
            review,
            run,
            serve,
            smoke,
            study,
            track,
            train,
            verify,
        )

        if args.command == "download":
            result = download_release(Path(args.file) if args.file else None)
        elif args.command == "play":
            result = play(args.video)
        elif args.command == "freeze":
            result = freeze(args.study, Path(args.model), Path(args.sources))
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
            import sys
            from contextlib import redirect_stdout

            sink = sys.stdout
            with redirect_stdout(sys.stderr):
                serve(Path(args.directory), args.group, sys.stdin, sink)
            return
        elif args.command == "export-model":
            result = export_model(args.act_run, Path(args.directory))
        elif args.command == "describe-model":
            result = describe_model()
        elif args.command == "ablate":
            result = ablate(
                args.act_run, args.development, args.limit, args.plan, args.curve
            )
        elif args.command == "check-language":
            result = check_language()
        elif args.command == "check-schedule":
            result = check_schedule(Path(args.directory))
        elif args.command == "train":
            result = train(args.resume, args.until)
        elif args.command == "prepare-data":
            result = prepare_data(args.check)
        elif args.command == "study":
            result = study(args.development, args.limit, args.plan)
        elif args.command == "archive":
            result = archive(args.first, args.second, args.restore)
        elif args.command == "audit":
            result = audit(Path(args.directory), args.progress)
        elif args.command == "verify":
            if args.first is not None and args.second is None:
                raise ValueError("请提供两个编号或不提供编号")
            result = review() if args.first is None else verify(args.first, args.second)
        else:
            result = run(args.command, args.device)
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except (ValueError, RuntimeError, OSError) as exc:
        cli.exit(1, f"{exc}\n")
