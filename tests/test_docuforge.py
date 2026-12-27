"""Tests for docuforge. Run with: pytest"""
import shutil
import subprocess

import pytest

from docuforge.clips import parse_freeze_log, probe
from docuforge.prompts import build_prompt, load_characters, prompt_sheet, scenes_from_blocks
from docuforge.publish import chapters_from_blocks, publish_pack
from docuforge.srt import blocks_to_srt, wrap_text
from docuforge.timing import count_words, estimate_seconds, parse_blocks, plan_timings

SCRIPT = """1. The city had ten thousand students once.

2. When the traveller arrived, only seventy remained in the ruins.

Block 3: This is what happened in between.
"""


def test_parse_blocks_strips_numbering():
    blocks = parse_blocks(SCRIPT)
    assert len(blocks) == 3
    assert blocks[0].startswith("The city")
    assert blocks[2].startswith("This is")


def test_timing_estimate():
    assert estimate_seconds(140, wpm=140) == pytest.approx(60.0)
    timings = plan_timings(["one two three four"] * 2, wpm=120, gap=0.5)
    assert timings[0].start == 0
    assert timings[1].start == pytest.approx(timings[0].end + 0.5)
    with pytest.raises(ValueError):
        estimate_seconds(10, wpm=0)


def test_count_words():
    assert count_words("  hello   brave new world ") == 4


def test_srt_format_and_cues():
    srt = blocks_to_srt(parse_blocks(SCRIPT), wpm=140)
    assert "00:00:00,000 -->" in srt
    assert "ten thousand students" in srt
    # cue numbers are sequential starting at 1
    numbers = [int(line) for line in srt.splitlines() if line.isdigit()]
    assert numbers == list(range(1, len(numbers) + 1))


def test_wrap_text():
    lines = wrap_text("word " * 30, width=20)
    assert all(len(line) <= 20 for line in lines)


def test_prompt_repeats_descriptor_verbatim():
    chars = load_characters({"Ashoka": "tall emperor, saffron robe, calm face"})
    scenes = scenes_from_blocks(["Ashoka enters the city.", "The gates close."], chars)
    sheet = prompt_sheet(scenes, chars)
    assert "tall emperor, saffron robe, calm face" in sheet
    prompt = build_prompt(scenes[0], chars)
    assert "camera:" in prompt and "Negative:" in prompt


def test_camera_moves_rotate():
    chars = {}
    scenes = scenes_from_blocks(["a", "b", "c"], chars)
    prompts = [build_prompt(s, chars) for s in scenes]
    assert len(set(prompts)) == 3


def test_publish_pack_chapters():
    blocks = parse_blocks(SCRIPT)
    chapters = chapters_from_blocks(blocks)
    assert chapters[0][0] == "00:00"
    pack = publish_pack("The Last Day", blocks, tags=["history", "documentary"])
    assert "## Chapters" in pack and "history, documentary" in pack
    assert "AI-generated content disclosure" in pack


def test_parse_freeze_log():
    log = "freeze_start: 1.5\nfreeze_end: 3.0\nfreeze_start: 5.0\nfreeze_end: 5.8\n"
    assert parse_freeze_log(log) == [(1.5, 3.0), (5.0, 5.8)]


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg not installed")
def test_probe_real_clip(tmp_path):
    clip = tmp_path / "test.mp4"
    subprocess.run(
        ["ffmpeg", "-y", "-f", "lavfi", "-i", "testsrc=duration=2:size=320x240:rate=24",
         "-c:v", "libx264", "-pix_fmt", "yuv420p", str(clip)],
        capture_output=True, check=True)
    info = probe(clip)
    assert info.error is None
    assert info.width == 320 and info.height == 240
    assert info.duration == pytest.approx(2.0, abs=0.2)
