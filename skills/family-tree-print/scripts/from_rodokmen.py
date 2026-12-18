#!/usr/bin/env python3
"""Drafts a tree definition from a project made with the rodokmen skill (https://github.com/sarsonj/rodokmen-skill).
  python from_rodokmen.py <project folder> <root> <output.json> [--lang cs]
  python from_rodokmen.py <project folder> <root> <output.json> --siblings "Anna Nováková * 2010" "Jan Novák * 2012"
Root is an ancestor number from data/osoby.py (1 = the person the project is about, 2 father, 3 mother, 6 mother's father ...),
so a tree can be made for any ancestor. Projects that keep a PRIBUZNI list may also pass an id from it.
With --siblings the root is the first sibling and the two share the tree.
Reads P and SAME from data/osoby.py, places with coordinates from data/mista.json (for the booklet map) and copies
data/pribeh.md and data/zajimavosti.md next to the output as <output>_story.md and <output>_facts.md.
Occupation and place are guessed from the fact sentences, so the result is a draft to be read and corrected.
An existing output file is not overwritten unless --force is given. osoby.py is read as data, never run."""
import ast, datetime, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tools
from definition import load_labels

def opt(name, default=None, count=1):
    if name not in sys.argv: return default
    i = sys.argv.index(name); v = sys.argv[i + 1:i + 1 + count]; del sys.argv[i:i + 1 + count]
    if len(v) < count or any(x.startswith("--") for x in v): sys.exit(f"{name} needs {count} value(s).")
    return v[0] if count == 1 else v
FORCE = "--force" in sys.argv
if FORCE: sys.argv.remove("--force")
LANG, SIB = opt("--lang", "cs"), opt("--siblings", None, 2)
if len(sys.argv) != 4 or any(a.startswith("--") for a in sys.argv[1:]): sys.exit(__doc__)
ROOT, OUT = sys.argv[1], sys.argv[3]
L = load_labels(LANG)
if os.path.exists(OUT) and not FORCE: sys.exit(f"{OUT} already exists (perhaps edited by hand). Pass --force to overwrite it.")
src = os.path.join(ROOT, "data", "osoby.py")
if not os.path.exists(src): sys.exit(f"{src} not found. Pass the folder of the rodokmen project.")

def read_data(path, names=("P", "SAME", "PRIBUZNI")):
    """values of the top-level assignments `names` in a Python data file, without running it:
    only literals ({...}, [...], (...), text, numbers, True/False/None) and dict(key=...) are allowed"""
    def value(node):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "dict" and not node.args:
            return {k.arg: value(k.value) for k in node.keywords if k.arg}
        if isinstance(node, ast.Dict): return {value(k): value(v) for k, v in zip(node.keys, node.values)}
        if isinstance(node, ast.List): return [value(x) for x in node.elts]
        if isinstance(node, ast.Tuple): return tuple(value(x) for x in node.elts)
        if isinstance(node, ast.Set): return {value(x) for x in node.elts}
        if isinstance(node, ast.Constant): return node.value
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant): return -node.operand.value
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
            a, b = value(node.left), value(node.right)
            if type(a) is type(b) and isinstance(a, (str, list, tuple)): return a + b
        raise ValueError(f"line {node.lineno}: only plain data is supported here")
    with open(path, encoding="utf-8-sig") as f: tree = ast.parse(f.read(), path)
    out = {}
    for st in tree.body:
        changed = {n.id for n in ast.walk(st) if isinstance(n, ast.Name) and n.id in names} if not isinstance(st, (ast.Assign, ast.AnnAssign)) or \
            any(not isinstance(t, ast.Name) for t in getattr(st, "targets", [getattr(st, "target", None)])) else set()
        if changed: print(f"Warning: {path} line {st.lineno} changes {', '.join(sorted(changed))} in code; that change is not read (only plain assignments are).")
        targets = st.targets if isinstance(st, ast.Assign) else [st.target] if isinstance(st, ast.AnnAssign) and st.value else []
        for t in targets:
            if isinstance(t, ast.Name) and t.id in names:
                try: out[t.id] = value(st.value)
                except ValueError as e: sys.exit(f"{path}, {t.id}: {e}")
    return out
try:
    ns = read_data(src)
