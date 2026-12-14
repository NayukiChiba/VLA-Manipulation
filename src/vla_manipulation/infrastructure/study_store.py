"""单写者按回合在隔离目录写入独立、自校验的证据包。"""

import io
import json
import os
from hashlib import sha256
from pathlib import Path
from uuid import uuid4
from zipfile import ZIP_DEFLATED, BadZipFile, ZipFile

FILES = {
    "config.json",
    "result.json",
    "steps.jsonl",
    "episode.mp4",
    "terminal.png",
    "initial.png",
}


def canonical(obj) -> bytes:
    """序列化清单并拒绝非有限数。"""
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, allow_nan=False).encode()


def drive_root() -> Path:
    """仅返回已实际挂载且带有项目标志的专用目录。"""
    mount = Path("/content/drive")
    root = mount / "MyDrive/VLA-Manipulation"
    if (
        not os.path.ismount(mount)
        or root.resolve() != root
        or not (root / "README.txt").is_file()
    ):
        raise RuntimeError("请先挂载 Drive 并核对 VLA-Manipulation 目录")
    return root


def publish(path: Path, data: bytes) -> None:
    """写临时文件并回读，拒绝覆盖异内容的归档。"""
    path.parent.mkdir(exist_ok=True, parents=True)
    if path.exists():
        if path.read_bytes() != data:
            raise ValueError(f"归档冲突 {path.name}")
        return
    tmp = path.with_suffix("." + uuid4().hex + ".part")
    with tmp.open("xb") as out:
        out.write(data)
        out.flush()
        os.fsync(out.fileno())
    if tmp.read_bytes() != data:
        raise OSError(f"回读失败 {path.name}")
    if path.exists():
        raise FileExistsError(path)
    tmp.rename(path)


def pack(folder: Path) -> bytes:
    """只打包已知文件，避免混入环境和账号设置。"""
    stream = io.BytesIO()
    sums = {}
    with ZipFile(stream, "w", compression=ZIP_DEFLATED, compresslevel=2) as z:
        for name in sorted(FILES):
            data = (folder / name).read_bytes()
            sums[name] = sha256(data).hexdigest()
            z.writestr(name, data)
        z.writestr("manifest.json", canonical(sums))
    return stream.getvalue()


def unpack(data: bytes, key: str, signature: str) -> dict:
    """复核全部文件、终止、视频摘要及清单归属后返回汇总。"""
    try:
        with ZipFile(io.BytesIO(data)) as z:
            if sorted(z.namelist()) != sorted(FILES | {"manifest.json"}):
                raise ValueError("归档文件列表不完整")
            blobs = {n: z.read(n) for n in FILES}
            if json.loads(z.read("manifest.json")) != {
                n: sha256(b).hexdigest() for n, b in blobs.items()
            }:
                raise ValueError("SHA-256 不一致")
    except BadZipFile as exc:
        raise ValueError("无效归档") from exc
    row = json.loads(blobs["result.json"])
    steps = [json.loads(line) for line in blobs["steps.jsonl"].splitlines()]
    if (
        row["key"] != key
        or row["signature"] != signature
        or json.loads(blobs["config.json"]) != row["config"]
        or row["video_sha256"] != sha256(blobs["episode.mp4"]).hexdigest()
        or not steps
        or row["frames"] != len(steps) + 1
        or [r["step"] for r in steps] != list(range(1, row["steps"] + 1))
        or row["reason"] not in ("success", "timeout", "terminated")
        or any(r["reason"] or r["success"] for r in steps[:-1])
        or steps[-1]["reason"] != row["reason"]
        or steps[-1]["success"] != row["success"]
        or row["success"] != (row["reason"] == "success")
    ):
        raise ValueError("样本、清单或结束标志不一致")
    return row
