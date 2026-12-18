"""Checks the drawn tree against the definition: no ancestor and no caption may be missing or extra.
  TREE=<definition.json> python check.py     (reads _<definition>.html written by tree.py)"""
import html, os, re, sys
from collections import Counter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from treedata import P, SAME, CFG, NAME, DIR, SIBLINGS, LABELS, name, years, occupation, place

f = os.path.join(DIR, f"_{NAME}.html")
if not os.path.exists(f): sys.exit(f"{os.path.basename(f)} not found. Run tree.py (or make.py) first.")
with open(f, encoding="utf-8") as fh: t = fh.read()
t = t[t.index("<svg"):]
T = [html.unescape(re.sub("<[^>]+>", "", x)).replace("\ue0ed", "J") for x in re.findall(r"<text [^>]*>(.*?)</text>", t, re.S)]
have, want = Counter(T), Counter()
for n in P:
    if n == 1 and SIBLINGS:
        continue
    for x in (name(n)[0], name(n)[1], years(n), occupation(n) if n > 1 else "", place(n) if n > 1 else ""):
        if x: want[x] += 1
for a, h in SAME.items():
    want[" ".join(name(h)[:2])] += 1; want[LABELS["twice"]] += 1
for d in SIBLINGS:
    for x in (d.get("given"), d.get("surname"), d.get("years")):
        if x: want[x] += 1
want[CFG["title"]] += 1; want[LABELS["father_side"]] += 1; want[LABELS["mother_side"]] += 1
if CFG.get("note"): want[CFG["note"]] += 1
clean = lambda x: x.replace("\xa0", " ").strip()
extra = [x for x in (have - want) if not any(clean(x).startswith(r) or clean(x).endswith(r) for r, _ in CFG["sides"])]
missing = dict(want - have)
print(NAME, "| boxes", len(re.findall(r'<ellipse [^>]*opacity=', t)), "| ancestors", len(P) - 1, "+ duplicates", len(SAME), "+", 2 if SIBLINGS else 1,
      "| missing", missing, "| extra", extra)
sys.exit(1 if missing or extra else 0)
