"""The tree definition (JSON, described in SKILL.md), themes, fonts and labels: reading and checking.
No side effects on import, so the converters and the tests can use it; treedata.py loads the definition of a drawing run."""
import json, os, re, sys

SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
THEMES = os.path.join(SKILL, "themes")
TEXT_FIELDS = ("given", "surname", "years", "occupation", "place", "note")
HEX = re.compile(r"#[0-9a-fA-F]{6}")
# theme values that are mixed with other colours, so they must be #rrggbb (others may be any SVG colour without quotes)
MIXED = ("glint", "families", "grass")


def read_json(path, what):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        sys.exit(f"{what} not found: {path}")
    except (UnicodeDecodeError, json.JSONDecodeError) as e:
        sys.exit(f"{what} {path} is not valid JSON (UTF-8): {e}")


def _number(k):
    try:
        n = int(k)
    except (TypeError, ValueError):
        return None
    return n if n >= 1 and str(n) == str(k).strip() else None


def _text(v):
    """numbers become text; line breaks and repeated spaces become one space"""
    if isinstance(v, (int, float)) and not isinstance(v, bool): v = f"{v:g}"
    return re.sub(r"\s+", " ", v).strip() if isinstance(v, str) else v


def normalize(cfg):
    """converts what can be converted safely: numbers in text fields to text, whitespace in text to single spaces"""
    for o in list((cfg.get("people") or {}).values()) + list(cfg.get("siblings") or []):
        if isinstance(o, dict):
            for k in TEXT_FIELDS:
                if k in o: o[k] = _text(o[k])
    for k in ("title", "note", "booklet_title"):
        if k in cfg: cfg[k] = _text(cfg[k])
    return cfg


def validate(cfg):
    """list of problems in a (normalized) tree definition; empty when it can be drawn"""
    if not isinstance(cfg, dict): return ["the file must hold one JSON object { ... }"]
    errors = []
    people = cfg.get("people")
    if not isinstance(people, dict): return errors + ['"people" is missing or is not an object {"1": {...}, "2": {...}}']
    O = {}
    for k, o in people.items():
        n = _number(k)
        if n is None: errors.append(f'people: "{k}" is not an ancestor number (1, 2, 3, ...)'); continue
        if n in O: errors.append(f'people: number {n} is listed twice'); continue
        if not isinstance(o, dict): errors.append(f"person {n}: must be an object {{...}}"); continue
        O[n] = o
    SAME = {}
    dup = cfg.get("duplicates", {})
    if not isinstance(dup, dict): errors.append('duplicates: must be an object {"second number": first number}'); dup = {}
    for a, h in dup.items():
        if _number(a) is None or _number(h) is None: errors.append(f"duplicates {a} -> {h}: both must be ancestor numbers"); continue
        SAME[int(a)] = int(h)
    sib = cfg.get("siblings") or []
    if not isinstance(sib, list) or sib and (len(sib) != 2 or not all(isinstance(s, dict) for s in sib)):
        errors.append("siblings: either two siblings [{...}, {...}] or nothing"); sib = []
    if sib and 1 not in O: O[1] = sib[0]

    sides = cfg.get("sides")
    if not (isinstance(sides, list) and len(sides) == 4 and all(isinstance(s, list) and len(s) == 2 and all(isinstance(x, str) for x in s) for s in sides)):
        errors.append('sides: expected four ["family", "description"] pairs')
    if not isinstance(cfg.get("title"), str) or not cfg.get("title"): errors.append("title is missing")
    for k in ("width_mm", "height_mm"):
        if k in cfg and not (isinstance(cfg[k], (int, float)) and not isinstance(cfg[k], bool) and cfg[k] >= 100):
            errors.append(f"{k}: a number of millimetres, at least 100")
    for n, o in [(n, o) for n, o in sorted(O.items()) if not (sib and n == 1)] + [(f"sibling {i + 1}", s) for i, s in enumerate(sib)]:
        bad = [k for k in TEXT_FIELDS if k in o and not isinstance(o[k], str)]
        if bad: errors.append(f"person {n}: {', '.join(bad)} must be text")
        elif not (o.get("given") or o.get("surname")): errors.append(f"person {n}: needs a given name or a surname (an unknown one can be \"?\")")
        if "facts" in o and not (isinstance(o["facts"], list) and all(isinstance(x, str) for x in o["facts"])): errors.append(f"person {n}: facts must be a list of texts")
    if 1 not in O: errors.append("person 1 (whose tree it is) is missing")
    for n, who in ((2, "father"), (3, "mother")):
        if n not in O: errors.append(f"person {n} (the {who} of person 1) is missing; the tree needs both parents, an unknown one can be just {{\"given\": \"?\"}}")
    for n in sorted(set(O) | set(SAME)):
        if n > 1 and n // 2 not in O: errors.append(f"person {n}: their child {n // 2} is missing")
    for a, h in SAME.items():
        if a in O or h not in O or h == 1: errors.append(f"duplicates {a} -> {h}: {a} must not be in people, {h} must be (and must not be 1)")
        if any(m in O or m in SAME for m in (2 * a, 2 * a + 1)): errors.append(f"duplicates {a}: list the ancestors only under the main occurrence {h}")
    for k in ("labels", "colors", "places"):
        if k in cfg and not isinstance(cfg[k], dict): errors.append(f"{k}: must be an object {{...}}")
    for k, v in (cfg.get("labels") if isinstance(cfg.get("labels"), dict) else {}).items():
        if not isinstance(v, str): errors.append(f"labels.{k}: must be text")
    errors += [f"colors.{e}" for e in theme_problems(cfg.get("colors") if isinstance(cfg.get("colors"), dict) else {})]
    for nm, e in (cfg.get("places") if isinstance(cfg.get("places"), dict) else {}).items():
        if not isinstance(e, dict): errors.append(f"places.{nm}: must be an object {{\"lat\": .., \"lon\": ..}}"); continue
        if ("lat" in e) != ("lon" in e) or "lat" in e and not all(isinstance(e[c], (int, float)) for c in ("lat", "lon")):
            errors.append(f"places.{nm}: needs both lat and lon as numbers")
        elif "lat" in e and not (-85 <= e["lat"] <= 85 and -180 <= e["lon"] <= 180): errors.append(f"places.{nm}: lat -85..85, lon -180..180")
        if e.get("re"):
            try: re.compile(e["re"])
            except (re.error, TypeError) as x: errors.append(f"places.{nm}: re is not a valid regular expression ({x})")
    return errors


