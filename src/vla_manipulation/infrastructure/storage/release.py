"""只安装复核附件的指定成员，绝不扫描课程交付目录或写入论文。"""

import json
import re
from hashlib import file_digest, sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import urlopen
from zipfile import ZIP_DEFLATED, ZipFile

from src.vla_manipulation.infrastructure.storage.study_store import canonical, publish

NAME = "vla-reproduction-v1.zip"
URL = f"https://github.com/NayukiChiba/VLA-Manipulation/releases/download/reproduction-v1/{NAME}"
CHARTS = ("training", "benchmark", "success", "ablation", "latency", "frequency")
PAIRS = ("frames_standard", "frames_paraphrase", "frames_lighting")
MOVIES = ("baseline_failure", "improved_success", "long_horizon")
TABLES = (
    "figures.json",
    "media.json",
    "episodes.csv",
    "baseline.jsonl",
    "paired.jsonl",
    "benchmark.json",
    "controlled.json",
    "history.json",
    "validation.json",
    "curve.json",
)
REQUIRED = {
    "model/manifest.json",
    "model/policy.json",
    "evaluation.md",
    "SOURCES.md",
    *("figures/" + s + ".png" for s in (*CHARTS, *PAIRS)),
    *("videos/" + s + ".mp4" for s in MOVIES),
    *("records/" + s for s in TABLES),
}
OPTIONAL = {"figures/frames_regression.png"}
INDEX = "checksums.json"


def _members(names: set[str]) -> None:
    weights = {
        n
        for n in names
        if re.fullmatch(r"model/act_[0-9]{5}_[a-f0-9]{12}\.safetensors", n)
    }
    if len(weights) != 1 or REQUIRED - names or names - REQUIRED - OPTIONAL - weights:
        raise ValueError("公开附件缺文件或包含未登记内容")


def verify_files(root: Path) -> dict:
    """核对独立目录中清单声明的所有文件，不跟随符号链接。"""
    records = json.loads((root / INDEX).read_bytes())
    _members(set(records))
    for name, digest in records.items():
        file = root / name
        if file.resolve() != file or not file.is_file():
            raise ValueError(f"文件路径不符 {name}")
        with file.open("rb") as stream:
            if file_digest(stream, "sha256").hexdigest() != digest:
                raise ValueError(f"摘要不符 {name}")
    return records


def package(files: dict[str, Path], folder: Path) -> Path:
    """从明确指定的文件生成复核 ZIP，不打包课程论文。"""
    _members(set(files))
    folder.mkdir(parents=True, exist_ok=True)
    archive = folder / NAME
    checks = {}
    with TemporaryDirectory(dir=folder) as tmp:
        part = Path(tmp) / NAME
        with ZipFile(part, "x", compression=ZIP_DEFLATED, compresslevel=3) as z:
            for name, file in sorted(files.items()):
                if file.resolve() != file:
                    raise ValueError(f"来源为链接 {name}")
                data = file.read_bytes()
                checks[name] = sha256(data).hexdigest()
                z.writestr(name, data)
            z.writestr(INDEX, canonical(checks))
        if archive.exists():
            raise FileExistsError("已存在复核附件，请使用空目录")
        part.rename(archive)
    with archive.open("rb") as stream:
        digest = file_digest(stream, "sha256").hexdigest()
    publish(folder / (NAME + ".sha256"), f"{digest}  {NAME}\n".encode())
    return archive


def install(archive: Path, root: Path) -> dict:
    """核对整个压缩包、成员范围、大小与校验清单后逐项安装。"""
    expected = archive.with_name(archive.name + ".sha256").read_text().split()
    with archive.open("rb") as f:
        if expected != [file_digest(f, "sha256").hexdigest(), NAME]:
            raise ValueError("附件 SHA-256 校验失败")
    with ZipFile(archive) as z:
        names = z.namelist()
        if (
            len(names) != len(set(names))
            or INDEX not in names
            or sum(x.file_size for x in z.infolist()) > 2**30
        ):
            raise ValueError("复核包成员重复、超限或缺少摘要")
        _members(set(names) - {INDEX})
        checks = json.loads(z.read(INDEX))
        if set(checks) != set(names) - {INDEX}:
            raise ValueError("摘要清单范围不一致")
        for name in names:
            file = root / name
            if file.resolve() != file:
                raise ValueError("复核目录禁止符号链接")
            blob = z.read(name)
            if name != INDEX and sha256(blob).hexdigest() != checks[name]:
                raise ValueError(f"成员摘要不符 {name}")
            if file.exists() and file.read_bytes() != blob:
                raise ValueError(f"保留本地冲突文件 {name}")
        for name in sorted(checks):
            publish(root / name, z.read(name))
        publish(root / INDEX, z.read(INDEX))
    return verify_files(root)


def download(root: Path, archive: Path | None) -> dict:
    """按发布链接下载，或核对带同名摘要的本地附件。"""
    if archive:
        return install(archive, root)
    if (root / INDEX).exists():
        return verify_files(root)
    with TemporaryDirectory() as tmp:
        for suffix in (".sha256", ""):
            with (
                urlopen(URL + suffix, timeout=90) as response,
                (Path(tmp) / (NAME + suffix)).open("xb") as out,
            ):
                while block := response.read(2**20):
                    out.write(block)
                    if out.tell() > 2**30:
                        raise ValueError("下载文件超过容量限制")
        return install(Path(tmp) / NAME, root)
