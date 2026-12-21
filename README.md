# Family tree print

Turns a list of ancestors into an illustrated family tree for large-format print: a real tree with a trunk, branches and leaves, and a framed box for every direct ancestor. It also makes an A4 booklet to go with it (story, ancestors by generation, map of places).

![The classic theme](docs/themes/classic.jpg)

- **Print-ready output**: vector PDF with text converted to outlines, lossless TIFF and sRGB JPEG at 300 or 600 dpi, optional bleed.
- **Any size**, from 70 × 50 cm for a few dozen ancestors to 120 × 90 cm and more for several hundred. Branches never cross and boxes never overlap; the layout is searched for automatically.
- **20 themes** with different colours, fonts and leaf shapes, and **15 languages** for the labels.
- **Input** from a GEDCOM file, from a project made with [rodokmen-skill](https://github.com/sarsonj/rodokmen-skill), or from a simple JSON file.
- A tree for **one person or for two siblings**, and for any ancestor as the root (a poster for grandma shows only her ancestors).
- Works as a **Claude Code skill** that walks you through it, or as plain command-line scripts.

All names in the examples are made up.

A larger tree, 260 ancestors on 100 × 70 cm, drawn from the made-up sample family of [rodokmen-skill](https://github.com/sarsonj/rodokmen-skill) (© 2026 Jindřich Šaršon, MIT); the occupations and places come from Czech parish registers, so they stay in Czech:

![260 ancestors](docs/large.jpg)

## Use it with a coding agent

### With Claude Code

```
/plugin marketplace add petrmalina/family-tree-print
/plugin install family-tree-print@family-tree-print
```

Restart Claude Code and say what you want, for example *"make a family tree poster from my GEDCOM file for my mother, 70 × 50 cm"*. Claude asks who the tree is for, shows the themes, builds the tree, checks it and gives you the files for the print shop.

### With Codex and other agents

The skill is a plain `SKILL.md` with Python scripts, so it is not tied to one agent. [Codex](https://github.com/openai/codex) reads the same plugin files:

```
codex plugin marketplace add petrmalina/family-tree-print
codex plugin add family-tree-print@family-tree-print
```

Then ask for a poster the same way. It needs a Codex CLI recent enough to have `codex plugin`. Chrome cannot start inside the default Codex sandbox, so approve it when Codex asks to run the drawing step outside the sandbox (or start Codex with a sandbox setting that allows it). The scripts need Chrome and Ghostscript on your computer, so this works with agents that run commands locally, not in the ChatGPT app.

Any other agent can follow [AGENTS.md](AGENTS.md) in a clone of this repository.

### Together with rodokmen-skill

[rodokmen-skill](https://github.com/sarsonj/rodokmen-skill) builds a family tree from Czech parish registers. Install both:

```
/plugin marketplace add sarsonj/rodokmen-skill
/plugin install rodokmen@rodokmen-skill
/plugin marketplace add petrmalina/family-tree-print
/plugin install family-tree-print@family-tree-print
```

Then, in your rodokmen project, ask for a poster (*"udělej mi z rodokmenu strom na zeď pro babičku"*). The poster skill only reads the project (`data/osoby.py`, `data/mista.json`, `data/pribeh.md`, `data/zajimavosti.md`) and writes its files into a folder of its own.

## Use it from the command line

Requirements: Python 3.11 or newer, Google Chrome or Chromium, Ghostscript and poppler. Fonts are bundled. Linux and macOS (Windows through WSL).

```
git clone https://github.com/petrmalina/family-tree-print && cd family-tree-print
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python skills/family-tree-print/scripts/make.py --check-setup
```

Install what `--check-setup` reports as missing:

| | Linux (Debian, Ubuntu) | macOS (Homebrew) |
|---|---|---|
| Ghostscript, poppler | `sudo apt install ghostscript poppler-utils` | `brew install ghostscript poppler` |
| Chrome or Chromium | [Google Chrome](https://www.google.com/chrome/) or `sudo apt install chromium` | `brew install --cask google-chrome` |

Make the example:

```
.venv/bin/python skills/family-tree-print/scripts/make.py examples/example.json
```

This writes `example_70x50cm.pdf`, `.tif`, `.jpg` and a small `_preview.jpg` next to the definition file (plus two working files starting with `_`, which can be deleted).

From a GEDCOM file:

```
.venv/bin/python skills/family-tree-print/scripts/from_gedcom.py examples/example.ged                     # list people
.venv/bin/python skills/family-tree-print/scripts/from_gedcom.py examples/example.ged "Jana Nováková" out/jana.json
.venv/bin/python skills/family-tree-print/scripts/make.py out/jana.json --preview
```

For two siblings give both, by name or GEDCOM id: `from_gedcom.py family.ged I1 I2 out/kids.json`.

From a rodokmen-skill project (the number is the ancestor to use as the root, 1 = the person the project is about; the labels are Czech unless you pass `--lang`):

```
.venv/bin/python skills/family-tree-print/scripts/from_rodokmen.py ~/my-rodokmen 1 out/tree.json
.venv/bin/python skills/family-tree-print/scripts/from_rodokmen.py ~/my-rodokmen 1 out/kids.json --siblings "Anna Nováková * 2010" "Jan Novák * 2012"
```

The converters write a draft and never overwrite an existing file (pass `--force` for a fresh draft). Open the JSON, fix the title, shorten long captions and describe the four grandparent families. The format is described in [SKILL.md](skills/family-tree-print/SKILL.md) and shown in [examples/example.json](examples/example.json).

### Options of make.py

| option | meaning |
|---|---|
| `--theme autumn` | look of the tree, see the gallery below |
| `--lang de` | language of the labels |
| `--font pagella` | only the font: libertine, pagella, termes, bonum, schola, adventor, heros |
| `--size 1000x700` | paper size in mm |
| `--bleed 3` | bleed in mm on each side |
| `--preview` | only the PDF and a small preview image, no big TIFF and JPEG |
| `--themes` | list the themes |
| `--check-setup` | verify the installation |

Theme and language can also be fixed in the definition file (`"theme": "autumn", "lang": "de"`).

The first run computes the layout of the boxes. That takes seconds for a few dozen ancestors and can take half an hour or more for several hundred; it uses all CPU cores and the result is cached in `<name>_layout.json`.

### Booklet

```
.venv/bin/python skills/family-tree-print/scripts/booklet.py out/jana.json
```

Writes `jana_booklet_A4.pdf` in the same theme: cover with the tree, the story from `jana_story.md`, highlights from `jana_facts.md`, ancestors by generation, and a map when the definition lists `places` with coordinates (the map downloads a few OpenStreetMap tiles; `--no-map` skips it). A sample is in [docs/example_booklet_A4.pdf](docs/example_booklet_A4.pdf).

## Themes

Switch with `--theme <name>` or `"theme": "<name>"` in the definition. Each theme is a small JSON file in [skills/family-tree-print/themes](skills/family-tree-print/themes); copy one to make your own.

| | |
|---|---|
| **`classic`**<br>Green, ochre, emerald and copper leaves on warm paper<br>font libertine, beech leaves | **`autumn`**<br>Autumn foliage: rust, gold, wine and olive<br>font pagella, beech leaves |
| ![classic](docs/themes/classic.jpg) | ![autumn](docs/themes/autumn.jpg) |
| **`blossom`**<br>Orchard in bloom: pink, fresh green, lilac and salmon<br>font libertine, linden leaves | **`botanical`**<br>Herbarium plate: vivid greens with a touch of yellow on cream<br>font bonum, linden leaves |
| ![blossom](docs/themes/blossom.jpg) | ![botanical](docs/themes/botanical.jpg) |
| **`chalkboard`**<br>School blackboard: chalk pastels on dark green<br>font schola, linden leaves | **`ember`**<br>Glowing embers: orange, gold and red on charcoal<br>font bonum, beech leaves |
| ![chalkboard](docs/themes/chalkboard.jpg) | ![ember](docs/themes/ember.jpg) |
| **`forest`**<br>Deep woodland greens with moss and fern<br>font schola, beech leaves | **`harvest`**<br>Harvest time: wheat, pumpkin, barn red and olive<br>font bonum, beech leaves |
| ![forest](docs/themes/forest.jpg) | ![harvest](docs/themes/harvest.jpg) |
| **`heritage`**<br>Heraldic: navy, burgundy, forest green and gold on parchment<br>font termes, beech leaves | **`ink`**<br>Black and white: pen drawing on white paper<br>font libertine, beech leaves |
| ![heritage](docs/themes/heritage.jpg) | ![ink](docs/themes/ink.jpg) |
| **`lavender`**<br>Provence: lavender, sage, dusty rose and wheat<br>font adventor, willow leaves | **`meadow`**<br>Summer meadow: fresh green, buttercup, cornflower and poppy<br>font adventor, willow leaves |
| ![lavender](docs/themes/lavender.jpg) | ![meadow](docs/themes/meadow.jpg) |
| **`midnight`**<br>Night sky: gold, teal, rose and silver leaves on deep navy<br>font pagella, beech leaves | **`mint`**<br>Soft pastels: mint, peach, sky blue and blush<br>font adventor, linden leaves |
| ![midnight](docs/themes/midnight.jpg) | ![mint](docs/themes/mint.jpg) |
| **`nordic`**<br>Scandinavian calm: slate, sand, terracotta and sage on off-white, plain boxes<br>font heros, beech leaves | **`ocean`**<br>Seaside: teal, aqua, navy and coral<br>font adventor, beech leaves |
| ![nordic](docs/themes/nordic.jpg) | ![ocean](docs/themes/ocean.jpg) |
| **`rosewood`**<br>Burgundy, dusty pink, plum and mauve<br>font termes, beech leaves | **`sepia`**<br>Old engraving: brown tones only<br>font termes, beech leaves |
| ![rosewood](docs/themes/rosewood.jpg) | ![sepia](docs/themes/sepia.jpg) |
| **`vineyard`**<br>Vineyard: grape purple, vine green, wine red and gold<br>font pagella, linden leaves | **`winter`**<br>Cool tones: blue, teal, slate and frosty green, sans-serif type<br>font heros, willow leaves |
| ![vineyard](docs/themes/vineyard.jpg) | ![winter](docs/themes/winter.jpg) |

## Languages

`en` English, `cs` Čeština, `sk` Slovenčina, `de` Deutsch, `fr` Français, `es` Español, `it` Italiano, `pt` Português, `pl` Polski, `nl` Nederlands, `sv` Svenska, `da` Dansk, `nb` Norsk, `fi` Suomi, `hu` Magyar

Set with `--lang` or `"lang"`. Translated are the labels printed by the tool (legend headings, "appears twice", booklet headings). Single texts can be overridden with `"labels"` in the definition. Corrections from native speakers are welcome, the texts are in [skills/family-tree-print/languages.json](skills/family-tree-print/languages.json).

## Troubleshooting

- **Chrome not found**: `--check-setup` looks for `google-chrome`, `chromium`, `chromium-browser` and `microsoft-edge` on the PATH and for the usual app locations on macOS. Point `FTP_BROWSER` at any other Chrome-based browser.
- **Printing to PDF fails with Chromium from snap** (the default on Ubuntu): snap apps cannot read hidden folders or `/tmp`. Keep the definition file in an ordinary folder in your home directory, or install Google Chrome.
- **A browser was found but did not load a page**: usually the command runs in a sandbox that blocks Chrome (coding agents often use one); run it outside the sandbox. Otherwise check that `FTP_BROWSER`, if set, points at a Chrome-based browser.
- **The first run takes long**: the layout search runs once per set of ancestors and is cached in `<name>_layout.json`. Delete that file to search again.
- **A check reports a problem**: `check.py` and `measure.py` print what is wrong (missing or extra boxes, text that does not fit). Shorten the caption or the note, or choose a larger `--size`.

## Development

The scripts are plain Python, one per step; `make.py` runs them in order. Shared code is in `definition.py` (reading and checking a definition), `tools.py` (Chrome, Ghostscript, safe file writing) and `textfmt.py` (booklet text). Tests:

```
.venv/bin/pip install -r requirements.txt -c constraints.txt pytest
.venv/bin/python -m pytest
```

The drawing is deterministic, so a test compares the page drawn for the example byte for byte; `constraints.txt` pins the library versions it was made with. The tests that draw need Chrome, Ghostscript and poppler, and are skipped without them.

Environment variables: `FTP_BROWSER` (path of Chrome or Chromium), `CORES` (worker processes for the layout search), `FTP_TIMEOUT` (seconds for one run of Chrome or Ghostscript, default 900).

## Contributing

Bug reports and pull requests are welcome. Corrections to the translations in [languages.json](skills/family-tree-print/languages.json) from native speakers are especially useful: only Czech and English have been checked so far.

## Privacy

Everything runs on your computer. The only network access is the booklet map: when the definition lists `places`, the booklet downloads a few map tiles from OpenStreetMap unless you pass `--no-map`. Downloaded tiles are kept in `~/.cache/family-tree-print/tiles`. The converters keep only the name and the year of birth for living people.

## License

Code: [MIT](LICENSE). Bundled fonts: Linux Libertine (SIL Open Font License / GPL with font exception) and TeX Gyre (GUST Font License), unmodified, see the `README.txt` and license files in [skills/family-tree-print/fonts](skills/family-tree-print/fonts). Map data in booklets © OpenStreetMap contributors.