except SyntaxError as e:
    sys.exit(f"{src} is not valid Python: {e}")
if "P" not in ns: sys.exit(f"{src} has no P = {{...}} with the ancestors.")
PO, SAME_O, REL = ns["P"], ns.get("SAME", {}), {d["id"]: d for d in ns.get("PRIBUZNI", []) if "id" in d}
root = int(sys.argv[2]) if sys.argv[2].isdigit() else sys.argv[2]

def get(k): return PO.get(k) if isinstance(k, int) else REL.get(k)
def parents(k):
    if isinstance(k, int):
        return tuple(x if x in PO or x in SAME_O else None for x in (2 * k, 2 * k + 1))
    f = m = None
    for r in REL[k].get("rodice", []):
        d = get(r)
        if d is None: continue
        if isinstance(r, int):
            if r % 2 == 0: f = r
            else: m = r
        elif d.get("sex") == "F": m = r
        else: f = r
    return f, m

P, ORIG, alias = {}, {}, {}
def walk(k, n):
    if isinstance(k, int) and k in SAME_O:
        alias[n] = SAME_O[k]; return
    d = get(k)
    if d is None or d.get("st") == "unk" and not d.get("f") or "neuveden" in d["n"]: return
    P[n], ORIG[n] = d, k
    for i, r in enumerate(parents(k)):
        if r is not None: walk(r, 2 * n + i)
walk(root, 1)
if 1 not in P: sys.exit(f"Root {root} is not in the data.")
while True:                                           # a duplicate whose main occurrence lies outside this tree becomes the main one here
    back = {v: k for k, v in ORIG.items()}
    lost = [n for n, h in sorted(alias.items()) if h not in back]
    if not lost: break
    h = alias.pop(lost[0])
    d = PO.get(h)
    if d is None: continue
    P[lost[0]], ORIG[lost[0]] = d, h
    for i, r in enumerate(parents(h)):
        if r is not None: walk(r, 2 * lost[0] + i)

OCC = ["podnikatel", "dělník", "švadlena", "automechanik", "pekař", "dělnice", "zedník", "kominík", "kuchař", "hostinský", "obuvník", "švec",
       "krejčí", "kovář", "mlynář", "řezník", "truhlář", "tesař", "kolář", "bednář", "sklář", "brusič skla", "voják", "hajný", "šafář",
       "rychtář", "tkadlec", "šenkýř", "učitel", "kantor", "pastýř", "ovčák", "podruh", "podruhyně", "nádeník", "půlláník", "čtvrtláník",
       "sedlák", "rolník", "rolnice", "gruntovník", "domkář", "chalupník", "zahradník", "výminkář", "soused", "cestář", "baráčník"]
FEMALE = {"švadlena", "dělnice", "podruhyně", "rolnice"}
CAP = r"[A-ZÁČĎÉĚÍŇÓŘŠŤÚŮÝŽ][a-záčďéěíňóřšťúůýžüöä]+"
PLACE = rf"{CAP}(?: (?:nad|u|pod) {CAP})?(?: {CAP})?"

def place(n):
    """without a preposition = birthplace, with one (v, z) = where they lived or came from"""
    F = P[n].get("f", [])
    for f in F:
        m = re.match(rf"(?:pravděpodobně )?\* (?:asi )?[\d./ ]+(?:\(\?\) )?({PLACE})", f)
        if m: return m.group(1)
    for f in F:
        if re.match(r"(dcera|syn|×|vdova|manžel|děti|\d)", f): continue
        m = re.search(rf"(?:^|[ ,])((?:ze?|ve?) {PLACE})", f)
        if m: return m.group(1)
    return ""
def occupation(n):
    woman = n % 2 == 1 if n > 1 else P[n].get("sex") == "F" or isinstance(ORIG[1], int) and ORIG[1] > 1 and ORIG[1] % 2 == 1
    for f in P[n].get("f", []):
        if re.match(r"(dcera|syn|×|vdova|manžel|bratr|\*)", f) or "snad" in f: continue
        for p in OCC:
            if re.search(rf"\b{p}\b(?! \(\?\))", f) and (not woman or p in FEMALE): return p
    return ""
def years(n):
    y = (P[n].get("y") or "").replace(" (?)", "")
    y = re.sub(r"(\d{4}) – (\d{4})", r"\1–\2", y.replace(" – ?", ""))
    return "* " + y if re.fullmatch(r"(asi )?\d{4}", y) else y
