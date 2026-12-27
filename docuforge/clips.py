"""Clip inventory and freeze-frame checking via ffprobe/ffmpeg."""
from __future__ import annotations

import json
import re
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

VIDEO_EXTENSIONS = {".mp4", ".mov", ".mkv", ".webm", ".avi", ".m4v"}


@dataclass
class ClipInfo:
    path: str
    duration: float | None = None
    width: int | None = None
    height: int | None = None
    fps: float | None = None
    freezes: list[tuple[float, float]] | None = None  # (start, end) seconds
    error: str | None = None

    @property
    def resolution(self) -> str:
        return f"{self.width}x{self.height}" if self.width else "unknown"


def find_clips(folder: str | Path) -> list[Path]:
    folder = Path(folder)
    if folder.is_file():
        return [folder]
    return sorted(p for p in folder.rglob("*") if p.suffix.lower() in VIDEO_EXTENSIONS)


def _run(cmd: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, text=True, timeout=600)


def probe(path: str | Path) -> ClipInfo:
    """Read duration/resolution/fps with ffprobe."""
    info = ClipInfo(path=str(path))
    if not shutil.which("ffprobe"):
        info.error = "ffprobe not found - install ffmpeg"
        return info
    result = _run([
        "ffprobe", "-v", "quiet", "-print_format", "json",
        "-show_format", "-show_streams", str(path),
    ])
    if result.returncode != 0:
        info.error = "ffprobe failed"
        return info
    data = json.loads(result.stdout or "{}")
    fmt = data.get("format", {})
    if fmt.get("duration"):
        info.duration = float(fmt["duration"])
    for stream in data.get("streams", []):
        if stream.get("codec_type") == "video":
            info.width = stream.get("width")
            info.height = stream.get("height")
            rate = stream.get("avg_frame_rate", "0/1")
            try:
                num, den = rate.split("/")
                info.fps = round(float(num) / float(den), 3) if float(den) else None
            except (ValueError, ZeroDivisionError):
                info.fps = None
            break
    return info


_FREEZE_START = re.compile(r"freeze_start:\s*([\d.]+)")
_FREEZE_END = re.compile(r"freeze_end:\s*([\d.]+)")


def parse_freeze_log(stderr: str) -> list[tuple[float, float]]:
    """Parse ffmpeg freezedetect output into (start, end) pairs."""
    starts = [float(x) for x in _FREEZE_START.findall(stderr)]
    ends = [float(x) for x in _FREEZE_END.findall(stderr)]
    pairs = []
    for i, start in enumerate(starts):
        end = ends[i] if i < len(ends) else start
        pairs.append((start, end))
    return pairs


def detect_freezes(path: str | Path, min_seconds: float = 1.0,
                   noise_db: float = -60.0) -> list[tuple[float, float]]:
    """Detect frozen segments of at least ``min_seconds`` using ffmpeg."""
    if not shutil.which("ffmpeg"):
        raise RuntimeError("ffmpeg not found - install ffmpeg")
    result = _run([
        "ffmpeg", "-i", str(path),
        "-vf", f"freezedetect=n={noise_db}dB:d={min_seconds}",
        "-map", "0:v:0", "-f", "null", "-",
    ])
    freezes = parse_freeze_log(result.stderr)
    # A clip frozen until its final frame never emits freeze_end;
    # close such a segment at the clip duration instead.
    if freezes and freezes[-1][0] == freezes[-1][1]:
        duration = probe(path).duration
        if duration:
            freezes[-1] = (freezes[-1][0], duration)
    return freezes


def check_folder(folder: str | Path, freeze: bool = True,
                 min_freeze: float = 1.0) -> list[ClipInfo]:
    infos = []
    for clip in find_clips(folder):
        info = probe(clip)
        if freeze and not info.error:
            try:
                info.freezes = detect_freezes(clip, min_seconds=min_freeze)
            except RuntimeError as exc:
                info.error = str(exc)
        infos.append(info)
    return infos


def inventory_report(infos: list[ClipInfo]) -> str:
    lines = [f"{'clip':<40} {'duration':>9} {'resolution':>11} {'fps':>7}  freezes"]
    total = 0.0
    for info in infos:
        name = Path(info.path).name
        if info.error:
            lines.append(f"{name:<40} ERROR: {info.error}")
            continue
        total += info.duration or 0
        freeze_txt = "-"
        if info.freezes:
            freeze_txt = ", ".join(f"{s:.1f}-{e:.1f}s" for s, e in info.freezes)
        elif info.freezes is not None:
            freeze_txt = "none"
        lines.append(
            f"{name:<40} {(info.duration or 0):>8.2f}s {info.resolution:>11} "
            f"{(info.fps or 0):>7}  {freeze_txt}"
        )
    lines.append(f"\n{len(infos)} clips, total {total:.1f}s")
    frozen = [i for i in infos if i.freezes]
    if frozen:
        lines.append(f"WARNING: {len(frozen)} clip(s) contain freeze frames")
    return "\n".join(lines)
