---
name: family-tree-print
description: Draws an illustrated family tree poster (a real tree with a trunk, branches, leaves and a framed box for every direct ancestor) and prepares print-ready files - a vector PDF with text converted to outlines, a lossless TIFF and a JPEG at 300 or 600 dpi - plus an optional A4 booklet with the family story, ancestors by generation and a map. Use it whenever the user wants to print a family tree or pedigree, hang it on a wall, give it as a gift or order it from a print shop, when they have a GEDCOM file or a project made with the rodokmen skill and want something nice to look at, or when they ask for a tree for one particular person or for siblings. Offers 20 visual themes and 15 languages.
---

# Family tree print

The skill draws the direct ancestors of one person (or of two siblings) as a tree: the person at the foot of the trunk, branches leading up to parents, grandparents and further. Each of the four grandparent families has its own leaf colour and the surname line is highlighted. The drawing and all the print preparation are done by the scripts in `scripts/`. Do not redraw the picture yourself; the look and the print details are tuned in the scripts.

Talk to the user in their language and without technical terms. Most users are not programmers.

`SKILL_DIR` below is the folder of this file (the folder that holds `scripts/`, `themes/` and `fonts/`). When the skill is installed as a plugin, the example definition and the theme pictures are two levels up, in `SKILL_DIR/../../examples/` and `SKILL_DIR/../../docs/themes/`. `python` in the commands means the Python that has the packages below, for example `.venv/bin/python` if you made an environment in the user's working folder.

## Setup