THIS_YEAR = datetime.date.today().year
def living(n):
    """the note says so, or no death is known and the person was born less than 100 years ago (or has no year and is close to the root)"""
    y = P[n].get("y") or ""; born = re.search(r"\d{4}", y)
    if re.search(r"[Žž]ij", P[n].get("note") or ""): return True
    if re.search(r"–|†", y) or any(f.startswith("†") for f in P[n].get("f", [])): return False
    return int(born.group()) > THIS_YEAR - 100 if born else n < 8

people = {}
for n in sorted(P):
    s = P[n]["n"]
    c = re.sub(r" alias .*| \([^)]*\)", "", s).split()
    o = {"given": c[0] if len(c) == 1 else " ".join(c[:-1]), "surname": "" if len(c) == 1 else c[-1], "years": years(n)}
    if not living(n):                                 # living people: name and year only
        o["occupation"], o["place"], o["facts"] = occupation(n), place(n), list(P[n].get("f", []))
        if P[n].get("note"): o["note"] = P[n]["note"]
    if "(?)" in s or P[n].get("st") == "prob": o["uncertain"] = True
    people[str(n)] = {k: v for k, v in o.items() if v}
def side(n, word):
    o = people.get(str(n), {})
    return [o.get("surname", "?"), " · ".join(x for x in (f"{word} {o.get('given', '')}".strip(), re.sub(r"^(ze?|ve?) ", "", o.get("place", ""))) if x)]
count = len(P) - 1
w, h = (700, 500) if count <= 130 else (1000, 700) if count <= 250 else (1200, 900)
out = {"title": L["title"].format(name=re.sub(r" \(.*", "", P[1]["n"])), "width_mm": w, "height_mm": h, "theme": "classic", "lang": LANG,
       "sides": [side(4, L["grandfather"]), side(5, L["grandmother"]), side(6, L.get("grandfather_m", L["grandfather"])), side(7, L.get("grandmother_m", L["grandmother"]))],
       "people": people, "duplicates": {str(a): back[h] for a, h in alias.items() if h in back}}
if SIB:
    out["siblings"] = []
    for s in SIB:
        m = re.match(r"(.+?)\s+(\S+)\s+(\*.*)$", s) or sys.exit(f'--siblings: write each as "Given Surname * 2010", got "{s}"')
        out["siblings"].append({"given": m.group(1), "surname": m.group(2), "years": m.group(3)})
    del people["1"]
    out["title"] = L["title"].format(name=" & ".join(s["given"] for s in out["siblings"]))
mf = os.path.join(ROOT, "data", "mista.json")
if os.path.exists(mf):
    try:
        with open(mf, encoding="utf-8") as fh: mista = json.load(fh)
    except (UnicodeDecodeError, json.JSONDecodeError) as e:
        sys.exit(f"{mf} is not valid JSON: {e}")
    num = lambda x: isinstance(x, (int, float)) and not isinstance(x, bool)
    pl = {k: {"lat": v["lat"], "lon": v["lon"], **({"re": v["re"]} if v.get("re") else {})} for k, v in (mista.items() if isinstance(mista, dict) else ())
          if isinstance(v, dict) and num(v.get("lat")) and num(v.get("lon")) and not v.get("hypoteza")}
    if pl: out["places"] = pl
os.makedirs(os.path.dirname(os.path.abspath(OUT)), exist_ok=True)
tools.write_text(OUT, json.dumps(out, ensure_ascii=False, indent=1))
base = os.path.splitext(OUT)[0]
for a, b in (("pribeh.md", "_story.md"), ("zajimavosti.md", "_facts.md")):
    f = os.path.join(ROOT, "data", a)
    if not os.path.exists(f) or os.path.exists(base + b): continue
    with open(f, encoding="utf-8") as fh: text = fh.read()
    if re.sub(r"(?s:<!--.*?-->)|(?m:^#[^\n]*$)|\{\}|\s", "", text):
        tools.write_text(base + b, text); print("copied", a, "->", os.path.basename(base + b))
print(OUT, "| ancestors", count, "| duplicates", len(alias), "| generations", max(n.bit_length() for n in P) - 1)
