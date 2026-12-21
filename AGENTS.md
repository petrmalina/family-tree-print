# Instructions for coding agents

This repository is a skill that draws an illustrated family tree for print, plus an A4 booklet.

- **To make a tree for a user**, follow [skills/family-tree-print/SKILL.md](skills/family-tree-print/SKILL.md). `SKILL_DIR` in it is `skills/family-tree-print`. The scripts do all the drawing; do not draw the picture yourself.
- Chrome cannot start inside a restricted command sandbox. Run the scripts that start the browser (`make.py`, `tree.py`, `measure.py`, `booklet.py`) outside it, with the user's approval.
- **To change the code**, read the Development section of [README.md](README.md) and run the tests (`python -m pytest`). The drawing of the example must stay byte-identical unless the change is meant to alter it; then update `GOLDEN` in `tests/test_pipeline.py`.
- Examples and tests use made-up people only. Never commit data about real people.
