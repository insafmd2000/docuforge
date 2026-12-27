"""Scene prompt sheet generator for AI video generation.

The hard part of AI documentary production is consistency: the same
character must look identical in scene 3 and scene 83. docuforge keeps a
fixed written descriptor per character and repeats it verbatim in every
prompt that features them, plus a rotating cinematic camera move so no
two consecutive scenes feel static.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field

CAMERA_MOVES = [
    "slow push-in toward the subject",
    "tracking shot moving left to right",
    "crane shot rising to reveal the landscape",
    "handheld close-up with shallow depth of field",
    "slow orbit around the subject",
    "low-angle dolly forward",
    "aerial pull-back revealing scale",
    "over-the-shoulder shot following the subject",
]

DEFAULT_NEGATIVE = (
    "no text, no watermark, no modern objects, no extra fingers, "
    "no distorted faces, no cartoon style"
)

DEFAULT_STYLE = "cinematic, hyperrealistic textures, movie-like camera angle, natural light"


@dataclass
class Character:
    name: str
    descriptor: str  # repeated verbatim in every prompt


@dataclass
class Scene:
    index: int
    narration: str
    characters: list[str] = field(default_factory=list)
    setting: str = ""
    seconds: float = 8.0


def load_characters(data: dict) -> dict[str, Character]:
    """Load characters from a ``{name: descriptor}`` mapping."""
    return {name: Character(name, desc) for name, desc in data.items()}


def detect_characters(text: str, characters: dict[str, Character]) -> list[str]:
    lowered = text.lower()
    return [name for name in characters if name.lower() in lowered]


def build_prompt(scene: Scene, characters: dict[str, Character],
                 style: str = DEFAULT_STYLE, negative: str = DEFAULT_NEGATIVE) -> str:
    camera = CAMERA_MOVES[(scene.index - 1) % len(CAMERA_MOVES)]
    parts: list[str] = []
    for name in scene.characters:
        char = characters.get(name)
        if char:
            parts.append(f"{char.name} ({char.descriptor})")
    if scene.setting:
        parts.append(scene.setting)
    parts.append(scene.narration)
    parts.append(f"camera: {camera}, motion inside the frame, no static shot")
    parts.append(style)
    parts.append(f"duration {scene.seconds:g} seconds, 16:9")
    prompt = ". ".join(p.rstrip(".") for p in parts) + "."
    return f"{prompt}\nNegative: {negative}"


def scenes_from_blocks(blocks: list[str], characters: dict[str, Character],
                       seconds_per_scene: float = 8.0) -> list[Scene]:
    return [
        Scene(index=i, narration=block,
              characters=detect_characters(block, characters),
              seconds=seconds_per_scene)
        for i, block in enumerate(blocks, start=1)
    ]


def prompt_sheet(scenes: list[Scene], characters: dict[str, Character],
                 title: str = "Scene Prompts") -> str:
    lines = [f"# {title}", "",
             f"{len(scenes)} scenes. Character descriptors are repeated verbatim "
             "in every prompt to keep faces consistent across generations.", ""]
    if characters:
        lines += ["## Characters", ""]
        for char in characters.values():
            lines.append(f"- **{char.name}**: {char.descriptor}")
        lines.append("")
    lines += ["## Scenes", ""]
    for scene in scenes:
        lines += [f"### Scene {scene.index:02d} ({scene.seconds:g}s)", "",
                  f"> {scene.narration}", "",
                  "```", build_prompt(scene, characters), "```", ""]
    return "\n".join(lines)


def load_characters_file(path: str) -> dict[str, Character]:
    with open(path, encoding="utf-8") as fh:
        return load_characters(json.load(fh))
