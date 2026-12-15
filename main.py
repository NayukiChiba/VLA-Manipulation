"""项目统一运行入口。"""

from scripts.launch import configure_platform
from src.vla_manipulation.launchers.cli import main

if __name__ == "__main__":
    main(configure_platform)
