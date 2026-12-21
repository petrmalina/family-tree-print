# Changelog

## 1.1.0

- Works with Codex as well: the same plugin files install with `codex plugin marketplace add`, and `AGENTS.md` points any other agent to the skill.
- `make.py --check-setup` (and every run of `make.py`) now tests that the browser can really start, and says so when a command sandbox blocks it.
- Writing the drawing into a folder that cannot be written to gives a plain message instead of a traceback.

## 1.0.0

First public release.

- Illustrated tree of direct ancestors for large-format print: vector PDF with text converted to outlines, TIFF and JPEG at 300 or 600 dpi, optional bleed.
- A4 booklet: cover, story, highlights, ancestors by generation, map of places from OpenStreetMap.
- 20 themes, 7 bundled fonts, labels in 15 languages.
- Input from GEDCOM, from a rodokmen-skill project, or from a JSON definition; a tree for one person or for two siblings.
- Claude Code plugin with a skill that walks through the whole process.