def theme_problems(t):
    """colours that would break the drawing: quotes or angle brackets anywhere, not #rrggbb where colours are mixed"""
    errors = []
    def walk(k, v):
        if isinstance(v, (list, tuple)):
            for x in v: walk(k, x)
        elif isinstance(v, str):
            if re.search(r"[\"'<>&;{}]", v): errors.append(f"{k}: {v!r} is not a colour")
            elif k in MIXED and not HEX.fullmatch(v): errors.append(f"{k}: {v!r} must be #rrggbb")
    for k, v in t.items():
        if k not in ("description", "font", "leaf", "box_style", "frame"): walk(k, v)
    return errors


def theme_names(): return sorted(x[:-5] for x in os.listdir(THEMES) if x.endswith(".json"))


def load_theme(name, here, overrides=None):
    """theme `name` (a bundled one, or a path to a JSON file, also relative to `here`) on top of classic, then `overrides`"""
    f = next((p for p in (name, os.path.join(here, name)) if os.path.isfile(p)), os.path.join(THEMES, name + ".json"))
    if not os.path.isfile(f): sys.exit(f"Unknown theme {name}. Available: " + ", ".join(theme_names()))
    t = {**read_json(os.path.join(THEMES, "classic.json"), "Theme"), **read_json(f, "Theme"), **(overrides or {})}
    bad = theme_problems(t)
    if bad: sys.exit(f"Theme {name}: " + "; ".join(bad))
    t.setdefault("on_paper", t["ink"]); t.setdefault("muted_on_paper", None)
    return t


def load_labels(lang, overrides=None):
    langs = read_json(os.path.join(SKILL, "languages.json"), "Languages")
    if lang not in langs: sys.exit(f"Unknown language {lang}. Available: " + ", ".join(sorted(langs)))
    return {**langs["en"], **langs[lang], **(overrides or {})}


# ---------- fonts (bundled, embedded into the page, so nothing has to be installed) ----------
def _gyre(x): return dict(dir="tex-gyre", r=f"texgyre{x}-regular.otf", i=f"texgyre{x}-italic.otf", z=f"texgyre{x}-bold.otf", zi=f"texgyre{x}-bolditalic.otf")
FONTS = {"libertine": dict(dir="libertine", r="LinLibertine_R.otf", i="LinLibertine_RI.otf", z="LinLibertine_RZ.otf", zi="LinLibertine_RZI.otf", title="LinLibertine_DR.otf", jfix=True),
         **{x: _gyre(x) for x in ("pagella", "termes", "bonum", "schola", "adventor", "heros")}}


def load(path):
    """reads, normalizes and validates a definition; stops with all problems listed"""
    cfg = normalize(read_json(path, "Tree definition"))
    errors = validate(cfg)
    if errors: sys.exit(f"Problems in the tree definition {os.path.basename(path)}:\n  " + "\n  ".join(errors))
    cfg.setdefault("width_mm", 700); cfg.setdefault("height_mm", 500)
    return cfg
