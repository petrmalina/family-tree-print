#!/usr/bin/env python3
"""Drafts a tree definition from a GEDCOM file (export from MyHeritage, Ancestry, Gramps, FamilySearch and others).
  python from_gedcom.py <file.ged>                              lists the people and their ids
  python from_gedcom.py <file.ged> <person> <output.json>       person = id (I12) or a part of the name
  python from_gedcom.py <file.ged> <person> <person2> <output.json>     two siblings share one tree
  options: --generations 8 (only that many generations)   --lang de (language of the labels)   --force (overwrite the output)
           --encoding cp1250 (only when the names in the list come out with wrong letters)
The result is a draft: read it, shorten long captions and fill in the title and the family descriptions."""
import argparse, datetime, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tools
from definition import load_labels

ap = argparse.ArgumentParser(usage=__doc__, add_help=True)
ap.add_argument("arg", nargs="+")
ap.add_argument("--generations", type=int, default=99)
ap.add_argument("--lang", default="en")
ap.add_argument("--force", action="store_true")
ap.add_argument("--encoding")
A = ap.parse_intermixed_args()
GEN, LANG, arg = A.generations, A.lang, A.arg
if len(arg) not in (1, 3, 4) or GEN < 1: sys.exit(__doc__)
L = load_labels(LANG)
if len(arg) > 1 and os.path.exists(arg[-1]) and not A.force:
    sys.exit(f"{arg[-1]} already exists (perhaps edited by hand). Pass --force to overwrite it.")

CENTRAL = ("cs", "sk", "pl", "hu", "sl", "hr")         # languages written in Windows-1250
CENTRAL_NAMES = ("CZECH", "SLOVAK", "POLISH", "HUNGARIAN", "SLOVENIAN", "SLOVENE", "CROATIAN")

def decode(raw, lang="en", encoding=None):
    """text of a GEDCOM file: --encoding, the byte order mark, UTF-8, then the 8-bit code page of the file's
    language (its LANG header, else --lang); UTF-8 is tried first whatever the CHAR header says"""
    if encoding: return raw.decode(encoding, "replace")
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff"): return raw.decode("utf-16")
    head = raw[:4000].upper()
    if re.search(rb"\n\s*1\s+CHAR\s+ANSEL", head):
        print("Warning: the file uses the old ANSEL encoding; letters with accents may come out wrong. Export it again as UTF-8 if you can.")
    try: return raw.decode("utf-8-sig")
    except UnicodeError: pass
    m = re.search(rb"\n\s*1\s+LANG\s+(\w+)", head)
    if m: central = m.group(1).decode("ascii", "replace") in CENTRAL_NAMES
    elif lang != "en": central = lang in CENTRAL
    else: central = bool(re.search(rb"BOHEMIA|MORAVIA|CZECH|SLOVAKIA|SLOVENSKO|POLAND|POLSKA|HUNGARY|MAGYARORSZ", raw.upper()))   # places in the file
    for enc in ("cp1250", "cp1252") if central else ("cp1252", "cp1250"):
        try: txt = raw.decode(enc)
        except UnicodeError: continue
        if not central and lang == "en":
            print(f"Note: the file is not UTF-8; read as {enc} (Western European). If names come out with wrong letters, "
                  "pass --encoding cp1250 (Central European) or --lang of the family's language.")
        return txt
    return raw.decode("latin-1")

try:
    with open(arg[0], "rb") as f: txt = decode(f.read(), LANG, A.encoding)
except OSError as e:
    sys.exit(f"Cannot read {arg[0]}: {e.strerror}")
except LookupError:
    sys.exit(f"Unknown encoding {A.encoding}.")
INDI, FAM, path, rec = {}, {}, [], None
for line in txt.splitlines():
    m = re.match(r"\s*(\d+)\s+(?:(@[^@]+@)\s+)?(\S+)\s?(.*)", line)
    if not m: continue
    lvl, xref, tag, val = int(m.group(1)), m.group(2), m.group(3).upper(), m.group(4).strip()
    if lvl == 0:
        rec = {"INDI": INDI, "FAM": FAM}.get(tag, {}).setdefault(xref, {}) if xref else None
        path = []
        continue
    if rec is None: continue
    path = path[:lvl - 1] + [tag]
    rec.setdefault(".".join(path), val)              # the first occurrence wins (main name, first family of the parents)

def year(d):
    m = re.search(r"\b(\d{4})\b", d or "")
    if not m: return ""
    return ("c. " if re.match(r"\s*(ABT|EST|CAL|BEF|AFT|BET)", d.upper()) else "") + m.group(1)
