"""Loads the tree definition for a drawing run (tree.py, check.py, measure.py, export.py, booklet.py).
The path of the definition file comes from the TREE environment variable. FTP_THEME, FTP_LANG and FTP_FONT
override the theme, language and font of the definition (make.py sets them from its options)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from definition import SKILL, FONTS, load, load_theme, load_labels

FILE = os.path.abspath(os.environ.get("TREE") or sys.exit("Missing TREE=<path to the tree definition file>"))
DIR, NAME = os.path.dirname(FILE), os.path.splitext(os.path.basename(FILE))[0]
CFG = load(FILE)
O = {int(k): v for k, v in sorted(CFG["people"].items(), key=lambda kv: int(kv[0]))}      # by number, so the order in the file does not matter
SAME = {int(a): int(h) for a, h in sorted(CFG.get("duplicates", {}).items(), key=lambda kv: int(kv[0]))}      # same ancestor a second time: number -> number of the main occurrence
SIBLINGS = CFG.get("siblings") or []
if SIBLINGS and 1 not in O:
    O = {1: SIBLINGS[0], **O}

P = {n: {"n": (o.get("given", "") + " " + o.get("surname", "")).strip()} for n, o in O.items()}

def name(n):
    """(given names, surname, uncertain)"""
    return O[n].get("given", ""), O[n].get("surname", ""), bool(O[n].get("uncertain"))
def years(n): return O[n].get("years", "")
def occupation(n): return O[n].get("occupation", "")
def place(n): return O[n].get("place", "")

THEME = load_theme(os.environ.get("FTP_THEME") or CFG.get("theme") or "classic", DIR, CFG.get("colors"))
_font = os.environ.get("FTP_FONT") or THEME.get("font", "libertine")
if _font not in FONTS: sys.exit(f"Unknown font {_font}. Available: " + ", ".join(FONTS))
FONT = FONTS[_font]
def font_file(style):
    """path of a font style: r, i, z (semibold or bold), zi, title"""
    return os.path.join(SKILL, "fonts", FONT["dir"], FONT.get(style) or FONT["r"])

LANG = os.environ.get("FTP_LANG") or CFG.get("lang") or "en"
LABELS = load_labels(LANG, CFG.get("labels"))
