#!/usr/bin/env python3
"""Does everything at once: layout (only when missing or when the set of ancestors changed), drawing, checks and print files.
--preview skips the big TIFF and JPEG and writes only the PDF and a small preview image."""
import argparse, json, os, re, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__)); SKILL = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import tools


def missing_setup():
    out = []
    for m, b in (("shapely", "shapely"), ("numpy", "numpy"), ("PIL", "pillow")):
        try: __import__(m)
        except ImportError: out.append(f"Python package {b} (pip install -r requirements.txt, into the environment that runs this script)")
    found = tools.find_browser()
    why = tools.browser_problem() if found else None
    if not found: out.append("Google Chrome or Chromium (or set FTP_BROWSER to its path)")
    elif why: out.append(f"a browser that can start: {os.path.basename(found)} was found but did not load a page ({why}). " + tools.SANDBOX_HINT)
    if not shutil.which("gs"): out.append("Ghostscript (gs)")
    for p in ("pdftoppm", "pdfinfo"):
        if not shutil.which(p): out.append(f"poppler ({p})")
    return out


def millimetres(v, least):
    def parse(s):
        if not re.fullmatch(r"\d+(\.\d+)?", s): raise argparse.ArgumentTypeError(f"{s!r} is not a number of millimetres")
        if float(s) < least: raise argparse.ArgumentTypeError(f"at least {least} mm")
        return s
    return parse(v)


def size(v):
    m = re.fullmatch(r"(\S+)x(\S+)", v.lower())
    if not m: raise argparse.ArgumentTypeError("width x height in millimetres, for example 1000x700")
    return millimetres(m.group(1), 100), millimetres(m.group(2), 100)


ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("definition", nargs="?", help="the tree definition (JSON)")
ap.add_argument("--theme", help="look of the tree (--themes lists them)")
ap.add_argument("--lang", help="language of the labels, for example de")
ap.add_argument("--font", help="only the font: libertine, pagella, termes, bonum, schola, adventor, heros")
ap.add_argument("--size", type=size, help="paper size in mm, for example 1000x700")
ap.add_argument("--bleed", type=lambda v: millimetres(v, 0), help="bleed in mm on each side, for example 3")
ap.add_argument("--preview", action="store_true", help="only the PDF and a small preview image")
ap.add_argument("--themes", action="store_true", help="list the themes")
ap.add_argument("--check-setup", action="store_true", help="only verify that everything needed is installed")
a = ap.parse_args()

if a.themes:
    for f in sorted(os.listdir(os.path.join(SKILL, "themes"))):
        with open(os.path.join(SKILL, "themes", f), encoding="utf-8") as fh: t = json.load(fh)
        print(f"{f[:-5]:<12} {t.get('description', '')}")
    sys.exit()
ms = missing_setup()
if ms: sys.exit("Missing:\n  " + "\n  ".join(ms) + "\nSetup is described in SKILL.md and in the README of the project.")
if a.check_setup: sys.exit(print("Everything needed is installed."))
if not a.definition: ap.error("the definition file is missing")
for v, e in ((a.theme, "FTP_THEME"), (a.lang, "FTP_LANG"), (a.font, "FTP_FONT")):
    if v: os.environ[e] = v
os.environ["TREE"] = definition = os.path.abspath(a.definition)
import treedata                                  # reads and checks the definition, theme, language and font; stops on a problem

def step(script, *args, may_fail=False):
    print(f"\n== {script} ==", flush=True)
    r = subprocess.run([sys.executable, os.path.join(HERE, script), *args])
    if r.returncode and not may_fail: sys.exit(f"{script} failed, stopping.")
    return r.returncode == 0

nodes = (set(treedata.O) | set(treedata.SAME)) - {1}
lf = os.path.splitext(definition)[0] + "_layout.json"
try:
    with open(lf, encoding="utf-8") as f: fresh = {int(k) for k in json.load(f)} == nodes
except (OSError, ValueError):
    fresh = False
if not fresh:
    if os.path.exists(lf): os.remove(lf)
    for seed in ("2013", "7", "42", "99"):
        if step("layout.py", seed, may_fail=True): break
    else: sys.exit("Could not find a layout without crossing branches in four attempts.")
w, h = a.size or (str(treedata.CFG["width_mm"]), str(treedata.CFG["height_mm"]))
step("tree.py", w, a.bleed or "0", h)
ok = step("check.py", may_fail=True) & step("measure.py", may_fail=True)
step("export.py", *(["--preview-only"] if a.preview else []))
print("\nDone. Now open the preview image and look at it." if ok else "\nDone, but a check found a problem (see above). Fix it before printing.")
sys.exit(0 if ok else 1)
