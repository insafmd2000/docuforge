# docuforge

<!-- Replace insafmd2000 with your GitHub username after publishing -->
![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![License: MIT](https://img.shields.io/badge/license-MIT-green)
![Tests](https://img.shields.io/badge/tests-pytest-brightgreen)

**A command-line toolkit for AI documentary creators** — the boring
production plumbing between writing a script and uploading the video.

I make Hindi history documentaries for YouTube with AI-generated scenes.
Every video meant redoing the same chores by hand: estimating narration
length, writing subtitles, keeping character faces consistent across
100 scene prompts, checking generated clips for freeze frames, and
building the upload pack. docuforge automates those five chores.

## Features

| Command | What it does |
|---|---|
| `docuforge timing` | Estimate narration duration per script block at your speaking pace (words/minute) |
| `docuforge srt` | Generate SRT subtitles from script blocks, split into readable cues |
| `docuforge prompts` | Scene prompt sheet with fixed character descriptors repeated verbatim (face consistency) and rotating cinematic camera moves |
| `docuforge check-clips` | Inventory a folder of clips (duration / resolution / fps) and detect freeze frames with ffmpeg |
| `docuforge publish` | Publish pack: title, description scaffold, chapters from block timings, tags, upload checklist |

## Install

```bash
git clone https://github.com/insafmd2000/docuforge.git
cd docuforge
pip install .
```

Requirements: Python 3.10+. `check-clips` also needs
[ffmpeg](https://ffmpeg.org/) on your PATH. Everything else is pure
standard library — no dependencies.

## Usage

Your script is a plain text file, one narration block per paragraph
(numbering like `1.` or `Block 1:` is stripped automatically):

```bash
# How long will the narration be at 140 words/minute?
docuforge timing examples/sample-script.txt --wpm 140

# Subtitles
docuforge srt examples/sample-script.txt -o subtitles.srt

# Scene prompts with consistent characters
docuforge prompts examples/sample-script.txt \
    --characters examples/characters.json -o VIDEO_PROMPTS.md

# Check generated clips before assembly (exit code 1 if freezes found)
docuforge check-clips ./clips

# Upload pack with chapters and tags
docuforge publish examples/sample-script.txt \
    --title "The Last Day of the Great University" \
    --tags "history,documentary,india" -o publish-pack.md
```

Characters file (`characters.json`) maps a name to a **fixed descriptor**
that is repeated word-for-word in every prompt featuring them — this is
what keeps AI-generated faces consistent from scene to scene:

```json
{
  "traveller": "elderly monk traveller, saffron robe, weathered kind face, walking staff"
}
```

## Development

```bash
pip install -e ".[dev]"
pytest
```

## Roadmap

- [ ] Real narration alignment (match SRT cues to actual TTS audio)
- [ ] Repeated-clip detection across a folder (perceptual hashing)
- [ ] Thumbnail text checker (word count / contrast)
- [ ] Hindi (Devanagari) word counting tuned for narration pace

## A note on how this was built

docuforge was developed with AI assistance (code drafted with an AI
coding assistant, then reviewed, tested and maintained by me). The
workflow it automates is my own documentary production process. Issues
and pull requests are welcome — see [CONTRIBUTING.md](CONTRIBUTING.md).

## License

[MIT](LICENSE)
