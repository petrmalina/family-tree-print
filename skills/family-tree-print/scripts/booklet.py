#!/usr/bin/env python3
"""A4 booklet to go with the tree: title page with the tree, story, highlights, ancestors by generation and a map of places.
  python booklet.py <definition.json> [--no-map]      (or TREE=<definition.json> python booklet.py)
Optional inputs next to the definition: <definition>_story.md and <definition>_facts.md (plain Markdown: ## headings,
paragraphs, - lists; in a long story every ## chapter starts on a new page). People may carry "facts": ["...", ...] and "note". The map needs "places": {"Name": {"lat": .., "lon": .., "re": optional regex matching the place in the facts}}
in the definition and downloads a few OpenStreetMap tiles (cached in ~/.cache/family-tree-print)."""
import base64, html, http.client, io, math, os, re, shutil, sys, tempfile, time, urllib.error, urllib.request
from PIL import Image, ImageEnhance, ImageOps
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
_args = [a for a in sys.argv[1:] if not a.startswith("-")]
if [a for a in sys.argv[1:] if a.startswith("-") and a != "--no-map"] or len(_args) > 1: sys.exit(__doc__)
if _args: os.environ["TREE"] = _args[0]
from treedata import O, SAME, CFG, NAME, DIR, THEME as T, LABELS as L, LANG, font_file
import textfmt, tools

INK, PAPER = T["ink"], T["paper"]
FAM = dict(zip((4, 5, 6, 7), (f[1] for f in T["families"])))
def family(n):
    while n > 7: n //= 2
    return {2: 4, 3: 6}.get(n, n)

def typo(t): return textfmt.typo(t, LANG)

def read(suffix):
    f = os.path.join(DIR, f"{NAME}_{suffix}.md")
    if not os.path.exists(f): return ""
    with open(f, encoding="utf-8") as fh: return textfmt.md(fh.read(), LANG)

def full(n): return " ".join(x for x in (O[n].get("given", ""), O[n].get("surname", "")) if x)

def ancestors():
    o, gens = [], {}
    for n in sorted(O):
        if n > 1: gens.setdefault(n.bit_length() - 1, []).append(n)
    for g, ns in sorted(gens.items()):
        title = {1: L["parents"], 2: L["grandparents"], 3: L["great_grandparents"]}.get(g) or L["generation"].replace("{n}", str(g))
        o.append(f'<h3 class="gen">{html.escape(title)} <span>{len(ns)} / {2 ** g}</span></h3><div class="people">')
        for n in ns:
            p = O[n]; line = ", ".join(x for x in (p.get("occupation"), p.get("place")) if x)
            facts = "".join(f'<p class="f">{typo(f)}</p>' for f in p.get("facts", []))
            note = f'<p class="f note">{typo(p["note"])}</p>' if p.get("note") else ""
            o.append(f'<div class="p"><p><span class="no" style="background:{FAM[family(n)]}">{n}</span> <b>{typo(full(n))}</b>{" ?" if p.get("uncertain") else ""} '
                     f'<span class="y">{typo(p.get("years", ""))}</span></p>' + (f'<p class="f">{typo(line)}</p>' if line and not facts else "") + facts + note + "</div>")
        o.append("</div>")
    if SAME:
        o.append('<p class="dup">' + " · ".join(f"{a} = {h} {typo(full(h))}" for a, h in sorted(SAME.items())) + "</p>")
    return "".join(o)

# ---------- map ----------
CACHE = os.path.join(os.environ.get("XDG_CACHE_HOME") or os.path.join(os.path.expanduser("~"), ".cache"), "family-tree-print", "tiles")
MAX_TILES = 60                                           # a map for one booklet, not a bulk download (OSM tile usage policy)
class NoMap(Exception): pass
def tile(z, x, y):
    x %= 2 ** z                                          # across the date line the map wraps around
    if not 0 <= y < 2 ** z: return Image.new("RGB", (256, 256), "#aad3df")       # beyond the poles: sea colour
    fn = os.path.join(CACHE, str(z), str(x), f"{y}.png")
    if os.path.exists(fn):
        try:
            with Image.open(fn) as im: return im.convert("RGB")
        except OSError: os.remove(fn)                    # a broken tile from an earlier run: download it again
    req = urllib.request.Request(f"https://tile.openstreetmap.org/{z}/{x}/{y}.png", headers={"User-Agent": "family-tree-print/1.0 (+https://github.com/petrmalina/family-tree-print)"})
    try:
        data = urllib.request.urlopen(req, timeout=30).read()
        im = Image.open(io.BytesIO(data)); im.load()
    except (urllib.error.URLError, http.client.HTTPException, OSError, ValueError) as e:
        raise NoMap(f"map tile {z}/{x}/{y} could not be downloaded ({e})")
    os.makedirs(os.path.dirname(fn), exist_ok=True)
    tools.write_bytes(fn, data)
    time.sleep(.6)                                       # be gentle to the volunteer-run tile server
    return im.convert("RGB")
