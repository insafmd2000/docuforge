"""Narration timing estimation from script text."""
from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass
class BlockTiming:
    index: int
    text: str
    words: int
    start: float
    end: float

    @property
    def duration(self) -> float:
        return self.end - self.start


def parse_blocks(text: str) -> list[str]:
    """Split a script into narration blocks.

    Blocks are separated by blank lines. Leading numbering such as
    ``1.``, ``[1]`` or ``Block 1:`` is stripped so scripts written for
    chunk-by-chunk TTS generation work unchanged.
    """
    blocks: list[str] = []
    for chunk in re.split(r"\n\s*\n", text.strip()):
        cleaned = " ".join(line.strip() for line in chunk.splitlines() if line.strip())
        cleaned = re.sub(r"^(?:block\s*)?\[?\d+\]?\s*[.):\-]\s*", "", cleaned, flags=re.I)
        if cleaned:
            blocks.append(cleaned)
    return blocks


def count_words(text: str) -> int:
    return len(re.findall(r"\S+", text))


def estimate_seconds(words: int, wpm: float = 140.0) -> float:
    if wpm <= 0:
        raise ValueError("wpm must be positive")
    return words / wpm * 60.0


def plan_timings(blocks: list[str], wpm: float = 140.0, gap: float = 0.4) -> list[BlockTiming]:
    """Estimate start/end time of every block at a given speaking pace."""
    timings: list[BlockTiming] = []
    cursor = 0.0
    for i, block in enumerate(blocks, start=1):
        words = count_words(block)
        duration = estimate_seconds(words, wpm)
        timings.append(BlockTiming(i, block, words, cursor, cursor + duration))
        cursor += duration + gap
    return timings


def format_timestamp(seconds: float) -> str:
    """Format seconds as HH:MM:SS (for chapters) or MM:SS under an hour."""
    total = int(round(seconds))
    h, rem = divmod(total, 3600)
    m, s = divmod(rem, 60)
    if h:
        return f"{h:02d}:{m:02d}:{s:02d}"
    return f"{m:02d}:{s:02d}"
