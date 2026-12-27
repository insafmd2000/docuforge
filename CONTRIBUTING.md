# Contributing to docuforge

Thanks for your interest! docuforge is a small, focused tool — contributions
that keep it simple and dependency-light are most welcome.

## Getting started

```bash
git clone https://github.com/insafmd2000/docuforge.git
cd docuforge
pip install -e ".[dev]"
pytest
```

## Guidelines

- **No new runtime dependencies** without discussion — the standard library
  plus ffmpeg (only for `check-clips`) is a deliberate choice.
- Add a test for every new feature or bug fix.
- Keep CLI output plain text that pipes well into files.
- One feature per pull request, with a short description of the use case.

## Reporting bugs

Open an issue with: the command you ran, your script/clip details
(size, format), Python and ffmpeg versions, and the full error output.
