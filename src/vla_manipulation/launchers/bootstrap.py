"""用系统 Python 和 uv 准备独立训练环境，无需预装项目依赖。"""

import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path


def project_paths():
    """在安装前也使用正式的路径解析器，裸解释器由 uv 补齐读取 YAML 的依赖。"""
    try:
        from configs import paths
    except ModuleNotFoundError as exc:
        if exc.name not in {"yaml", "dotenv"} or sys.argv[1:2] != ["download"]:
            raise
        if not shutil.which("uv"):
            raise RuntimeError("请先安装 uv") from exc
        spec = sys.modules["__main__"].__spec__
        entry = ["-m", spec.name] if spec else [sys.argv[0]]
        os.execvp(
            "uv",
            [
                "uv",
                "run",
                "--no-project",
                "--python",
                "3.12",
                "--with",
                "pyyaml>=6,<7",
                "--with",
                "python-dotenv>=1,<2",
                "python",
                *entry,
                *sys.argv[1:],
            ],
        )
    return paths


def check_host() -> None:
    """检查单卡环境和锁定版 CUDA 所需的最低驱动。

    Raises:
        RuntimeError: 主机不能运行训练或缺少所需命令。
    """
    if platform.system() != "Linux" or platform.machine() not in {"x86_64", "AMD64"}:
        raise RuntimeError("训练需要 Linux x86_64 NVIDIA 主机")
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


FALLBACKS = {
    "analysis": "图表与回放（Matplotlib、Pillow、FFmpeg）",
    "data": "示范处理（NumPy、PyArrow、PyAV）",
    "physics": "物理引擎（MuJoCo）",
    "policies": "策略（LeRobot、SmolVLA、Torch）",
}


def _sync(
    root: Path, target: Path, extra: str | None, *, development: bool, dry_run: bool
) -> None:
    """按锁文件增量同步，保留其他已经安装成功的可选组。"""
    command = ["uv", "sync", "--locked", "--python", "3.12", "--inexact"]
    if not development:
        command.append("--no-dev")
    if extra:
        command.extend(["--extra", extra])
    if dry_run:
        command.append("--dry-run")
    subprocess.run(
        command,
        cwd=root,
        env={**os.environ, "UV_PROJECT_ENVIRONMENT": str(target)},
        check=True,
    )


def install_training(
    *,
    dry_run: bool = False,
    deps_only: bool = False,
    require_gpu: bool = False,
    configure_platform=None,
) -> None:
    """先保证基础开发能力，再按安装结果和计算设备决定是否准备训练资产。

    Args:
        dry_run: 仅求解安装计划，不创建环境、不运行模型。
        deps_only: 安装依赖后停止。
        require_gpu: 要求完成 GPU 资源检查，否则返回非零状态。
        configure_platform: 完成依赖安装后绑定设备与归档。
    """
    if not shutil.which("uv"):
        raise RuntimeError("找不到 uv，请先安装 uv 并加入 PATH")
    paths = project_paths()
    root, target = paths.root, paths.venv_dir
    print(
        f"platform={paths.platform}\nvenv={target}\narchive={paths.archive_dir}",
        flush=True,
    )
    status = "计划可解析" if dry_run else "已安装"
    results = []

    def attempt(label, extra=None, *, development=False):
        try:
            _sync(root, target, extra, development=development, dry_run=dry_run)
        except subprocess.CalledProcessError as exc:
            results.append(
                f"未完成 {label}，uv 退出码 {exc.returncode}，具体包名与原因见上方 uv 输出"
            )
            return False
        results.append(f"{status} {label}")
        return True

    if not attempt("核心配置、SwanLab 与离线核验"):
        raise RuntimeError(
            "核心依赖安装失败，请根据 uv 输出检查 Python 3.12、锁文件和包源"
        )
    attempt("开发工具（pytest、Ruff、Jupyter）", development=True)
    complete = attempt(
        "完整仿真组（LeRobot、LIBERO、MuJoCo、Torch、视频）", "simulation"
    )
    if not complete:
        for key, label in FALLBACKS.items():
            attempt(label, key)
    print("\n依赖检查" if dry_run else "\n依赖安装结果", flush=True)
    for line in results:
        print(f"  {line}", flush=True)
    try:
        check_host()
    except (RuntimeError, OSError, subprocess.SubprocessError) as exc:
        print(f"GPU 训练不可用，{exc}。未下载模型和示范，未启动仿真。")
        if require_gpu:
            raise RuntimeError("当前环境未满足 GPU 运行条件") from exc
        return
    if not complete:
        print("完整仿真依赖未就绪，跳过模型、示范下载与 GPU 自检。")
        if require_gpu:
            raise RuntimeError("仿真依赖未就绪")
        return
    if dry_run or deps_only:
        print(
            "未执行 GPU 自检或下载训练资产。准备好后运行 python main.py download --training。"
        )
        return
    if configure_platform:
        configure_platform(initialize=True)
    interpreter = target / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    subprocess.run(
        [str(interpreter), "-m", "src.vla_manipulation.launchers.bootstrap"],
        cwd=root,
        check=True,
    )


if __name__ == "__main__":
    # download 的父进程可以没有任何依赖。资源自检必须在刚安装的解释器中运行。
    import json

    from src.vla_manipulation.api import prepare_training

    print(json.dumps(prepare_training(), ensure_ascii=False, indent=2))
