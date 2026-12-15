"""课程项目统一入口，训练安装只依赖标准库与 uv。"""

import subprocess
import sys

from src.vla_manipulation.launchers.args.m1 import parser
from src.vla_manipulation.launchers.cli import main

if __name__ == "__main__":
    if sys.argv[1:2] == ["download"] and parser().parse_args().training:
        from src.vla_manipulation.launchers.bootstrap import install_training

        try:
            install_training()
        except (OSError, RuntimeError, subprocess.SubprocessError) as exc:
            sys.exit(f"训练环境准备失败，请检查上方日志。{exc}")
    else:
        main()
