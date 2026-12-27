"""Publish pack generator: title, description, chapters, tags."""
from __future__ import annotations

from .timing import format_timestamp, plan_timings


def chapters_from_blocks(blocks: list[str], titles: list[str] | None = None,
                         wpm: float = 140.0, gap: float = 0.4) -> list[tuple[str, str]]:
    """Build (timestamp, title) chapter entries from script blocks."""
    timings = plan_timings(blocks, wpm=wpm, gap=gap)
    chapters = []
    for i, timing in enumerate(timings):
        if titles and i < len(titles):
            title = titles[i]
        else:
            words = timing.text.split()
            title = " ".join(words[:6]) + ("..." if len(words) > 6 else "")
        chapters.append((format_timestamp(timing.start), title))
    if chapters and chapters[0][0] not in ("00:00", "0:00"):
        chapters[0] = ("00:00", chapters[0][1])
    return chapters


def publish_pack(title: str, blocks: list[str], description: str = "",
                 tags: list[str] | None = None, wpm: float = 140.0) -> str:
    chapters = chapters_from_blocks(blocks, wpm=wpm)
    lines = [f"# Publish Pack: {title}", "", "## Title", "", title, "",
             "## Description", "",
             description or "(Write 2-3 lines: the hook, what the viewer learns, "
                            "and a question that invites comments.)", "",
             "## Chapters", ""]
    lines += [f"{ts} {name}" for ts, name in chapters]
    lines += ["", "## Tags", "", ", ".join(tags or []), "",
              "## Upload checklist", "",
              "- [ ] Thumbnail: 2-4 huge words, one face, high contrast",
              "- [ ] AI-generated content disclosure ticked",
              "- [ ] Subtitles (SRT) uploaded",
              "- [ ] End screen + pinned comment with a question",
              "- [ ] Shorts teaser scheduled with related-video link", ""]
    return "\n".join(lines)