def px(lat, lon, z):
    s = 256 * 2 ** z
    return (lon + 180) / 360 * s, (1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * s

def places():
    out = []
    for nm, e in CFG.get("places", {}).items():
        if "lat" not in e: continue
        rx = re.compile(e["re"] if e.get("re") else r"(?<!\w)" + re.escape(nm) + r"(?!\w)")
        who = [n for n in sorted(O) if n > 1 and rx.search(" ".join([O[n].get("place", "")] + O[n].get("facts", [])))]
        if who: out.append(dict(n=nm, lat=e["lat"], lon=e["lon"], who=who))
    return sorted(out, key=lambda m: -len(m["who"]))

def map_html(pl, width_mm=168):
    lat0, lat1 = min(m["lat"] for m in pl), max(m["lat"] for m in pl); lon0, lon1 = min(m["lon"] for m in pl), max(m["lon"] for m in pl)
    for z in range(13, 3, -1):
        (x0, y0), (x1, y1) = px(lat1, lon0, z), px(lat0, lon1, z)
        if x1 - x0 <= 860 and y1 - y0 <= 600: break
    x0, y0, x1, y1 = x0 - 46, y0 - 46, x1 + 46, y1 + 46
    if x1 - x0 < 620: d = (620 - (x1 - x0)) / 2; x0 -= d; x1 += d
    if (y1 - y0) < (x1 - x0) * .6: d = ((x1 - x0) * .6 - (y1 - y0)) / 2; y0 -= d; y1 += d
    W, H = int(x1 - x0), int(y1 - y0)
    tiles = (int(x1 // 256) - int(x0 // 256) + 1) * (int(y1 // 256) - int(y0 // 256) + 1)
    if tiles > MAX_TILES: raise NoMap(f"the places are too far apart for one map ({tiles} tiles, at most {MAX_TILES})")
    im = Image.new("RGB", (W, H))
    for tx in range(int(x0 // 256), int(x1 // 256) + 1):
        for ty in range(int(y0 // 256), int(y1 // 256) + 1):
            im.paste(tile(z, tx, ty), (int(tx * 256 - x0), int(ty * 256 - y0)))
    im = ImageEnhance.Contrast(Image.blend(ImageOps.colorize(ImageOps.grayscale(im), "#4a3a2a", "#fbf6e8"), im, .28)).enhance(1.08)
    buf = io.BytesIO(); im.save(buf, "JPEG", quality=88)
    k = width_mm / W; r = 2.3 / k
    at = [[a - b for a, b in zip(px(m["lat"], m["lon"], z), (x0, y0))] for m in pl]
    goal = [[x, y - 1.25 * r] for x, y in at]; pos = [list(q) for q in goal]
    for _ in range(300):                                 # overlapping markers push each other away; a thin line leads back to the place
        for i in range(len(pos)):
            for j in range(i + 1, len(pos)):
                dx, dy = pos[j][0] - pos[i][0], pos[j][1] - pos[i][1]; d = math.hypot(dx, dy) or .01
                if d < 2.15 * r:
                    q = (2.15 * r - d) / 2 / d
                    pos[i][0] -= dx * q; pos[i][1] -= dy * q; pos[j][0] += dx * q; pos[j][1] += dy * q
        for p, q in zip(pos, goal):
            p[0] = min(max(p[0] + (q[0] - p[0]) * .02, r + 2), W - r - 2); p[1] = min(max(p[1] + (q[1] - p[1]) * .02, r + 2), H - r - 2)
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" style="width:{width_mm}mm"><image href="data:image/jpeg;base64,{base64.b64encode(buf.getvalue()).decode()}" width="{W}" height="{H}"/>']
    for (X, Y), (a, b) in zip(at, pos):
        s.append(f'<line x1="{X:.0f}" y1="{Y:.0f}" x2="{a:.0f}" y2="{b:.0f}" stroke="#3a2a1c" stroke-width="{.3 / k:.1f}"/><circle cx="{X:.0f}" cy="{Y:.0f}" r="{.6 / k:.1f}" fill="#3a2a1c"/>')
    for i, (m, (a, b)) in enumerate(zip(pl, pos), 1):
        fams = [family(n) for n in m["who"]]
        m["c"] = FAM[max(set(fams), key=fams.count)]
        s.append(f'<circle cx="{a:.0f}" cy="{b:.0f}" r="{r:.1f}" fill="{m["c"]}" stroke="#fbf6e8" stroke-width="{.35 / k:.1f}"/>'
                 f'<text x="{a:.0f}" y="{b + 1.05 / k:.0f}" font-size="{(3.1 if i < 100 else 2.6) / k:.1f}" text-anchor="middle" fill="#fff" font-weight="600">{i}</text>')
    rows = "".join(f'<tr><td><span class="no" style="background:{m["c"]}">{i}</span></td><td><b>{typo(m["n"])}</b></td><td>{typo(", ".join(full(n) for n in m["who"][:12]))}'
                   f'{" …" if len(m["who"]) > 12 else ""} <span class="y">({len(m["who"])})</span></td></tr>' for i, m in enumerate(pl, 1))
    return (f'<figure class="map">{"".join(s)}</svg><figcaption>{html.escape(L["osm"])}</figcaption></figure>'
            f'<table class="places"><tr><th></th><th>{html.escape(L["place"])}</th><th>{html.escape(L["who"])}</th></tr>{rows}</table>')

def tree_image():
    pdf = next((f for f in sorted(os.listdir(DIR), key=lambda f: os.path.getmtime(os.path.join(DIR, f)), reverse=True) if re.fullmatch(re.escape(NAME) + r"_[\d.]+x[\d.]+cm\.pdf", f)), None) or sys.exit("Run make.py (or tree.py) first: the cover shows the tree.")
    with tempfile.TemporaryDirectory(prefix="_cover_", dir=DIR) as d:
        tools.run(["pdftoppm", "-scale-to", "2400", "-jpeg", "-jpegopt", "quality=88", "-singlefile", os.path.join(DIR, pdf), os.path.join(d, "cover")], "Making the cover picture")
        with open(os.path.join(d, "cover.jpg"), "rb") as f: data = base64.b64encode(f.read()).decode()
    return f"data:image/jpeg;base64,{data}"

ACC, MUT = FAM[6], T["muted"]
CSS = "\n".join(tools.font_faces(font_file)) + f"""
@page {{ size: A4; margin: 22mm 21mm 24mm; @bottom-center {{ content: counter(page); font-family: 'Tree', serif; font-size: 10pt; color: {MUT} }} }}
@page :first {{ margin: 0; @bottom-center {{ content: none }} }}
html {{ font-family: 'Tree', serif; font-size: 11.2pt; line-height: 1.42; color: {INK}; -webkit-print-color-adjust: exact; print-color-adjust: exact }}
body {{ margin: 0; font-feature-settings: 'onum'; hyphens: auto; text-align: justify }}
.cover {{ height: 297mm; box-sizing: border-box; padding: 26mm 20mm 0; text-align: center; background: radial-gradient(ellipse at 50% 46%, {PAPER[0]} 0, {PAPER[1]} 65%, {PAPER[2]} 100%); page-break-after: always; position: relative; color: {T["on_paper"]} }}
.cover:before {{ content: ""; position: absolute; inset: 9mm; border: .5mm solid {T["on_paper"]}; outline: .15mm solid {T["on_paper"]}; outline-offset: -1.6mm }}
.cover .small {{ font-feature-settings: 'smcp'; letter-spacing: .14em; font-size: 13pt; opacity: .8 }}
.cover h1 {{ font-family: 'TreeTitle', serif; font-weight: 400; font-size: 32pt; line-height: 1.15; margin: 7mm 0 4mm; hyphens: none }}
.cover .sub {{ font-style: italic; font-size: 14pt; opacity: .85 }}
.cover img {{ width: 164mm; margin-top: 14mm; border: .2mm solid {T["bark"][1]}; box-shadow: 1mm 1.2mm 0 rgba(0,0,0,.18) }}
.cover .note {{ font-style: italic; font-size: 10pt; margin-top: 5mm; opacity: .8 }}
h1.part {{ font-family: 'TreeTitle', serif; font-weight: 400; font-size: 27pt; text-align: center; margin: 0 0 3mm; page-break-before: always; hyphens: none }}
h1.part + .rule {{ width: 34mm; height: .35mm; background: {T["bark"][1]}; margin: 0 auto 9mm }}
h2 {{ font-family: 'TreeTitle', serif; font-weight: 400; font-size: 19pt; color: {ACC}; margin: 9mm 0 2mm; text-align: left; hyphens: none; break-after: avoid }}
.story.long h2:not(:first-child) {{ break-before: page; margin-top: 0 }}
h3, h4 {{ font-size: 12.4pt; font-weight: 600; font-feature-settings: 'smcp', 'onum'; letter-spacing: .04em; margin: 6mm 0 1.2mm; text-align: left; hyphens: none; break-after: avoid }}
p {{ margin: 0 0 2.2mm; orphans: 2; widows: 2 }} ul {{ margin: 0 0 2.2mm; padding-left: 5mm }} li {{ margin-bottom: 1mm }}
h3.gen {{ font-size: 13pt; border-bottom: .2mm solid {T["bark"][0]}; padding-bottom: .8mm; margin: 7mm 0 2.5mm }} h3.gen span {{ font-weight: 400; color: {MUT}; font-size: 10pt; letter-spacing: 0 }}
.people {{ columns: 2; column-gap: 7mm; font-size: 9.6pt; line-height: 1.3; text-align: left; hyphens: manual }}
.p {{ break-inside: avoid; margin-bottom: 1.9mm }} .p p {{ margin: 0 }} .p b {{ font-weight: 600; font-size: 10.4pt }} .y {{ color: {MUT} }}
.f {{ padding-left: 6.2mm }} .note {{ font-style: italic; color: {MUT} }} .dup {{ font-size: 9pt; color: {MUT}; margin-top: 4mm; text-align: left }}
.no {{ display: inline-block; min-width: 4.6mm; height: 4.6mm; line-height: 4.6mm; padding: 0 .6mm; border-radius: 2.3mm; color: #fff; font-weight: 600; font-size: 8pt; text-align: center; font-feature-settings: 'lnum' }}
figure.map {{ margin: 0 0 6mm; break-inside: avoid }} figure.map svg {{ display: block; border: .25mm solid {INK} }} figure.map text {{ font-family: 'Tree', serif }}
figcaption {{ font-size: 8.6pt; font-style: italic; color: {MUT}; margin-top: 1.2mm; text-align: right }}
table.places {{ width: 100%; border-collapse: collapse; font-size: 9.6pt; line-height: 1.25; text-align: left; hyphens: manual }}
table.places th {{ text-align: left; font-weight: 600; font-feature-settings: 'smcp'; letter-spacing: .04em; border-bottom: .25mm solid {INK}; padding: 1mm 1.5mm }}
table.places td {{ padding: .9mm 1.5mm; border-bottom: .1mm solid {T["bark"][0]}; vertical-align: top }} table.places tr {{ break-inside: avoid }}
"""

story, facts = read("story"), read("facts")
pl = [] if "--no-map" in sys.argv else places()
try:
    mp = map_html(pl) if pl else ""
except NoMap as e:
    print(f"No map in the booklet: {e}."); mp = ""
parts = [(L["story"], f'<div class="story{" long" if len(story) > 6000 else ""}">{story}</div>') if story else None, (L["facts"], facts) if facts else None,
         (L["ancestors"], ancestors()), (L["map"], mp) if mp else None]
parts = [p for p in parts if p]
note = f'<p class="note">{typo(CFG["note"])}</p>' if CFG.get("note") else ""
cover = (f'<div class="cover"><p class="small">{html.escape(L["family_tree"])}</p><h1>{typo(CFG.get("booklet_title") or CFG["title"])}</h1>'
         f'<p class="sub">{" · ".join(html.escape(t) for t, _ in parts)}</p><img src="{tree_image()}">{note}</div>')
doc = (f'<!doctype html><html lang="{LANG}"><head><meta charset="utf-8"><title>{html.escape(CFG["title"])}</title><style>{CSS}</style></head><body>{cover}'
       + "".join(f'<h1 class="part">{html.escape(t)}</h1><div class="rule"></div>{b}' for t, b in parts) + "</body></html>")
h = os.path.join(DIR, f"_{NAME}_booklet.html"); pdf = os.path.join(DIR, f"{NAME}_booklet_A4.pdf")
tools.write_text(h, doc)
tools.print_pdf(h, pdf, "Printing the booklet to PDF")
pages = re.search(r"Pages:\s+(\d+)", tools.run(["pdfinfo", pdf], "Counting pages").stdout) if shutil.which("pdfinfo") else None
print(pdf, "|", pages.group(1) if pages else "?", "pages |", os.path.getsize(pdf) // 1000, "kB")
