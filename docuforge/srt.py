"""Generate SRT subtitles from script blocks."""
from __future__ import annotations

from .timing import BlockTiming, plan_timings


def _srt_time(seconds: float) -> str:
    ms_total = int(round(seconds * 1000))
    h, rem = divmod(ms_total, 3_600_000)
    m, rem = divmod(rem, 60_000)
    s, ms = divmod(rem, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def wrap_text(text: str, width: int = 42) -> list[str]:
    """Wrap a caption into lines of at most ``width`` characters."""
    lines: list[str] = []
    current = ""
    for word in text.split():
        candidate = f"{current} {word}".strip()
        if len(candidate) <= width or not current:
            current = candidate
        else:
            lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def split_cues(timing: BlockTiming, max_seconds: float = 7.0, max_chars: int = 84) -> list[tuple[float, float, str]]:
    """Split a long block into readable cues, timed proportionally by words."""
    words = timing.text.split()
    if not words:
        return []
    # Decide how many cues we need from both duration and length.
    by_time = max(1, int(timing.duration // max_seconds) + (1 if timing.duration % max_seconds else 0))
    by_chars = max(1, (len(timing.text) + max_chars - 1) // max_chars)
    n = max(by_time, by_chars)
    per = (len(words) + n - 1) // n
    cues = []
    for i in range(n):
        chunk = words[i * per:(i + 1) * per]
        if not chunk:
            break
        start = timing.start + timing.duration * (i * per) / len(words)
        end = timing.start + timing.duration * min(len(words), (i + 1) * per) / len(words)
        cues.append((start, end, " ".join(chunk)))
    return cues


def blocks_to_srt(blocks: list[str], wpm: float = 140.0, gap: float = 0.4) -> str:
    """Return a complete SRT document for the given script blocks."""
    out: list[str] = []
    cue_no = 1
    for timing in plan_timings(blocks, wpm=wpm, gap=gap):
        for start, end, text in split_cues(timing):
            out.append(str(cue_no))
            out.append(f"{_srt_time(start)} --> {_srt_time(end)}")
            out.extend(wrap_text(text))
            out.append("")
            cue_no += 1
    return "\n".join(out).rstrip() + "\n"
