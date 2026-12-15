"""从已校验的视频解码取帧。所有字幕使用原始任务和仿真时间。"""

from contextlib import closing
from hashlib import file_digest
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import imageio_ffmpeg as ffmpeg
from PIL import Image, ImageDraw, ImageFont

from src.vla_manipulation.domain.reporting.media import frame_indices
from src.vla_manipulation.infrastructure.reporting.typography import (
    chinese_font,
    condition_label,
    group_label,
    label,
)

INK = "#142C3E"
MUTED = "#42596A"
PAPER = "#FFFFFF"


def _font(size, bold=False, *, chinese=False):
    from matplotlib import get_data_path

    if chinese and (face := chinese_font(bold)):
        return ImageFont.truetype(face.fname, size, index=getattr(face, "index", 0))
    name = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    return ImageFont.truetype(str(Path(get_data_path()) / "fonts/ttf" / name), size)


def _line(draw, at, text, size, width, color=INK, bold=False):
    while size >= 17:
        font = _font(size, bold, chinese=not text.isascii())
        if draw.textlength(text, font=font) <= width:
            draw.text(at, text, font=font, fill=color, anchor="lt")
            return
        size -= 1
    raise ValueError("字幕超宽，请检查原始指令")


def digest(path: Path) -> str:
    """计算素材的二进制摘要。"""
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def _label(row):
    case = row["config"]["case"]
    suite = case["suite"].upper()
    task = case["task_id"]
    condition = case["condition"]
    seed = case["seed"]
    initial = case["initial_state"]
    return label(
        f"{suite}    /    任务 {task}    /    {condition_label(condition)}    /    种子 {seed}    /    初态 {initial}",
        f"{suite}    /    TASK {task}    /    {condition.upper()}    /    SEED {seed}    /    INIT {initial}",
    )


def _instruction(row):
    return row.get("language", {}).get("input", row["task"])


def _caption(row):
    case = row["config"]["case"]
    outcome = "SUCCESS" if row["success"] else row["reason"].upper()
    result = {"SUCCESS": "成功", "TIMEOUT": "超时", "TERMINATED": "提前结束"}
    name = case["group"]
    group = group_label(name, "SmolVLA" if name == "smolvla" else name.upper())
    return f"{group}    /    {label(result.get(outcome, outcome), outcome)}"


def _frames(root, row):
    with TemporaryDirectory() as folder:
        source = Path(folder) / "episode.mp4"
        with ZipFile(root / (row["key"] + ".zip")) as z:
            source.write_bytes(z.read("episode.mp4"))
        if digest(source) != row["video_sha256"]:
            raise ValueError("原始视频摘要不匹配")
        fps = row["config"]["evaluation"]["control_hz"]
        with closing(
            ffmpeg.read_frames(str(source), input_params=["-threads", "1"])
        ) as reader:
            meta = next(reader)
            if meta["fps"] != fps or meta["size"] != (512, 256):
                raise ValueError("源视频画幅或帧率不符")
            n = 0
            for n, data in enumerate(reader, 1):
                yield n - 1, (n - 1) / fps, Image.frombytes("RGB", meta["size"], data)
            if n != row["frames"]:
                raise ValueError("解码帧数不符")


def _summary(row):
    return {
        "key": row["key"],
        "input": _instruction(row),
        "steps": row["steps"],
        "reason": row["reason"],
        "source_sha256": row["video_sha256"],
    }


def stills(root: Path, rows: list[dict], path: Path) -> dict:
    """按时序显示两行外部视角。只有一个回合时第二行改为腕部视角。

    Args:
        root: 清单所在目录。
        rows: 一个回合或已配对的两个回合。
        path: 输出 PNG。
    """
    if (
        len(rows) not in (1, 2)
        or len({_label(r) for r in rows}) != 1
        or len({_instruction(r) for r in rows}) != 1
    ):
        raise ValueError("图像必须来自同条件匹配回合")
    page = Image.new("RGB", (1920, 1280), PAPER)
    draw = ImageDraw.Draw(page)
    _line(draw, (50, 25), _label(rows[0]), 31, 1800)
    _line(draw, (50, 79), _instruction(rows[0]), 36, 1820)
    sources = []
    for i in range(2):
        row = rows[min(i, len(rows) - 1)]
        wrist = len(rows) == 1 and i == 1
        top = 154 + i * 558
        panel = "(a)" if i == 0 else "(b)"
        camera = "WRIST" if wrist else "EXTERNAL"
        _line(
            draw,
            (50, top),
            f"{panel}  {_caption(row)}    /    {label('腕部视角' if wrist else '外部视角', camera)}",
            32,
            830,
        )
        _line(draw, (890, top), row["key"], 26, 980, MUTED)
        ids = frame_indices(row["steps"])
        for number, time, image in _frames(root, row):
            if number not in ids:
                continue
            left = 50 + 460 * ids.index(number)
            crop = image.crop((256, 0, 512, 256) if wrist else (0, 0, 256, 256))
            page.paste(
                crop.resize((440, 440), Image.Resampling.LANCZOS), (left, top + 46)
            )
            _line(
                draw,
                (left + 50, top + 499),
                label(
                    f"{time:.2f} 秒     /     第 {number} 步",
                    f"{time:.2f} s     /     step {number}",
                ),
                30,
                390,
                MUTED,
            )
        sources.append({**_summary(row), "frames": ids, "view": camera})
    page.save(path)
    return {"file": path.name, "sha256": digest(path), "sources": sources}


def movie(root: Path, row: dict, path: Path) -> dict:
    """全帧重编码双视角 H.264，解码并检查视频时长。

    Args:
        root: 来源目录。
        row: 已复核的回合摘要。
        path: 输出 MP4。
    """
    fps = row["config"]["evaluation"]["control_hz"]
    if row["frames"] / fps > 30:
        raise ValueError("视频超过 30 秒")
    base = Image.new("RGB", (1280, 800), INK)
    draw = ImageDraw.Draw(base)
    _line(draw, (28, 15), _label(row), 22, 1224, "#83DCCD", True)
    _line(draw, (28, 59), _instruction(row), 31, 1224, "white", True)
    _line(draw, (28, 753), _caption(row), 24, 690, "white", True)
    _line(draw, (706, 753), label("仿真时间", "SIMULATION"), 20, 202, "#83DCCD", True)
    clock = _font(27, True)
    with closing(
        ffmpeg.write_frames(
            str(path),
            base.size,
            fps=fps,
            codec="libx264",
            pix_fmt_out="yuv420p",
            quality=7,
            output_params=["-threads", "1", "-movflags", "+faststart"],
        )
    ) as writer:
        next(writer)
        for _, time, raw in _frames(root, row):
            image = base.copy()
            image.paste(raw.resize((1280, 640), Image.Resampling.BILINEAR), (0, 96))
            ImageDraw.Draw(image).text(
                (1250, 751),
                f"t = {time:05.2f} s",
                font=clock,
                anchor="rt",
                fill="white",
            )
            writer.send(image.tobytes())
    with closing(
        ffmpeg.read_frames(str(path), input_params=["-threads", "1"])
    ) as reader:
        meta = next(reader)
        count = sum(1 for _ in reader)
    if (
        meta["codec"] != "h264"
        or meta["size"] != base.size
        or meta["fps"] != fps
        or count != row["frames"]
        or meta["duration"] > 30
    ):
        raise ValueError("输出视频未通过 H.264、帧数或时长检查")
    return {
        "file": path.name,
        "sha256": digest(path),
        "source": _summary(row),
        "frames": count,
        "fps": fps,
        "seconds": count / fps,
        "codec": meta["codec"],
    }