def names(i):
    n = INDI[i].get("NAME", "")
    m = re.match(r"([^/]*)/([^/]*)/", n)
    given, sur = (m.group(1).strip(), m.group(2).strip()) if m else (n.strip(), "")
    return given or INDI[i].get("NAME.GIVN", ""), sur or INDI[i].get("NAME.SURN", "")
def full(i): return " ".join(x for x in names(i) if x)

if len(arg) == 1:
    for i in INDI:
        print(i.strip("@"), "|", full(i), "|", year(INDI[i].get("BIRT.DATE")), "|", "has parents" if INDI[i].get("FAMC") in FAM else "")
    sys.exit()

def find(q):
    who = [i for i in INDI if i.strip("@").lower() == q.strip("@").lower()] or [i for i in INDI if q.lower() in full(i).lower()]
    if len(who) != 1:
        sys.exit(f"Cannot identify '{q}': " + (", ".join(f"{i.strip('@')} {full(i)} {year(INDI[i].get('BIRT.DATE'))}" for i in who[:30]) or "nobody like that"))
    return who[0]
roots = [find(q) for q in arg[1:-1]]
if len(roots) == 2 and (INDI[roots[0]].get("FAMC") != INDI[roots[1]].get("FAMC") or INDI[roots[0]].get("FAMC") not in FAM): sys.exit("The two people do not have the same parents.")

NOW = datetime.date.today().year
def person(i, n):
    d = INDI[i]; given, sur = names(i)
    if not given and not sur: given = "?"             # a person recorded without a name
    born, died = year(d.get("BIRT.DATE") or d.get("BAPM.DATE") or d.get("CHR.DATE")), year(d.get("DEAT.DATE") or d.get("BURI.DATE"))
    living = "DEAT" not in d and "BURI" not in d and (int(born[-4:]) > NOW - 100 if born else n < 8)
    o = {"given": given, "surname": sur, "years": f"{born}–{died[-4:]}" if born and died else "* " + born if born else "† " + died if died else ""}
    if not living:                                    # living people: name and year only
        o["occupation"] = d.get("OCCU", "")
        o["place"] = (d.get("BIRT.PLAC") or d.get("BAPM.PLAC") or d.get("CHR.PLAC") or "").split(",")[0].strip()
    return {k: v for k, v in o.items() if v}

people, dup, seen, queue = {}, {}, {}, [(1, roots[0])]
while queue:                                          # generation by generation, so the main occurrence is the one closer to the root
    n, i = queue.pop(0)
    if i in seen:
        if seen[i] != 1: dup[str(n)] = seen[i]          # someone who is their own ancestor (a loop in the file) is left out
        continue
    seen[i] = n
    people[str(n)] = person(i, n)
    f = FAM.get(INDI[i].get("FAMC"), {})
    if n.bit_length() <= GEN:
        queue += [(2 * n + k, f[t]) for k, t in enumerate(("HUSB", "WIFE")) if f.get(t) in INDI]

real = len(people) - 1
for n in (2, 3):                                      # the tree needs both parents of person 1
    people.setdefault(str(n), {"given": "?"})

def side(n, word):
    o = people.get(str(n), {})
    return [o.get("surname", "?"), " · ".join(x for x in (f"{word} {o.get('given', '')}".strip(), o.get("place", "")) if x)]
count = len(people) - 1
w, h = (700, 500) if count <= 130 else (1000, 700) if count <= 250 else (1200, 900)
out = {"title": L["title"].format(name=" & ".join(names(r)[0] for r in roots) if len(roots) == 2 else full(roots[0])),
       "width_mm": w, "height_mm": h, "theme": "classic", "lang": LANG,
       "sides": [side(4, L["grandfather"]), side(5, L["grandmother"]), side(6, L.get("grandfather_m", L["grandfather"])), side(7, L.get("grandmother_m", L["grandmother"]))],
       "people": people, "duplicates": dup}
if len(roots) == 2:
    out["siblings"] = [person(r, 1) for r in roots]; del people["1"]
os.makedirs(os.path.dirname(os.path.abspath(arg[-1])), exist_ok=True)
tools.write_text(arg[-1], json.dumps(out, ensure_ascii=False, indent=1))
long = [f"{n} {o[k]}" for n, o in people.items() for k in ("occupation", "place") if len(o.get(k, "")) > 22]
print(arg[-1], "| ancestors", real, "| duplicates", len(dup), "| generations", max(int(n).bit_length() for n in people) - 1)
if long: print("Long captions to shorten:", "; ".join(long[:20]))
