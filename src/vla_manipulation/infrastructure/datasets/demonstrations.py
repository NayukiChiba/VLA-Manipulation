"""从锁定的 LeRobot v3 表和分片视频中抽取对齐示范。"""

import json
from collections import defaultdict
from hashlib import sha256
from pathlib import Path

import av
import numpy as np
import pyarrow.parquet as pq
from huggingface_hub import snapshot_download

from src.vla_manipulation.domain.learning.dataset import check_partition, split_demos
from src.vla_manipulation.domain.policy.observation import (
    ACTION_DIM,
    CAMERAS,
    RGB_SHAPE,
    STATE_DIM,
)
from src.vla_manipulation.infrastructure.storage.study_store import canonical, publish


def _download(settings, patterns):
    return Path(
        snapshot_download(
            settings["repo"],
            repo_type="dataset",
            revision=settings["revision"],
            allow_patterns=patterns,
            max_workers=2,
        )
    )


def _load_tables(root):
    info = json.loads((root / "meta/info.json").read_text())
    tasks = {
        r["task_index"]: r["__index_level_0__"]
        for r in pq.read_table(root / "meta/tasks.parquet").to_pylist()
    }
    eps = {
        r["episode_index"]: r for r in pq.read_table(root / "meta/episodes").to_pylist()
    }
    table = pq.read_table(root / "data", use_threads=False).sort_by("index")
    n = len(table)
    if (
        n != info["total_frames"]
        or len(eps) != info["total_episodes"]
        or not np.array_equal(table["index"].to_numpy(), np.arange(n))
    ):
        raise ValueError("帧表或轨迹表不完整")
    frame = table["frame_index"].to_numpy()
    ep_id = table["episode_index"].to_numpy()
    task = table["task_index"].to_numpy()
    assignments = {}
    cursor = 0
    for eid, row in sorted(eps.items()):
        lo, hi = row["dataset_from_index"], row["dataset_to_index"]
        if (
            lo != cursor
            or hi - lo != row["length"]
            or not np.all(ep_id[lo:hi] == eid)
            or not np.all(task[lo:hi] == task[lo])
            or not np.array_equal(frame[lo:hi], np.arange(hi - lo))
        ):
            raise ValueError(f"示范帧不连续或跨任务 {eid}")
        assignments[eid] = int(task[lo])
        cursor = hi
    if cursor != n:
        raise ValueError("仍有未分配帧")
    return info, tasks, eps, table, assignments


def _decode(file, requests, dest):
    # 每个视频分片只顺序读取一遍，同一轨迹的相机分别按自己的起点定位。
    pending = sorted(requests, reverse=True)
    writer = None
    with av.open(str(file)) as container:
        stream = container.streams.video[0]
        stream.thread_count = 1
        for i, frame in enumerate(container.decode(stream)):
            lo, hi, eid, cam = pending[-1]
            if i < lo:
                continue
            name = dest / f"{eid}_{cam}.npy"
            tmp = name.with_suffix(".part")
            if i == lo:
                writer = np.lib.format.open_memmap(
                    tmp, mode="w+", dtype=np.uint8, shape=(hi - lo, *RGB_SHAPE)
                )
            rgb = frame.to_ndarray(format="rgb24")
            if rgb.shape != RGB_SHAPE or not np.ptp(rgb):
                raise ValueError(f"相机无效 {eid} {cam} {i}")
            writer[i - lo] = rgb
            if i + 1 == hi:
                writer.flush()
                del writer
                tmp.replace(name)
                pending.pop()
                if not pending:
                    break
    if pending:
        raise ValueError(f"视频提前终止 {file.name}")


