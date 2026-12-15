"""用系统 Python 和 uv 准备独立训练环境，无需预装项目依赖。"""

import os
import platform
import shutil
import subprocess
from pathlib import Path


def check_host() -> None:
    """检查单卡环境和锁定版 CUDA 所需的最低驱动。

    Raises:
        RuntimeError: 主机不能运行训练或缺少所需命令。
    """
    if platform.system() != "Linux" or platform.machine() not in {"x86_64", "AMD64"}:
        raise RuntimeError(
            "训练需要 Linux x86_64 NVIDIA 主机，本机可使用 download 复核附件"
        )
    if os.environ.get("CUDA_VISIBLE_DEVICES", "0").strip() in {"", "-1"}:
        raise RuntimeError("当前进程隐藏了 GPU")
    for command in ("git", "uv", "nvidia-smi"):
        if not shutil.which(command):
            raise RuntimeError(f"请先安装或启用 {command}")
    check = subprocess.run(
        ["nvidia-smi", "--query-gpu=driver_version", "--format=csv,noheader"],
        capture_output=True,
        text=True,
        timeout=10,
    )
    lines = check.stdout.strip().splitlines()
    if check.returncode or len(lines) != 1:
        raise RuntimeError("请使用一张可见的 NVIDIA GPU")
    major = lines[0].partition(".")[0]
    if not major.isdigit() or int(major) < 580:
        raise RuntimeError("锁定的 CUDA 13.x 需要 580 或更新的 NVIDIA 驱动")


def install_training() -> None:
    """按锁文件安装依赖，再用项目解释器进入资源下载流程。"""
    check_host()
    root = Path(__file__).resolve().parents[3]
    target = Path(os.environ.get("UV_PROJECT_ENVIRONMENT", root / ".venv"))
    if not target.is_absolute():
        target = root / target
    subprocess.run(
        [
            "uv",
            "sync",
            "--locked",
            "--python",
            "3.12",
            "--extra",
            "simulation",
            "--no-dev",
        ],
        cwd=root,
        check=True,
    )
    subprocess.run(
        [
            str(target / "bin/python"),
            "-m",
            "src.vla_manipulation.launchers.cli",
            "download",
            "--training",
        ],
        cwd=root,
        check=True,
    )