- Python 3.11 or newer with `shapely`, `numpy`, `pillow` (best in an environment in the user's working folder: `python3 -m venv .venv && .venv/bin/pip install -r SKILL_DIR/../../requirements.txt`, then run the scripts with `.venv/bin/python`)
- Google Chrome or Chromium (prints the page to PDF)
- Ghostscript (`gs`) and poppler (`pdftoppm`, `pdfinfo`): `sudo apt install ghostscript poppler-utils` or `brew install ghostscript poppler`

Fonts are bundled, nothing to install. Linux and macOS; on Windows use WSL. `python SKILL_DIR/scripts/make.py --check-setup` says what is missing. Let the user approve any installation.

**If your commands run in a restricted sandbox** (for example the default workspace sandbox of Codex): Chrome cannot start inside it, and `--check-setup` then reports a browser that was found but did not load a page. Ask the user to approve running the scripts that start the browser (`make.py`, `tree.py`, `measure.py`, `booklet.py`) outside the sandbox. Do not replace the browser step with another renderer or your own drawing: the print PDF and the text check come only from these scripts.

## Workflow

1. **Ask before drawing.** Three questions, at once:
   - Who is the tree for? One person, or two siblings sharing one tree. Any ancestor can be the root, for example a tree for grandma.
   - Which look? Show the theme gallery (the pictures in `SKILL_DIR/../../docs/themes/`, also in the README of the project; `make.py --themes` lists them with a description) and suggest two or three that fit what you know about the family or the room. Default is `classic`.
   - Which language for the labels, and roughly how big a print?
2. **Build the definition** (`<name>.json`) in a folder of its own, because all outputs are written next to it. See "Where the data comes from".
3. **Draw a preview**: `python SKILL_DIR/scripts/make.py <name>.json --preview`. It computes the layout, draws the tree, runs both checks and writes `<name>_<size>cm_preview.jpg`.
4. **Look at the preview yourself**, really open the image. Look for a box over another box, a branch running behind someone else's box, text near the edge, a caption that is too long. The numeric checks do not replace this. Then show the preview to the user.
5. **Iterate** on theme, captions, size. To compare looks quickly: `make.py <name>.json --preview --theme autumn`.
6. **Final files**: `python SKILL_DIR/scripts/make.py <name>.json` (without `--preview`) adds the TIFF and JPEG. Put the chosen theme into the definition (`"theme"`) so the result is repeatable.
7. **Booklet** (optional): `python SKILL_DIR/scripts/booklet.py <name>.json`. See "Booklet".

The layout is stored in `<name>_layout.json` and reused. It is recomputed automatically when an ancestor is added or removed. Finding it takes seconds for a few dozen ancestors, minutes for a hundred, and half an hour or more for three hundred and up; run it in the background and tell the user. It uses all CPU cores (`CORES=4` limits it).

## Where the data comes from

**GEDCOM** (exports from MyHeritage, Ancestry, Gramps, FamilySearch...):

```
python SKILL_DIR/scripts/from_gedcom.py family.ged                         # list people and ids
python SKILL_DIR/scripts/from_gedcom.py family.ged "Jana Nováková" jana.json --lang en
python SKILL_DIR/scripts/from_gedcom.py family.ged I1 I99 kids.json        # two siblings, one tree
```

**A project made with the rodokmen skill** (https://github.com/sarsonj/rodokmen-skill, Czech parish-register genealogy):

```
python SKILL_DIR/scripts/from_rodokmen.py <project folder> 1 tree.json     # 1 = the person the project is about
python SKILL_DIR/scripts/from_rodokmen.py <project folder> 6 grandpa.json  # any ancestor number can be the root
python SKILL_DIR/scripts/from_rodokmen.py <project folder> 1 kids.json --siblings "Anna Nováková * 2010" "Jan Novák * 2012"
```

It reads `data/osoby.py` (`P`, `SAME`; as data, the file is never run), takes coordinates from `data/mista.json` and copies `data/pribeh.md` and `data/zajimavosti.md` as the booklet story and highlights. It only reads the project, it never writes into it. The converters do not overwrite an existing output file (it may hold the user's edits); pass `--force` only when the user wants a fresh draft. Follow that project's privacy rules: nothing from family documents that the project keeps out of its website belongs in the poster either.

**By hand or from anything else** (a spreadsheet, notes, what the user tells you): write the JSON directly, `SKILL_DIR/../../examples/example.json` is a model.

Both converters produce a draft. Read it: occupations and places are guesses, the family names in `sides` are taken from the grandparents as written (a grandmother's feminine surname may need changing to the family's name), long captions need shortening (one to three words fit in a box), and the title and the four family descriptions in `sides` deserve a human touch.

## The definition file

Shortened example (a real file lists every ancestor):

```json
{
 "title": "The Novák Family Tree",
 "width_mm": 700, "height_mm": 500,
 "theme": "classic", "lang": "en",
 "sides": [["Novák", "grandfather Josef · Dolní Lhota"], ["Dvořák", "grandmother Marie · Horní Lhota"],
           ["Svoboda", "grandfather Karel · Nová Ves"], ["Černý", "grandmother Anna · Stará Ves"]],
 "people": {
  "1": {"given": "Jana", "surname": "Nováková", "years": "* 1985"},
  "2": {"given": "Petr", "surname": "Novák", "years": "* 1958"},
  "4": {"given": "Josef", "surname": "Novák", "years": "1930–2001", "occupation": "locksmith", "place": "Dolní Lhota"}
 },
 "duplicates": {"42": 32}
}
```

- **Required**: `title`, `sides` and `people` with at least persons 1, 2 and 3 (the tree needs both parents; an unknown one can be just `{"given": "?"}`). Paper size defaults to 700 × 500 mm.
- **Numbering**: 1 is the person the tree is for. The father of person `n` is `2n`, the mother `2n + 1` (2 father, 3 mother, 4 and 5 the father's parents, 6 and 7 the mother's). Every ancestor needs their child in the tree. Siblings, spouses and descendants do not belong in it.
- **people**: `given`, `surname` (women under their maiden name), `years` (`* 1850`, `1850–1910`, `c. 1790–1851`), `occupation`, `place`, `uncertain` (true = name in italics, for unconfirmed ancestors). Only the name is required. For the booklet a person may also have `facts` (a list of short sentences) and `note`.
- **sides**: the four grandparent families in the order father's father, father's mother, mother's father, mother's mother, each with a short description for the legend.
- **width_mm**, **height_mm**: paper size.
- **duplicates**: when two branches of the family merged in the past, the same ancestor sits in the tree twice. List them among the people only once (with their ancestors) and put the second number here as `"second number": first number`. A small "appears twice" box is drawn.
- **siblings**: a tree for two siblings: `"siblings": [{"given": "...", "surname": "...", "years": "..."}, {...}]`. Two boxes are drawn at the foot. Person 1 is then left out; 2 and 3 are the parents.
- **theme**, **lang**: see below. **labels** overrides single texts, for example `{"father_side": "Dad's family", "twice": "also on the left"}`. **colors** overrides single theme values.
- **note**: one sentence in small type under the title, for example that a part of a line is only probable. **booklet_title** gives the booklet cover a different title than the poster.
- **places**: `{"Dolní Lhota": {"lat": 50.03, "lon": 15.97}}`, only for the booklet map.
- **raspberries**: true hangs raspberries on the surname line. A private joke for families whose name suits it.

Give living people only a name and a year of birth: the poster will hang on a wall and be photographed.

## Themes, fonts, languages

Twenty themes live in `themes/` as small JSON files; `make.py --themes` lists them with a one-line description and the README shows a picture of each. Light paper: classic, autumn, blossom, botanical, forest, harvest, heritage, ink, lavender, meadow, mint, nordic, ocean, rosewood, sepia, vineyard, winter. Dark paper: chalkboard, ember, midnight (ask the print shop about large dark areas; they use a lot of ink and show fingerprints on matte paper).

A theme sets the colours, the font (`libertine`, `pagella`, `termes`, `bonum`, `schola`, `adventor`, `heros`), the leaf shape (`beech`, `linden`, `willow`), the border (`double`, `single`, `none`) and the box style (`double`, `plain`). Switch with `"theme"` in the definition or `--theme` on the command line; `--font` overrides only the font. For a custom look copy a theme file, change it and pass its path as the theme (a path relative to the definition file works), or override a few values in `"colors"`. When you make a custom palette keep each family as light, middle, dark: the dark tone is used for the surname and has to be readable on the box.

Labels come in 15 languages (`languages.json`): en, cs, sk, de, fr, es, it, pt, pl, nl, sv, da, nb, fi, hu. Set `"lang"` or `--lang`. Names, places and occupations are printed as written in the definition; translate or leave them as the user prefers. The fonts cover Latin scripts; for another script add a font and a language entry.

## Paper size

The tree keeps a fixed aspect ratio of roughly 7 : 5 (like A-series paper in landscape); with another ratio only the margins grow. How much fits depends on the number of ancestors:

| ancestors | sensible size |
|---|---|
| up to 130 | 70 × 50 cm |
| up to 250 | 100 × 70 cm |
| up to 400 | 120 × 90 cm or more |

`measure.py` (run by `make.py`) decides: the smallest text should be at least 6 pt, below 5 pt it is hard to read. If it comes out smaller, suggest larger paper or shorter captions, or fewer generations (`from_gedcom.py --generations 7`). Try a size without editing the file: `make.py <name>.json --preview --size 1000x700`. The layout does not depend on the size.

## What to send to the print shop

- **PDF** is vector and its text is converted to outlines, so the shop needs no fonts. This is the best source.
- **TIFF** is a lossless image, **JPEG** (sRGB) is for online order forms that do not take PDF. Below 1 m of width they are 600 dpi, from 1 m up 300 dpi.
- If the shop wants bleed: `make.py <name>.json --bleed 3` (3 mm on each side).
- If `export.py` warns about a white strip along an edge, find the cause; do not send that file.

Do not place the order or upload files for the user. Tell them which file goes where.

## Booklet

`python SKILL_DIR/scripts/booklet.py <name>.json` writes `<name>_booklet_A4.pdf` in the same theme and font: a cover with the tree, then whichever parts have content.

- **Story**: `<name>_story.md` next to the definition. Plain Markdown; in a long story every `##` chapter starts on a new page.
- **Highlights**: `<name>_facts.md`, short titled paragraphs.
- **Ancestors by generation**: always there, from `people` (with `facts` and `note` when present).
- **Map of places**: drawn whenever the definition has `places` with coordinates (the rodokmen converter adds them). It downloads a handful of OpenStreetMap tiles once (cached), so tell the user before the first run; `--no-map` skips it. A place is matched to people by its name in their `place` or `facts`; for inflected names add `"re"` with a regular expression, for example `{"lat": 50.07, "lon": 15.99, "re": "Holic"}`.

When the tree is for a particular person, tailor the texts to them: keep only the families that are their ancestors, end the story with that person, and write it in the booklet's language. Check the page breaks in the PDF afterwards (no heading alone at the foot of a page).

## Single scripts

`make.py` runs these in order; run them one by one when something needs attention. All read the definition path from the `TREE` environment variable (`TREE=<name>.json python SKILL_DIR/scripts/check.py`); `booklet.py` also takes it as an argument. `tree.py` needs the layout file, so after adding or removing an ancestor run `make.py` or `layout.py` first.

| script | does |
|---|---|
| `layout.py [seed]` | finds box positions without crossing branches; another seed gives another arrangement |
| `tree.py [width_mm [bleed_mm [height_mm]]]` | draws the tree, writes the PDF |
| `check.py` | nobody missing, nothing extra |
| `measure.py` | text overflowing a box, smallest text size on paper |
| `export.py [--preview-only]` | TIFF, JPEG, preview |
| `booklet.py [<name>.json] [--no-map]` | A4 booklet |
