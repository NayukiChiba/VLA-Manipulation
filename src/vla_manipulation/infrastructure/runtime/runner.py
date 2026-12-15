"""在临时磁盘分开检出实验提交，串行复用同一 Python 环境。"""

import os
import re
import subprocess
import sys
from contextlib import contextmanager
from pathlib import Path

from configs import act_loader_config, parallel_config, paths


@contextmanager
def exclusive(file: Path):
    """仅允许本机一个复跑进程，进程异常退出后系统自动解锁。"""
    import fcntl

    with file.open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise RuntimeError("已有复跑进程占用该设备") from exc
        yield


def checkout(repo: Path, version: str, work: Path) -> Path:
    """创建或验证受管工作区，绝不重置现有分支或覆盖改动。

    Args:
        repo: 已获取三份提交的主仓库。
        version: 精确提交编号。
        work: 配置指定的独立运行目录。
    """
    if not re.fullmatch("[0-9a-f]{40}", version):
        raise ValueError("需要完整提交编号")
    folder = work / version
    if folder.resolve() != folder or work != paths.worktrees_dir or repo != paths.root:
        raise ValueError("检出必须位于配置指定的受管工作区")
    work.mkdir(parents=True, exist_ok=True)

    def git(root, *args):
        p = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True)
        if p.returncode:
            raise RuntimeError(f"无法检出或核对 {version}，请先获取锁定提交")
        return p.stdout.strip()

    if not folder.exists():
        git(repo, "worktree", "add", "--detach", str(folder), version)
    if (
        git(folder, "rev-parse", "--show-toplevel") != str(folder)
        or git(folder, "rev-parse", "HEAD") != version
        or git(folder, "status", "--porcelain")
        or (folder / ".env").exists()
    ):
        raise ValueError(f"实验检出有修改或版本不符 {version}")
    return folder


def execute_cli(folder: Path, *args: str, revision: str | None = None) -> list[str]:
    """在隔离的解释器进程中执行命令并按顺序收集清单名称。"""
    env = {
        k: v
        for k, v in os.environ.items()
        if not k.startswith(("VLA_", "SWANLAB_", "WHU_"))
    }
    env.update(
        PYTHONUNBUFFERED="1",
        OMP_NUM_THREADS="1",
        OPENBLAS_NUM_THREADS="1",
        MUJOCO_GL="egl",
        MPLBACKEND="Agg",
        TOKENIZERS_PARALLELISM="false",
    )
    # 冻结版本只识别此存储选项，不能将当前实验配置透传给旧版。
    if os.environ.get("VLA_STORAGE_BACKEND"):
        env["VLA_STORAGE_BACKEND"] = os.environ["VLA_STORAGE_BACKEND"]
    elif revision:
        # 普通训练与父进程共用同一套路径和训练配置。
        env.update({k: v for k, v in os.environ.items() if k.startswith("VLA_")})
        # 长任务中即使用户为下次运行编辑了 YAML，本次各阶段仍使用同一并行度。
        env.update(
            VLA_PARALLEL_ENABLED=str(parallel_config["enabled"]).lower(),
            VLA_PARALLEL_WORKERS=str(parallel_config["workers"]),
            VLA_ACT_LOADER_WORKERS=str(act_loader_config["workers"]),
        )
        if args[:2] in (("act", "train"), ("act", "resume")):
            for key in ("SWANLAB_API_KEY", "WHU_SWANLAB_WORKSPACE"):
                if key in os.environ:
                    env[key] = os.environ[key]
    names = []
    print(">>>", folder.name, *args, flush=True)
    with subprocess.Popen(
        [sys.executable, str(paths.entry_file.relative_to(paths.root)), *args],
        env=env,
        cwd=folder,
        stdout=subprocess.PIPE,
        text=True,
    ) as p:
        try:
            for line in p.stdout:
                print(line, end="", flush=True)
                match = re.fullmatch(r"study=(\w+) commit=([a-f0-9]{40})", line.strip())
                if match and match[2] == (revision or folder.name):
                    names.append(match[1])
        except KeyboardInterrupt:
            # 终端同时通知前台进程组。等阶段进程排空在途回合后再关闭管道和运行锁。
            for line in p.stdout:
                print(line, end="", flush=True)
            p.wait()
            raise
        if p.wait():
            raise RuntimeError(f"{args[0]} 运行失败，核对日志后用原版本恢复")
    return names


def clean_revision(repo: Path) -> str:
    """仅允许未暂存的平台、评测并行和加载设置，其他改动仍须先提交。"""

    def git(*args):
        return subprocess.check_output(["git", *args], cwd=repo, text=True).strip()

    status = subprocess.check_output(["git", "status", "--porcelain", "-z"], cwd=repo)
    # 并行参数另写入评测清单。暂存、删除、新增及其他模块的改动仍拒绝运行。
    allowed = {
        b" M " + os.fsencode(file.relative_to(paths.root).as_posix())
        for file in (
            paths.platform_file,
            paths.platform_file.with_name("parallel.yaml"),
            paths.platform_file.with_name("act_loader.yaml"),
        )
    }
    if status and not set(status.removesuffix(b"\0").split(b"\0")) <= allowed:
        raise ValueError("运行前请先提交代码或使用干净检出")
    return git("rev-parse", "HEAD")


def current_revision(repo: Path) -> str:
    """读取当前检出版本，计划预览允许尚未提交的改动。"""
    return subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=repo, text=True
    ).strip()
