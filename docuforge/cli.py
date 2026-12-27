"""docuforge command-line interface."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import __version__
from .clips import check_folder, inventory_report
from .prompts import load_characters_file, prompt_sheet, scenes_from_blocks
from .publish import publish_pack
from .srt import blocks_to_srt
from .timing import format_timestamp, parse_blocks, plan_timings


def _read_blocks(path: str) -> list[str]:
    return parse_blocks(Path(path).read_text(encoding="utf-8"))


def _write(text: str, output: str | None) -> None:
    if output:
        Path(output).write_text(text, encoding="utf-8")
        print(f"Wrote {output}")
    else:
        sys.stdout.write(text)


def cmd_timing(args) -> int:
    blocks = _read_blocks(args.script)
    timings = plan_timings(blocks, wpm=args.wpm, gap=args.gap)
    total_words = sum(t.words for t in timings)
    for t in timings:
        print(f"Block {t.index:>3}  {format_timestamp(t.start)}-{format_timestamp(t.end)}"
              f"  {t.words:>4} words  {t.duration:5.1f}s")
    total = timings[-1].end if timings else 0
    print(f"\n{len(blocks)} blocks, {total_words} words, "
          f"estimated {format_timestamp(total)} at {args.wpm:g} wpm")
    return 0


def cmd_srt(args) -> int:
    blocks = _read_blocks(args.script)
    _write(blocks_to_srt(blocks, wpm=args.wpm, gap=args.gap), args.output)
    return 0


def cmd_prompts(args) -> int:
    blocks = _read_blocks(args.script)
    characters = load_characters_file(args.characters) if args.characters else {}
    scenes = scenes_from_blocks(blocks, characters, seconds_per_scene=args.seconds)
    _write(prompt_sheet(scenes, characters, title=args.title), args.output)
    return 0


def cmd_check_clips(args) -> int:
    infos = check_folder(args.folder, freeze=not args.no_freeze,
                         min_freeze=args.min_freeze)
    if not infos:
        print(f"No video clips found in {args.folder}")
        return 1
    print(inventory_report(infos))
    return 1 if any(i.freezes for i in infos) else 0


def cmd_publish(args) -> int:
    blocks = _read_blocks(args.script)
    tags = [t.strip() for t in args.tags.split(",")] if args.tags else []
    _write(publish_pack(args.title, blocks, description=args.description,
                        tags=tags, wpm=args.wpm), args.output)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="docuforge",
        description="Toolkit for AI documentary creators: timing, subtitles, "
                    "scene prompts, clip checks and publish packs.")
    parser.add_argument("--version", action="version", version=f"docuforge {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("timing", help="estimate narration duration per script block")
    p.add_argument("script")
    p.add_argument("--wpm", type=float, default=140)
    p.add_argument("--gap", type=float, default=0.4)
    p.set_defaults(func=cmd_timing)

    p = sub.add_parser("srt", help="generate SRT subtitles from a script")
    p.add_argument("script")
    p.add_argument("-o", "--output")
    p.add_argument("--wpm", type=float, default=140)
    p.add_argument("--gap", type=float, default=0.4)
    p.set_defaults(func=cmd_srt)

    p = sub.add_parser("prompts", help="generate a scene prompt sheet")
    p.add_argument("script")
    p.add_argument("--characters", help="JSON file: {name: fixed descriptor}")
    p.add_argument("--seconds", type=float, default=8)
    p.add_argument("--title", default="Scene Prompts")
    p.add_argument("-o", "--output")
    p.set_defaults(func=cmd_prompts)

    p = sub.add_parser("check-clips", help="inventory clips and detect freeze frames")
    p.add_argument("folder")
    p.add_argument("--no-freeze", action="store_true", help="skip freeze detection")
    p.add_argument("--min-freeze", type=float, default=1.0)
    p.set_defaults(func=cmd_check_clips)

    p = sub.add_parser("publish", help="generate a publish pack (chapters/tags/checklist)")
    p.add_argument("script")
    p.add_argument("--title", required=True)
    p.add_argument("--description", default="")
    p.add_argument("--tags", default="")
    p.add_argument("--wpm", type=float, default=140)
    p.add_argument("-o", "--output")
    p.set_defaults(func=cmd_publish)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