def prepare(settings: dict, output: Path) -> dict:
    """构建训练与验证的逐轨迹训练数组，统计量仅在训练集估计。

    Args:
        settings: 示范来源和划分配置。
        output: 示范数据根目录。
    """
    root = _download(settings, ["data/*", "meta/*"])
    info, tasks, episodes, table, assignments = _load_tables(root)
    groups = split_demos(tasks, assignments, settings)
    path = output / sha256(canonical(settings)).hexdigest()[:16]
    path.mkdir(exist_ok=True, parents=True)
    requests = defaultdict(list)
    training = []
    sizes = {}
    lengths = {}
    for suite, group in groups.items():
        sizes[suite] = {}
        for split in ("train", "validation"):
            total = 0
            for eid in group[split]:
                ep = episodes[eid]
                n = ep["length"]
                lengths[eid] = n
                total += n
                rows = table.slice(ep["dataset_from_index"], n)
                arrays = []
                for key, dim in (
                    ("observation.state", STATE_DIM),
                    ("action", ACTION_DIM),
                ):
                    arr = np.asarray(rows[key].to_pylist(), dtype=np.float32)
                    if arr.shape != (n, dim) or not np.isfinite(arr).all():
                        raise ValueError(f"状态或动作异常 {eid}")
                    arrays.append(arr)
                data = np.concatenate(arrays, axis=1)
                np.save(path / f"{eid}.npy", data)
                if split == "train":
                    training.append(data)
                for cam, key in enumerate(CAMERAS):
                    prefix = f"videos/{key}/"
                    file = info["video_path"].format(
                        video_key=key,
                        chunk_index=ep[prefix + "chunk_index"],
                        file_index=ep[prefix + "file_index"],
                    )
                    start = round(ep[prefix + "from_timestamp"] * info["fps"])
                    stop = round(ep[prefix + "to_timestamp"] * info["fps"])
                    if stop - start != n:
                        raise ValueError(f"视频时间戳与帧数不符 {eid}")
                    requests[file].append((start, stop, eid, cam))
            sizes[suite][split] = {"episodes": len(group[split]), "frames": total}
    matrix = np.concatenate(training).astype(np.float64)
    stats = {
        "mean": matrix.mean(0).tolist(),
        "std": matrix.std(0).clip(1e-6).tolist(),
        "min": matrix.min(0).tolist(),
        "max": matrix.max(0).tolist(),
    }
    manifest = {
        "settings": settings,
        "fps": info["fps"],
        "groups": groups,
        "sizes": sizes,
        "lengths": lengths,
        "stats": stats,
    }
    print(sizes, flush=True)
    _download(settings, list(requests))
    for file, spans in sorted(requests.items()):
        _decode(root / file, spans, path)
    data = canonical(manifest)
    publish(path / "manifest.json", data)
    return {
        "cache": path.name,
        "sha256": sha256(data).hexdigest(),
        "sizes": sizes,
        "fps": info["fps"],
        "video_files": len(requests),
    }


def verify_dataset(settings: dict, output: Path) -> dict:
    """对照当前数据配置复查清单分区与每份独立数组的长度。

    Args:
        settings: 锁定的数据设置。
        output: 示范数据根目录。
    """
    path = output / sha256(canonical(settings)).hexdigest()[:16]
    data = (path / "manifest.json").read_bytes()
    manifest = json.loads(data)
    if manifest["settings"] != settings or set(manifest["groups"]) != set(
        settings["instructions"]
    ):
        raise ValueError("配置与数据快照不一致")
    check_partition(manifest["groups"], manifest["lengths"])
    for eid, n in manifest["lengths"].items():
        for suffix, shape, dtype in (
            ("", (n, STATE_DIM + ACTION_DIM), np.float32),
            ("_0", (n, *RGB_SHAPE), np.uint8),
            ("_1", (n, *RGB_SHAPE), np.uint8),
        ):
            array = np.load(
                path / f"{eid}{suffix}.npy", mmap_mode="r", allow_pickle=False
            )
            if array.shape != shape or array.dtype != dtype:
                raise ValueError(f"示范数组损坏 {eid}{suffix}")
    return {
        "cache": path.name,
        "sha256": sha256(data).hexdigest(),
        "episodes": len(manifest["lengths"]),
        "frames": sum(manifest["lengths"].values()),
    }
