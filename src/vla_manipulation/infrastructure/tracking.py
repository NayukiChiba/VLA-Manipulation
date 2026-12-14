"""仅上传数值指标，不收集源代码、终端、硬件及路径。"""

import os
from pathlib import Path

from dotenv import dotenv_values


def sync_series(
    kind: str, digest: str, points: list, settings: dict, env: Path, directory: Path
) -> dict:
    """将已通过验证的时间序列写入隔离的 SwanLab 实验。

    Args:
        kind: 已知的数据来源类型。
        digest: 源证据 SHA-256。
        points: 各更新步或评测种子的标量集合。
        settings: 项目名称、可见性与写入模式。
        env: 凭据文件，进程环境变量优先。
        directory: SDK 独立记录目录。
    """
    mode = settings["mode"]
    if mode not in ("offline", "online") or settings["project"] != "VLA-Manipulation":
        raise ValueError("只支持独立的 VLA 项目和离线或在线模式")
    params = {}
    if mode == "online":
        values = {**dotenv_values(env), **os.environ}
        key = values.get("SWANLAB_API_KEY")
        workspace = values.get("WHU_SWANLAB_WORKSPACE")
        if not key or not workspace:
            raise ValueError("缺少专用密钥或工作区设置")
        params["workspace"] = workspace
        os.environ["SWANLAB_API_KEY"] = key
    import swanlab

    config = swanlab.Settings(
        probe=swanlab.Settings.Probe(
            hardware=False,
            runtime=False,
            requirements=False,
            conda=False,
            git=False,
            swanlab=False,
            monitor=False,
        ),
        terminal=swanlab.Settings.Terminal(proxy_type="none"),
    )
    directory.mkdir(parents=True, exist_ok=True)
    run_id = f"{kind}_{digest[:16]}"
    run = swanlab.init(
        mode=mode,
        project=settings["project"],
        public=settings["public"],
        name=run_id,
        id=run_id,
        resume="never",
        on_online_error="raise",
        config={"sha256": digest, "points": len(points)},
        settings=config,
        log_dir=str(directory),
        **params,
    )
    actual_id = run.id
    try:
        for step, metrics in points:
            run.log(metrics, step=step)
    finally:
        swanlab.finish()
    return {"run": actual_id, "mode": mode, "sha256": digest, "points": len(points)}
