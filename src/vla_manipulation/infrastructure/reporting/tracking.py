"""区分训练现场记录与事后复算，限制环境采集范围。"""

import os
from contextlib import contextmanager
from pathlib import Path

from dotenv import dotenv_values

from src.vla_manipulation.domain.reporting.series import experiment_name


@contextmanager
def experiment(
    name: str,
    config: dict,
    settings: dict,
    env: Path,
    directory: Path,
    *,
    resume_id: str | None = None,
    training: bool = False,
):
    """在指定项目中记录显式提供的指标，退出时刷新日志并清理临时凭据。

    Args:
        name: 公开的实验名。
        config: 经筛选的非敏感实验参数。
        settings: 项目、可见性及在线或离线模式。
        env: 本机凭据来源。
        directory: SDK 的日志目录。
        resume_id: 恢复时经本地记录确认的云端实验编号。
        training: 仅在实际训练进程采集设备、依赖及训练标准输出。
    """
    mode = settings["mode"]
    if mode not in ("offline", "online") or settings["project"] != "VLA-Manipulation":
        raise ValueError("只支持独立的 VLA 项目和离线或在线模式")
    params = {}
    key = None
    if mode == "online":
        values = {**dotenv_values(env), **os.environ}
        key = values.get("SWANLAB_API_KEY")
        workspace = values.get("WHU_SWANLAB_WORKSPACE")
        if not key or not workspace:
            raise ValueError("缺少专用密钥或工作区设置")
        params["workspace"] = workspace

    import swanlab

    privacy = swanlab.Settings(
        interactive=False,
        probe=swanlab.Settings.Probe(
            hardware=training,
            runtime=False,
            requirements=training,
            conda=False,
            git=False,
            swanlab=False,
            monitor=training,
        ),
        terminal=swanlab.Settings.Terminal(proxy_type="stdout" if training else "none"),
    )
    directory.mkdir(parents=True, exist_ok=True)
    previous = os.environ.get("SWANLAB_API_KEY")
    try:
        if key:
            os.environ["SWANLAB_API_KEY"] = key
        run = swanlab.init(
            mode=mode,
            project=settings["project"],
            public=settings["public"],
            name=name,
            id=resume_id,
            resume="must" if resume_id else "never",
            on_online_error="raise",
            config=config,
            settings=privacy,
            log_dir=str(directory),
            **params,
        )
        try:
            if resume_id and run.id != resume_id:
                raise RuntimeError("SwanLab 恢复编号不一致")
            yield run
        except BaseException:
            swanlab.finish(state="crashed", error="记录中断")
            raise
        else:
            swanlab.finish()
    finally:
        if previous is None:
            os.environ.pop("SWANLAB_API_KEY", None)
        else:
            os.environ["SWANLAB_API_KEY"] = previous


def sync_series(
    kind: str, digest: str, points: list, settings: dict, env: Path, directory: Path
) -> dict:
    """按已核验的来源摘要记录完整指标序列。"""
    name = experiment_name(settings["platform"], kind, digest)
    config = {"sha256": digest, "points": len(points), "platform": settings["platform"]}
    with experiment(name, config, settings, env, directory) as run:
        actual_id = run.id
        for step, metrics in points:
            run.log(metrics, step=step)
    return {"run": actual_id, "mode": settings["mode"], **config}
