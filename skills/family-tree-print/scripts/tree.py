#!/usr/bin/env python3
"""Illustrated tree of direct ancestors for large-format print (vector PDF, text converted to outlines).
  TREE=<definition.json> python tree.py [width_mm [bleed_mm [height_mm]]]
Without a size, the one from the definition is used. Output goes next to the definition file.
Up to 1 m of width the text in the boxes is enlarged.
Box positions are stored in <definition>_layout.json (computed by layout.py, no crossing branches). Keep it when you
only fix a name or a year; when an ancestor is added or removed, compute it again and look over the whole picture."""
import html, json, math, os, random, sys
from PIL import Image, ImageDraw, ImageFont
from shapely import Point, Polygon, box, contains_xy, prepare
from shapely.ops import unary_union
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from treedata import P, SAME, CFG, NAME as STROM, DIR, SIBLINGS as DETI2, THEME as T, LABELS, FONT, name as jmeno, years as roky, occupation as profese, place as misto, font_file
import tools

HERE = os.path.dirname(os.path.abspath(__file__))
VYSTUP = DIR
W, H = 1189.0, 841.0
SIR = float(sys.argv[1]) if len(sys.argv) > 1 else float(CFG["width_mm"])     # print width in mm
SPAD = float(sys.argv[2]) if len(sys.argv) > 2 else 0.0         # bleed in mm on each side
VYS = float(sys.argv[3]) if len(sys.argv) > 3 else float(CFG["height_mm"]) if len(sys.argv) < 2 else SIR * H / W     # different aspect ratio: the tree stays the same, the paper is extended
JNM = max(W / SIR, H / VYS)                                        # drawing units per 1 mm of paper
OKR, OKV = (SIR * JNM - W) / 2, (VYS * JNM - H) / 2                # by how many units the paper is extended sideways and in height
MALY = SIR <= 1000                                                 # small print: larger and darker text in the boxes
PISMO = 1.2 if MALY else 1.0
DROBNE = T["muted_small_print"] if MALY else T["muted"]
DROBNE_P = T["muted_on_paper"] or DROBNE                         # small text printed directly on the paper
DETI = bool(DETI2)                                       # two boxes at the bottom (siblings), otherwise one
Z = min(2.4, max(.8, (243 / len(P)) ** .5))                       # box scale: the fewer ancestors, the larger
ZZ = max(1.0, Z)
NAZ = f"{STROM}_{SIR / 10:g}x{VYS / 10:g}cm" + (f"_bleed_{SPAD:g}mm" if SPAD else "")
CX, CY, RX, RY = W / 2, 638.0, 527.0, 600.0
R = random.Random(2013)
gen = lambda n: n.bit_length() - 1

# ---------- people: key = ancestor number; alias (the same ancestor a second time) = negative number ----------
UZLY = {n: n for n in P if n != 1}
for a, h in SAME.items():
    UZLY[a] = h
def rodice(n):
    return [p for p in (2 * n, 2 * n + 1) if p in UZLY]
DET = {n: n // 2 for n in UZLY}
KONCE = {}
def konce(n):
    if n not in KONCE:
        r = rodice(n)
        KONCE[n] = sum(map(konce, r)) if r else 1
    return KONCE[n]
konce(1)
HL = {}
def hl(n):
    r = rodice(n)
    HL[n] = max(map(hl, r)) if r else gen(n)
    return HL[n]
hl(1)
def rod(n):
    while n > 7:
        n //= 2
    return {2: 4, 3: 6}.get(n, n)
LINIE, _n = [], 1                         # surname line of the tree's person (the father, or the mother the surname was inherited from)
while True:
    _k = [p for p in rodice(_n) if p not in SAME and P[p]["n"].replace(" (?)", "").split()[-1][:4] == P[1]["n"].split()[-1][:4]]
    if not _k: break
    _n = _k[0]; LINIE.append(_n)
MALINY_JSOU = bool(CFG.get("raspberries"))            # decoration: raspberries on the branches of the surname line

# ---------- box size by generation ----------
VEL = {1: (34, 21.5), 2: (30, 19.5), 3: (27.5, 18), 4: (24, 16), 5: (22, 15), 6: (20.5, 14.2)}
def meritko(n):
    return min(Z, 50 / VEL.get(gen(n), (19.2, 13.4))[0]) if Z > 1 else Z
def vel(n):
    z = meritko(n)
    if n in SAME:
        return 17.0 * z, 10.5 * z
    a, b = VEL.get(gen(n), (19.2, 13.4))
    a, b = a * z, b * z
    radku = 1 + bool(jmeno(n)[1]) + bool(roky(n)) + bool(profese(n)) + bool(misto(n))
    k = {1: .70, 2: .78, 3: .87, 4: .95, 5: 1}[radku] if gen(n) > 3 else 1
    return a * (0.5 + 0.5 * k), b * k

# ---------- layout: fan + relaxing the overlaps ----------
HLOUBKA = max(HL.values())
RHO = [(1 - .9 ** g) / (1 - .9 ** max(HLOUBKA, 6)) for g in range(HLOUBKA + 1)]
ROZSAH = 192 if len(P) > 150 else 172 if len(P) > 60 else 150     # spread of the crown in degrees
def vychozi():
    por = []
    def jdi(n):
        r = rodice(n)
        if not r:
            por.append(n)
        for p in r:
            jdi(p)
    jdi(1)
    vaha = {n: 1.0 + max(0, 8 - gen(n)) * 0.16 for n in por}
    cel = sum(vaha.values())
    uhel, s = {}, 0
    for n in por:
        uhel[n] = math.radians(90 + ROZSAH / 2 - ROZSAH * (s + vaha[n] / 2) / cel)
        s += vaha[n]
    poz = {}
    def ang(n):
        r = rodice(n)
        if r:
            for p in r:
                ang(p)
            uhel[n] = sum(uhel[p] for p in r) / len(r) * .6 + .4 * sum(uhel[k] * vaha[k] for k in por if je_pod(k, n)) / sum(vaha[k] for k in por if je_pod(k, n))
    ang(1)
    for n in UZLY:
        g, D = gen(n), HL[n]
        cil = RHO[D] + 0.85 * (1.0 - RHO[D])
        rho = RHO[g] * cil / RHO[D]
        rho = RHO[g] + (rho - RHO[g]) * min(1, g / 4)
        poz[n] = [CX + rho * RX * math.cos(uhel[n]), CY - rho * RY * math.sin(uhel[n])]
    return poz
def je_pod(k, n):
    while k > n:
        k //= 2
    return k == n

def krivka(A, Ta, B, Tb, m=18):
    d = math.dist(A, B) * .38
    p1 = (A[0] + Ta[0] * d, A[1] + Ta[1] * d); p2 = (B[0] - Tb[0] * d, B[1] - Tb[1] * d)
    o = []
    for i in range(m + 1):
        t = i / m; u = 1 - t
        o.append((u**3 * A[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t**3 * B[0],
                  u**3 * A[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t**3 * B[1]))
    return o
def norm(x, y):
    l = math.hypot(x, y) or 1
    return x / l, y / l
KOREN = (CX, CY + 8)
def tecna(poz, n):
    c = poz[n // 2] if n // 2 in poz and n > 3 else KOREN
    p = poz[n]
    a = norm(p[0] - c[0], p[1] - c[1])
    r = rodice(n)
    if not r:
        o = norm(p[0] - CX, p[1] - CY)
        return norm(a[0] + .5 * o[0], a[1] + .5 * o[1])
    q = [sum(poz[k][i] for k in r) / len(r) for i in (0, 1)]
    b = norm(q[0] - p[0], q[1] - p[1])
    return norm(a[0] + b[0], a[1] + b[1])
def hrana(poz, n, m=18):
    if n in (2, 3):
        s = -1 if n == 2 else 1
        return krivka((CX + s * 20, CY + 18), (s * .12, -1), poz[n], tecna(poz, n), m)
    c = n // 2
    return krivka(poz[c], tecna(poz, c), poz[n], tecna(poz, n), m)

def uvolni(poz):
    cil = {n: tuple(p) for n, p in poz.items()}
    ids = list(poz)
    V = {n: vel(n) for n in ids}
    KOL = 1500
    for it in range(KOL):
        sila = {n: [0.0, 0.0] for n in ids}
        for i, a in enumerate(ids):
            xa, ya = poz[a]; a1, b1 = V[a]
            for b in ids[i + 1:]:
                dy = poz[b][1] - ya
                if dy > 50 * ZZ or dy < -50 * ZZ: continue
                dx = poz[b][0] - xa
                if dx > 80 * ZZ or dx < -80 * ZZ: continue
                A, B = a1 + V[b][0] + 4, b1 + V[b][1] + 4.5
                q = math.sqrt((dx / A) ** 2 + (dy / B) ** 2) or .01
                if q < 1:
                    k = (1 - q) * .5
                    ux, uy = dx / q * k, dy / q * k
                    if abs(dx) + abs(dy) < .5: ux += R.uniform(-1, 1)
                    sila[a][0] -= ux; sila[a][1] -= uy; sila[b][0] += ux; sila[b][1] += uy
        if it % 3 == 0 and it > 60:
            hr = [(n, hrana(poz, n, 8)) for n in ids]
            for n, c in hr:
                w = sirka(n) / 2
                for m in ids:
                    if m == n or m == n // 2: continue
                    x, y = poz[m]; A, B = V[m][0] + w + 1.5, V[m][1] + w + 1.5
                    if abs(c[4][0] - x) > 130 or abs(c[4][1] - y) > 130: continue
                    for px, py in c[1:-1]:
                        dx, dy = x - px, y - py
                        q = math.sqrt((dx / A) ** 2 + (dy / B) ** 2) or .01
                        if q < 1:
                            k = (1 - q) * .55
                            sila[m][0] += dx / q * k; sila[m][1] += dy / q * k
                            for z, f in ((n, .5), (n // 2, .25)):
                                if z in sila:
                                    sila[z][0] -= dx / q * k * f; sila[z][1] -= dy / q * k * f
        tah = .012 * (1 - it / KOL) + .0015
        for n in ids:
            x, y = poz[n]; f = sila[n]
            f[0] += (cil[n][0] - x) * tah; f[1] += (cil[n][1] - y) * tah
            # cohesion with the child
            c = poz[n // 2] if n > 3 else KOREN
            d = math.dist((x, y), c); chci = (66 if gen(n) < 4 else 60) * ZZ
            if d > chci * 1.35:
                k = (d - chci * 1.35) / d * .05
                f[0] += (c[0] - x) * k; f[1] += (c[1] - y) * k
            s = math.hypot(*f); lim = 4.0
            if s > lim: f[0] *= lim / s; f[1] *= lim / s
            x += f[0]; y += f[1]
            a, b = V[n]
            poz[n] = [min(max(x, 34 + a), W - 34 - a), min(max(y, 33 + b), 716 - b)]
            if n > 3 and abs(poz[n][0] - CX) < 105 + a and poz[n][1] > 578 - b:   # room for the trunk
                poz[n][1] = 578 - b
    zbyva = sum(1 for i, a in enumerate(ids) for b in ids[i + 1:]
                if ((poz[a][0] - poz[b][0]) / (V[a][0] + V[b][0] + 1)) ** 2 + ((poz[a][1] - poz[b][1]) / (V[a][1] + V[b][1] + 1)) ** 2 < 1)
    print("overlapping boxes:", zbyva)
    return poz

SK = min(95 / konce(1), 3.0) if konce(1) < 95 else 1.0
def sirka(n):
    return 43 * (konce(n) * SK / 50) ** .62

class LayoutOnly(Exception):
    """layout.py runs this file only up to here: it needs the geometry above, not the drawing below"""
if __name__ == "layout": raise LayoutOnly

RF = os.path.join(DIR, STROM + "_layout.json")
if not os.path.exists(RF):
    sys.exit(f"No layout yet ({os.path.basename(RF)}). Run make.py, or layout.py first.")
with open(RF, encoding="utf-8") as _f:
    POZ = {int(k): v for k, v in json.load(_f).items()}
if set(POZ) != set(UZLY):
    sys.exit(f"{os.path.basename(RF)} is for a different set of ancestors. Delete it and run make.py (or layout.py) again.")

# ---------- colors ----------
INK = T["ink"]
INK_P = T["on_paper"]                                              # title, border and legend on the paper
KURA, KURA_S = T["bark"]
ROD = dict(zip((4, 5, 6, 7), map(tuple, T["families"])))      # light and dark leaves, the dark tone for the surname
MAL = T["highlight"]
def mix(a, b, t):
    A = [int(a[i:i + 2], 16) for i in (1, 3, 5)]; B = [int(b[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(A, B))
def pth(pts, zav=True):
    return "M" + "L".join(f"{x:.2f} {y:.2f}" for x, y in pts) + ("Z" if zav else "")

# ---------- wood: one shared outline of the branches with smooth forks ----------
def stanice(c, f):
    """axis points with the normal and half-width"""
    o = []
    for i, (x, y) in enumerate(c):
        a, b = c[max(i - 1, 0)], c[min(i + 1, len(c) - 1)]
        tx, ty = norm(b[0] - a[0], b[1] - a[1])
        o.append((x, y, -ty, tx, f(i / (len(c) - 1)) / 2))
    return o
def plocha(S):
    kr = [Point(x, y).buffer(max(w, .05), 14) for x, y, _, _, w in S]
    return unary_union([unary_union([a, b]).convex_hull for a, b in zip(kr, kr[1:])])
SVETLO = norm(-.75, -.66)
def rytina(S, mimo=None, husto=1.15):
    """hatching along the branch; the thickness grows in shadow; nothing is drawn inside the area `mimo`"""
    if mimo is not None:
        prepare(mimo)
    wm = max(s[4] for s in S) * 2
    k = max(2, int(wm / husto)); d = []
    for j in range(k):
        u = -1 + 2 * (j + .5) / k
        f1, f2, am = R.uniform(.5, 1.6), R.uniform(0, 6.3), min(.9 / k, .05)
        fa, fb = R.uniform(1.5, 4), R.uniform(0, 6.3)
        hor, dol = [], []
        def uzavri():
            if len(hor) > 3:
                d.append(pth(hor + dol[::-1]))
            hor.clear(); dol.clear()
        for i, (x, y, nx, ny, w) in enumerate(S):
            t = i / (len(S) - 1)
            uu = u + am * 2.2 * math.sin(f1 * 6.3 * t * len(S) / 18 + f2)
            stin = -(nx * uu * SVETLO[0] + ny * uu * SVETLO[1])          # -1 light ... 1 shadow
            t2 = .5 + .5 * math.sin(fa * 6.3 * t * len(S) / 18 + fb)
            tl = (.10 + .30 * max(0, stin + .35) + .10 * t2) * min(1, w / 5 + .35)
            px, py = x + nx * uu * w, y + ny * uu * w
            if stin < -.25 and t2 < .52 or t2 < .10 or mimo is not None and contains_xy(mimo, px, py):
                uzavri(); continue
            hor.append((px + nx * tl / 2, py + ny * tl / 2)); dol.append((px - nx * tl / 2, py - ny * tl / 2))
        uzavri()
    return "".join(d)
def hladce(c, m):
    """resamples a polyline with Catmull-Rom into m parts per segment"""
    o = []
    for i in range(len(c) - 1):
        p0, p1, p2, p3 = c[max(i - 1, 0)], c[i], c[i + 1], c[min(i + 2, len(c) - 1)]
        for k in range(m):
            t = k / m
            o.append(tuple(.5 * (2 * p1[q] + (p2[q] - p0[q]) * t + (2 * p0[q] - 5 * p1[q] + 4 * p2[q] - p3[q]) * t * t
                                 + (3 * p1[q] - p0[q] - 3 * p2[q] + p3[q]) * t ** 3) for q in (0, 1)))
    return o + [tuple(c[-1])]
def rovnomerne(c, krok, hlad=4):
    s = [0]
    for a, b in zip(c, c[1:]):
        s.append(s[-1] + math.dist(a, b))
    m, o, j = max(8, round(s[-1] / krok)), [], 0
    for i in range(m + 1):
        d = s[-1] * i / m
        while j < len(c) - 2 and s[j + 1] < d:
            j += 1
        t = (d - s[j]) / ((s[j + 1] - s[j]) or 1)
        o.append((c[j][0] + (c[j + 1][0] - c[j][0]) * t, c[j][1] + (c[j + 1][1] - c[j][1]) * t))
    for _ in range(hlad):
        o = [o[0]] + [tuple((o[i - 1][q] + 2 * o[i][q] + o[i + 1][q]) / 4 for q in (0, 1)) for i in range(1, len(o) - 1)] + [o[-1]]
    return o

ZEM = 762.0
OSY, STAN, PL = {}, {}, {}
def hlavni(n):
    """does branch n continue straight from the child's branch? (the stronger of the two parents)"""
    s = n ^ 1
    return s not in UZLY or (konce(n), -n) > (konce(s), -s)
for n in sorted(UZLY):
    c = hrana(POZ, n, 40)
    w1 = sirka(n)
    if n in (2, 3):                       # two trunks grown together: the father's and the mother's
        s = -1 if n == 2 else 1
        dole = hladce([(CX + s * 30, ZEM + 5), (CX + s * 29, ZEM - 8), (CX + s * 26, ZEM - 26), (CX + s * 22.5, ZEM - 50), (CX + s * 20.5, CY + 48), (CX + s * 20, CY + 18)], 9)
        k = sum(map(math.dist, dole, dole[1:]))
        k /= k + sum(map(math.dist, c, c[1:]))
        c = rovnomerne(dole[:-1] + c, 2.5)
        f = lambda t: 54 + 30 * max(0, 1 - t / (k * .6)) ** 2.4 if t < k else 54 - (54 - w1) * ((t - k) / (1 - k)) ** .9
    else:
        L = math.dist(c[0], c[-1]); am = L * .022 * R.choice((-1, 1)); fr = R.choice((1, 1.5, 2))
        c = [(x - ty * o, y + tx * o) for i, (x, y) in enumerate(c) for t in (i / 40,)
             for tx, ty in (norm(c[min(i + 1, 40)][0] - c[max(i - 1, 0)][0], c[min(i + 1, 40)][1] - c[max(i - 1, 0)][1]),)
             for o in (am * math.sin(math.pi * t) * math.sin(fr * math.pi * t + .4),)]
        c = rovnomerne(c, 1.8, 2)
        ws = sirka(n // 2)
        w0 = ws if hlavni(n) else min(ws * .8, w1 * 1.45 + 1)
        f = lambda t: w1 + (w0 - w1) * (1 - t) ** 1.7
    OSY[n] = c; STAN[n] = stanice(c, f); PL[n] = plocha(STAN[n])
spoje = []
for n in UZLY:                            # rounded crotches where the branches fork
    r = rodice(n)
    if len(r) == 2:
        q = min(14, sirka(min(r, key=konce)) * .9 + 1)
        u = unary_union([PL[n], PL[r[0]], PL[r[1]]])
        spoje.append(u.buffer(q).buffer(-q).intersection(Point(*POZ[n]).buffer(sirka(n) * 1.5 + 22)))
KORENY, KPL = [], []
for s, dl, pad, w in ((-1, 178, 11, 25), (1, 170, 12, 25), (-1, 112, 13, 20), (1, 104, 13, 20)):
    x0 = CX + s * min(52, dl * .5 + 8)
    c = hladce([(x0 - s * 30, ZEM - 20), (x0 - s * 2, ZEM - 9), (x0 + s * dl * .38, ZEM + pad * .25 + R.uniform(-1.5, 1.5)),
                (x0 + s * dl * .72, ZEM + pad * .62 + R.uniform(-2, 2)), (x0 + s * dl, ZEM + pad)], 12)
    S = stanice(rovnomerne(c, 2.5, 2), lambda t, w=w: max(.6, w * (1 - t) ** 1.2))
    KORENY.append(S); KPL.append(plocha(S))
pata = unary_union([PL[2], PL[3]] + KPL)
pata = pata.union(pata.buffer(16).buffer(-16).intersection(box(CX - 170, ZEM - 75, CX + 170, ZEM + 40)))
kmeny = unary_union([PL[2], PL[3]]); kmeny = kmeny.buffer(9).buffer(-9)
DREVO = unary_union([pata, kmeny] + list(PL.values()) + spoje)
DREVO = DREVO.intersection(box(0, 0, W, ZEM + 17)).buffer(2.4, 24).buffer(-2.9, 24).buffer(.5, 24)          # smooth out small teeth
if DREVO.geom_type != "Polygon":
    casti = sorted(DREVO.geoms, key=lambda g: -g.area)
    if sum(g.area for g in casti[1:]) >= 1: sys.exit("A branch broke off the tree (this layout cannot be drawn). Delete the _layout.json file and run make.py again.")
    DREVO = casti[0]
DREVO = Polygon(DREVO.exterior, [h for h in DREVO.interiors if Polygon(h).area > 5]).simplify(.02)
drevo_d = pth(DREVO.exterior.coords[:-1]) + "".join(pth(h.coords[:-1]) for h in DREVO.interiors)
srafy = []
for n in UZLY:
    if n == 2: mimo = box(CX, 0, W, H)
    elif n == 3: mimo = box(0, 0, CX, H)
    else:
        mimo = PL[n // 2] if hlavni(n) else PL[n // 2].union(PL[n ^ 1])
    srafy.append(rytina(STAN[n], mimo))
for i, S in enumerate(KORENY):
    srafy.append(rytina(S, unary_union([PL[2], PL[3]] + KPL[:i])))

# ---------- masks for fast queries ----------
MM = 4
def raster(kresli):
    im = Image.new("L", (int(W * MM), int(H * MM)), 0); kresli(ImageDraw.Draw(im)); return im.load()
def m_drevo(d):
    d.polygon([(x * MM, y * MM) for x, y in DREVO.exterior.coords], fill=1)
    for h in DREVO.interiors:
        d.polygon([(x * MM, y * MM) for x, y in h.coords], fill=0)
def m_med(d):
    for n in UZLY:
        (x, y), (a, b) = POZ[n], vel(n)
        d.ellipse([(x - a - .8) * MM, (y - b - .8) * MM, (x + a + .8) * MM, (y + b + .8) * MM], fill=1)
    for s in (-1, 1) if DETI else (0,):
        d.ellipse([(CX + s * 47 - 45) * MM, 671 * MM, (CX + s * 47 + 45) * MM, 729 * MM] if DETI else [(CX - 55) * MM, 668 * MM, (CX + 55) * MM, 732 * MM], fill=1)
M_DR, M_ME = raster(m_drevo), raster(m_med)
def v(mapa, x, y):
    return 0 <= x < W - 1 and 0 <= y < H - 1 and mapa[int(x * MM), int(y * MM)]

# ---------- twigs with leaves: they always grow out of the wood ----------
def list_(x, y, u, d, r, kam):
    sv, tm, zl = ROD[r]
    b = mix(mix(sv, tm, R.random() * .75), T["glint"], R.random() ** 3 * .45)
    s = R.uniform(.34, .44)
    kam.append(f'<g transform="translate({x:.1f} {y:.1f}) rotate({math.degrees(u):.0f}) scale({d:.2f} {d * s / .4:.2f})">'
               f'<use href="#l" fill="{b}"/><use href="#s" fill="{zl}"/><use href="#z" stroke="{zl}"/></g>')
def vyhon(x, y, u, L, w, hl_=0):
    """axis of the shoot (it bends toward the light) and its side shoots: [(points, w0)]"""
    ven = math.atan2(-.55 + (y - CY) / 700, (x - CX) / 520)
    c, vv, m = [], u, max(6, int(L / 2.2))
    oh = .75 * math.sin(ven - u) * L / 40 + R.uniform(-.25, .25)
    for i in range(m + 1):
        c.append((x, y)); x += math.cos(vv) * L / m; y += math.sin(vv) * L / m; vv += oh / m
    o = [(c, w)]
    if hl_ < 1 and L > 21:
        st = R.choice((-1, 1))
        for t in ((.42, .66) if L > 32 else (.5,)):
            q = c[int(t * m)]; p = c[int(t * m) - 1]
            uu = math.atan2(q[1] - p[1], q[0] - p[0])
            o += vyhon(*q, uu + st * R.uniform(.55, .85), L * R.uniform(.36, .5), w * .62, hl_ + 1); st = -st
    return o
KRYT, OSA_KRYT = {}, {}
VETVICKY, POCTY = [], [0, 0]
def drevo_vyhonu(c, w):
    S = stanice(c, lambda t: w * (1 - .72 * t))
    return pth([(x + nx * q, y + ny * q) for x, y, nx, ny, q in S] + [(x - nx * q, y - ny * q) for x, y, nx, ny, q in reversed(S)])
def vetvicka(x, y, u, L, r, w, konec=None, prah=.5):
    """konec = number of the ancestor from whose box (the end of a branch) the shoot continues"""
    vyh = vyhon(x, y, u, L, w)
    dobre = []
    for j, (c, ww) in enumerate(vyh):
        venku = j > 0
        ok = True
        for i, (a, b) in enumerate(c):
            if not (30 < a < W - 30 and 30 < b < 742): ok = False; break
            zak = v(M_DR, a, b) or v(M_ME, a, b)
            if not venku:
                if not zak: venku = True
                elif v(M_ME, a, b) and not v(M_DR, a, b):      # coming out of a box: only at the end of a branch and only out of its own box
                    if konec is None: ok = False; break
                    (X, Y), (A, B) = POZ[konec], vel(konec)
                    if ((a - X) / (A + 1.2)) ** 2 + ((b - Y) / (B + 1.2)) ** 2 > 1: ok = False; break
            elif zak: ok = False; break
        if j == 0 and not (ok and venku): return False
        if ok and (j == 0 or venku): dobre.append((c, ww))
    listy, kde = [], []                   # kde = (shoot, position on the shoot)
    for jv, (c, ww) in enumerate(dobre):
        LL = math.dist(c[0], c[-1]); k = max(2, int(LL / 4.6)); m = len(c) - 1
        for i in range(k):
            t = .2 + .78 * i / k
            q, p = c[int(t * m) + 1 if int(t * m) < m else m], c[int(t * m)]
            uu = math.atan2(q[1] - p[1], q[0] - p[0])
            listy.append((*p, uu + (1 if i % 2 else -1) * R.uniform(.55, .95), R.uniform(7.2, 10.2) * (1.06 - .25 * t))); kde.append((jv, int(t * m)))
        uu = math.atan2(c[-1][1] - c[-2][1], c[-1][0] - c[-2][0])
        listy.append((*c[-1], uu, 9.2)); kde.append((jv, m))
    stred = lambda l, q=.6: (l[0] + math.cos(l[2]) * l[3] * q, l[1] + math.sin(l[2]) * l[3] * q)
    if any(not (24 < stred(l, 1)[0] < W - 24 and 24 < stred(l, 1)[1] < 748) for l in listy): return False
    vid = [l for l in listy if not any(v(M, *stred(l, q)) for M in (M_DR, M_ME) for q in (0, .45, .8))]
    if len(vid) < max(3, len(listy) * .45): return False
    konce_v = {}                      # a shoot ends with its last visible leaf, no bare sticks
    for l, (jv, i) in zip(listy, kde):
        if l in vid: konce_v[jv] = max(i, konce_v.get(jv, 0))
    if 0 not in konce_v: return False
    for jv in range(1, len(dobre)):   # a side shoot must not hang on a cut-off end
        if jv in konce_v and min(range(len(dobre[0][0])), key=lambda i: math.dist(dobre[0][0][i], dobre[jv][0][0])) > konce_v[0]: return False
    dobre = [(c[:max(3, konce_v[jv] + 1)], ww) for jv, (c, ww) in enumerate(dobre) if jv in konce_v]
    bun = {(int(stred(l)[0] // 6), int(stred(l)[1] // 6)) for l in vid}
    if sum(b in KRYT for b in bun) > len(bun) * prah: return False
    osy = {(int(a // 2.5), int(b // 2.5)) for c, _ in dobre for a, b in c if not (v(M_DR, a, b) or v(M_ME, a, b))}
    if sum(o in OSA_KRYT for o in osy) > 1: return False
    for b in bun: KRYT[b] = 1
    for o in osy: OSA_KRYT[o] = 1
    for c, ww in reversed(dobre):
        VETVICKY.append(f'<path d="{drevo_vyhonu(c, ww)}" fill="{T["shoot"]}" stroke="{INK}" stroke-width=".22" stroke-linejoin="round"/>')
    for l in vid: list_(*l, r, VETVICKY)
    POCTY[0] += 1; POCTY[1] += len(vid)
    return True
def smer_osy(c, i):
    a, b = c[max(i - 2, 0)], c[min(i + 2, len(c) - 1)]
    return math.atan2(b[1] - a[1], b[0] - a[0])
def z_vetve(n, delky=(16, 46), **kw):
    c = OSY[n]; i = R.randrange(2, len(c) - 1)
    if n in (2, 3) and c[i][1] > 640: return False
    w = STAN[n][i][4]
    u = smer_osy(c, i) + R.choice((-1, 1)) * R.uniform(.45, 1.15)
    return vetvicka(*c[i], u, w * .9 + R.uniform(*delky), rod(n), min(2.1, .9 + w * .13), **kw)
KONCOVE = [n for n in UZLY if not rodice(n)]
for n in KONCOVE:                         # the end of a branch continues behind the box and forks
    u0 = smer_osy(OSY[n], len(OSY[n]) - 1)
    zn = R.choice((-1, 1))
    for od in (0, .5 * zn, -.5 * zn, 1.0 * zn, -1.0 * zn, 1.45, -1.45):
        for _ in range(14):
            u = u0 + od + R.uniform(-.28, .28); a, b = vel(n)
            q = 1 / math.sqrt((math.cos(u) / a) ** 2 + (math.sin(u) / b) ** 2)
            if vetvicka(*POZ[n], u, q + R.uniform(13, 34), rod(n), 2.3 - abs(od) * .5, konec=n, prah=.6): break
vsech = list(UZLY)
for kolo in range(60000):
    z_vetve(R.choice(vsech), prah=.5 if kolo < 30000 else .62)
for kolo in range(40000):                 # short twigs into the gaps inside the crown
    z_vetve(R.choice(vsech), prah=.5, delky=(8, 20))
print("twigs and leaves", POCTY)

# ---------- raspberries ----------
def malina(x, y, u, d):
    """a fruit made of drupelets, u = the downward direction"""
    o = []
    co, si = math.cos(u - math.pi / 2), math.sin(u - math.pi / 2)
    T = lambda a, b: (x + a * co - b * si, y + a * si + b * co)
    kul = []
    for vv, p, k in [(.10, .34, 5), (.30, .40, 5), (.50, .36, 5), (.69, .27, 4), (.86, .15, 3)]:
        for i in range(k):
            a = i / (k - 1) * 2 - 1
            kul.append((a * p * d, vv * d - abs(a) * .03 * d, d * .135, a))
    for a, b, r, f in kul:
        px, py = T(a, b)
        b_ = mix("#c9355a", "#7c1330", .25 + .5 * max(0, f) + R.uniform(-.1, .1))
        o.append(f'<circle cx="{px:.2f}" cy="{py:.2f}" r="{r:.2f}" fill="{b_}" stroke="#5b0d22" stroke-width=".14"/>'
                 f'<circle cx="{px - r * .3:.2f}" cy="{py - r * .35:.2f}" r="{r * .24:.2f}" fill="#f3b9c4"/>')
    for k in range(5):
        w = u + math.pi + (k - 2) * .62
        px, py = T(0, .02 * d)
        o.append(f'<g transform="translate({px:.2f} {py:.2f}) rotate({math.degrees(w):.0f}) scale({d * .46:.2f} {d * .34:.2f})"><use href="#l" fill="#7d9447"/></g>')
    return "".join(o)
MALINY, STOPKY, PLODY = [], [], []
def zaves(x, y, ux, uy, ven, d):
    """a raspberry on a stalk: from the branch axis (x, y) out past the edge and then down; the stalk comes out from under the wood"""
    ex, ey = x + ux * ven, y + uy * ven + 3.5 + 2.5 * abs(ux)
    if ey < y: return False
    for a, b in ((0, 0), (0, d * .5), (0, d), (-d * .42, d * .4), (d * .42, d * .4), (0, -2)):
        if v(M_ME, ex + a, ey + b) or v(M_DR, ex + a, ey + b) or not 30 < ex + a < W - 30 or ey + b > 750: return False
    if any(math.dist((ex, ey), q) < d * 1.65 for q in PLODY): return False
    PLODY.append((ex, ey))
    STOPKY.append(f'<path d="M{x:.1f} {y:.1f}Q{x + ux * ven:.1f} {y + uy * ven - 1:.1f} {ex:.1f} {ey:.1f}"/>')
    MALINY.append(malina(ex, ey, math.pi / 2, d))
    return True
for n in LINIE if MALINY_JSOU else []:
    nal, por = 0, [(i, z) for i in range(1, len(OSY[n])) for z in (-1, 1)]
    R.shuffle(por)
    for i, z in por:
        x, y, nx, ny, w = STAN[n][i]
        nx, ny = nx * z, ny * z
        if y > 640 or ny < -.35 or not v(M_DR, x + nx * (w - .6), y + ny * (w - .6)) or v(M_ME, x + nx * w, y + ny * w): continue
        if zaves(x, y, nx, ny, w + 2.2, 9.5 * R.uniform(.9, 1.08)): nal += 1
        if nal == (4 if n < 100 else 3): break
    if nal < 2:                           # a short branch entirely behind the box: the fruits hang from under it
        (x, y), (a, b) = POZ[n], vel(n)
        for dx in (-.35, .4, -.7, .72, 0, .9, -.9):
            X = x + dx * a; okraj = b * math.sqrt(1 - dx * dx)
            if not v(M_DR, X, y + okraj * .3) and abs(dx) > .75: continue
            if zaves(X, y + okraj * .5, .01, 1, okraj * .5 + .6, 9): nal += 1
            if nal >= 2: break
for s in (-1, 1):                         # a shoot from the trunk next to the children
    c, (x, y, u) = [], (CX + s * 34, 668, -.42)
    for i in range(25):
        c.append((x, y)); x += s * math.cos(u) * 3; y += math.sin(u) * 3; u += .035
    VETVICKY.append(f'<path d="{drevo_vyhonu(c, 2.6)}" fill="{T["shoot"]}" stroke="{INK}" stroke-width=".25"/>')
    for i in range(9, 25, 2):
        a = math.atan2(c[i][1] - c[i - 1][1], c[i][0] - c[i - 1][0])
        list_(*c[i], a + (-1) ** (i // 2) * s * .85, R.uniform(10, 13), 4, VETVICKY)
    list_(*c[-1], math.atan2(c[-1][1] - c[-2][1], c[-1][0] - c[-2][0]), 12.5, 4, VETVICKY)
    for i, dd, del_ in ((17, 12, 9), (23, 12.5, 6)) if MALINY_JSOU else ():
        x, y = c[i]
        STOPKY.append(f'<path d="M{x:.1f} {y:.1f}q{s * 1.5:.1f} {del_ * .4:.1f} {s:.1f} {del_}"/>')
        MALINY.append(malina(x + s, y + del_, math.pi / 2, dd))

# ---------- boxes ----------
FN = {k: ImageFont.truetype(font_file(k), 200) for k in ("r", "i", "z", "zi")}
def delka(t, f, vel_, caps=False):
    if caps:
        return sum(FN[f].getlength(ch.upper()) * (1 if ch.isupper() else .80) for ch in t) / 200 * vel_ + .04 * vel_ * len(t)
    return FN[f].getlength(t) / 200 * vel_
J_KURZ = "\ue0ed"                         # italic J without the crossbar (the default one looks struck through)
def kurz_j(t, tucne=False, barva=INK, v=5):
    if not FONT.get("jfix"): return t
    if tucne:                            # missing in bold italic, so the regular one is used, thickened with an outline
        return t.replace("J", f'<tspan font-weight="400" stroke="{barva}" stroke-width="{v * .03:.3f}">{J_KURZ}</tspan>')
    return t.replace("J", J_KURZ)
MED = []
def medailon(x, y, a, b, radky, barva, tl=.55, plny=T["box"]):
    radky = [q for q in radky if q[0].strip()]          # a line with no text (e.g. an unknown year) is left out
    mz = max(1.0, b / 13.4)              # how many times the box is larger than the smallest one
    MED.append(f'<ellipse cx="{x + .9:.2f}" cy="{y + 1.2:.2f}" rx="{a:.2f}" ry="{b:.2f}" fill="{T["shadow"]}" opacity="{T.get("shadow_opacity", ".28")}"/>'
               f'<ellipse cx="{x:.2f}" cy="{y:.2f}" rx="{a:.2f}" ry="{b:.2f}" fill="{plny}" stroke="{barva}" stroke-width="{tl}"/>'
               + (f'<ellipse cx="{x:.2f}" cy="{y:.2f}" rx="{a - 1.25:.2f}" ry="{b - 1.25:.2f}" fill="none" stroke="{barva}" stroke-width=".18"/>' if T.get("box_style", "double") == "double" else ""))
    def sazba(z, posun, husto):
        """sizes and baselines of the lines; a long line is shrunk to fit into the curve of the box"""
        o, yy = [], y + posun - sum(q[1] * q[4] for q in radky) * z * husto / 2
        for t, v, f, _, rad, caps in radky:
            v *= z; hh = v * rad * husto
            krajni = max(abs(yy + hh * .2 - y), abs(yy + hh * .8 - y)) / (b - 1.4)
            sir = 2 * (a - 2.2) * math.sqrt(max(.02, 1 - min(krajni, .99) ** 2))
            l = delka(t, f, v, caps) * (1.10 if caps else 1.01)
            v *= min(1, sir / l)
            o.append((v, yy + hh / 2 + v * .32)); yy += hh
        return o
    if MALY and len(radky) > 1:          # small print: looks for the typesetting in which the smallest line is as large as possible
        zaklad = [q[1] for q in radky]
        def znamka(k):
            o = sazba(*k)
            tesno = 0                    # how much the text presses against the inner rule
            for (v, uc), (t, _, f, _, _, caps) in zip(o, radky):
                pul = delka(t, f, v, caps) * (1.07 if caps else 1.01) / 2
                for yy in (uc - .68 * v, uc + .06 * v):
                    tesno += max(0, math.hypot(pul / (a - 1.25), (yy - y) / (b - 1.25)) - .93)
            return min(min(v / mz, 3.9) for v, _ in o) * 2 + sum(min(v / q, 1.2) for (v, _), q in zip(o, zaklad)) / len(o) - 25 * tesno - .12 * abs(k[1]) / mz
        moznosti = [(z / 100, p / 10 * mz, h) for z in range(86, 121, 2) for p in range(-18, 13, 3) for h in (.88, .92, .96, 1)]
        ucari = sazba(*max(moznosti, key=znamka))
    else:
        ucari = sazba(PISMO, 0, 1)
    for (t, _, f, barv, rad, caps), (v, uc) in zip(radky, ucari):
        css = ("font-style:italic;" if "i" in f else "") + ("font-weight:600;" if "z" in f else "") + \
              ("font-feature-settings:'smcp';letter-spacing:.04em;" if caps else "font-feature-settings:'onum';")
        MED.append(f'<text x="{x:.2f}" y="{uc:.2f}" font-size="{v:.2f}" fill="{barv}" style="{css}">{kurz_j(html.escape(t), "z" in f, barv, v) if "i" in f else html.escape(t)}</text>')
for n in UZLY:
    x, y = POZ[n]; a, b = vel(n)
    h = UZLY[n]
    kr, pr, nej = jmeno(h)
    k = {1: 1.62, 2: 1.45, 3: 1.33, 4: 1.16, 5: 1.07}.get(gen(n), 1.0) * meritko(n)
    I = "i" if nej else ""
    tm = ROD[rod(n)][2]
    if n in SAME:
        rr = [(f"{kr} {pr}", 3.5 * meritko(n), "i", INK, 1.15, False), (LABELS["twice"], 2.7 * meritko(n), "i", DROBNE if MALY else T["duplicate_text"], 1.1, False)]
        medailon(x, y, a, b, rr, ROD[rod(n)][1], .4, T["box_duplicate"])
        continue
    mal = n in LINIE
    rr = [(kr, 4.0 * k, I or "r", INK, 1.02, False)]
    if pr:
        rr.append((pr, 5.0 * k, "z" + I, MAL if mal else tm, 1.0, True))
    if roky(h): rr.append((roky(h), 3.55 * k, I or "r", INK, 1.12, False))
    if profese(h): rr.append((profese(h), 3.1 * k, "i", DROBNE, 1.06, False))
    if misto(h): rr.append((misto(h), 3.1 * k, "i", DROBNE, 1.06, False))
    medailon(x, y, a, b, rr, MAL if mal else ROD[rod(n)][1], .9 if mal else .55 + .12 * max(0, 4 - gen(n)))
if DETI:
    for s, d in zip((-1, 1), DETI2):
        medailon(CX + s * 47, 700, 44, 28, [(d.get("given", ""), 17, "r", INK, 1.0, False), (d.get("surname", ""), 9.2, "z", MAL, 1.0, True), (d.get("years", ""), 6.6, "r", INK, 1.15, False)], MAL, 1.3)
else:
    medailon(CX, 700, 54, 31, [(jmeno(1)[0], 17, "r", INK, 1.0, False), (jmeno(1)[1], 9.6, "z", MAL, 1.0, True), (roky(1), 6.6, "r", INK, 1.15, False)], MAL, 1.3)

# ---------- ground, grass ----------
TRAVA = []
for i in range(6500):
    x = CX + R.gauss(0, 115)
    q = abs(x - CX) / 285
    if q > 1: continue
    y = ZEM + 14 + min(15, abs(R.gauss(0, 6.5))) * (1 - q * .4) + q * 4
    h_ = R.uniform(5, 12.5) * (1 - q * .5); n_ = R.uniform(-4, 4)
    TRAVA.append((y, f'<path d="M{x:.1f} {y:.1f}q{n_ * .2:.1f} {-h_ * .6:.1f} {n_:.1f} {-h_:.1f}" stroke="{mix(*T["grass"], R.random())}" stroke-width="{R.uniform(.3, .65):.2f}"/>'))
TRAVA = [t for _, t in sorted(TRAVA)]

# ---------- frame ----------
def ram():
    o = [f'<rect x="{15 - OKR}" y="{15 - OKV}" width="{W - 30 + 2 * OKR}" height="{H - 30 + 2 * OKV}" stroke-width="1.1"/>', f'<rect x="{18 - OKR}" y="{18 - OKV}" width="{W - 36 + 2 * OKR}" height="{H - 36 + 2 * OKV}" stroke-width=".3"/>']
    o = o[:{"double": 2, "single": 1, "none": 0}[T.get("frame", "double")]]
    return f'<g fill="none" stroke="{INK_P}">' + "".join(o) + "</g>"

# ---------- texts at the bottom ----------
TX = []
def text(x, y, v, t, kotva="start", barva=INK_P, css=""):
    TX.append(f'<text x="{x}" y="{y}" font-size="{v}" fill="{barva}" style="text-anchor:{kotva};{css}">{t}</text>')
SC = "font-feature-settings:'smcp';letter-spacing:.08em;"
POZN = CFG.get("note")
text(CX, 811 if POZN else 815, 17, html.escape(CFG["title"]), "middle", css="font-family:'TreeTitle';letter-spacing:.02em;")
if POZN:
    text(CX, 821.5, 5.4 * PISMO, html.escape(POZN), "middle", DROBNE_P, "font-style:italic;")
_s = CFG["sides"]; _tone = T.get("legend_tone", 2)
for strana, nadpis, ro in ((0, LABELS["father_side"], ((4, *_s[0]), (5, *_s[1]))), (1, LABELS["mother_side"], ((6, *_s[2]), (7, *_s[3])))):
    x0, k_, z = (W - 42 + OKR, "end", -1) if strana else (42 - OKR, "start", 1)
    text(x0, 777, 7.4, html.escape(nadpis, quote=False), k_, css=SC + "font-weight:600;")
    for i, (r, t, p) in enumerate(ro):
        y = 790 + i * 12
        for u in (-.55, .55, 0):
            list_(x0 + z, y - 1.7, u if z > 0 else math.pi - u, 8.5, r, TX)
        jm = f'<tspan font-weight="600" fill="{ROD[r][_tone]}">{html.escape(t)}</tspan>'
        po = f'<tspan font-size="{5 * PISMO}" font-style="italic" fill="{DROBNE_P}">{kurz_j(html.escape(p))}</tspan>'
        text(x0 + z * 14, y, 6.2, f"{jm}&#160;&#160; {po}" if z > 0 else f"{po}&#160;&#160; {jm}", k_)

B = SPAD * JNM
_l, _s, _tr = {"beech": ("M0 0C.12-.30 .55-.52 1 0C.55 .52 .12 .30 0 0Z", "M0 0C.12 .30 .55 .52 1 0C.6 .07 .3 .05 0 0Z", ""),
               "willow": ("M0 0C.12-.30 .55-.52 1 0C.55 .52 .12 .30 0 0Z", "M0 0C.12 .30 .55 .52 1 0C.6 .07 .3 .05 0 0Z", ' transform="scale(1.12 .58)"'),
               "linden": ("M0 0C-.06-.50 .62-.66 1 0C.62 .66 -.06 .50 0 0Z", "M0 0C-.06 .50 .62 .66 1 0C.6 .09 .3 .06 0 0Z", "")}[T.get("leaf", "beech")]
LEAF = (f'<path id="l" d="{_l}"{_tr}/>\n<path id="s" d="{_s}" opacity=".30"{_tr}/>\n<g id="z" fill="none" stroke-width=".022" stroke-linecap="round"{_tr}>'
        f'<path d="M-.14 0Q.4 .04 1 0M.2 .01L.40-.22M.40 .02L.60-.24M.60 .02L.76-.16M.2 .01L.40 .24M.40 .02L.60 .25M.60 .02L.76 .17"/><path d="{_l}"/></g>')
FACES = "\n".join(tools.font_faces(font_file))
SIRP, VYSP = SIR + 2 * SPAD, VYS + 2 * SPAD
PR = 2.0; PRJ = PR * JNM              # the drawing extends 2 mm past the page on the right and at the bottom, otherwise a white strip is left there
svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{SIRP + PR}mm" height="{VYSP + PR:.3f}mm" viewBox="{-B - OKR:.4f} {-B - OKV:.4f} {W + 2 * (B + OKR) + PRJ:.4f} {H + 2 * (B + OKV) + PRJ:.4f}">
<defs>
{LEAF}
<radialGradient id="pap" cx=".5" cy=".46" r=".72"><stop offset="0" stop-color="{T["paper"][0]}"/><stop offset=".65" stop-color="{T["paper"][1]}"/><stop offset="1" stop-color="{T["paper"][2]}"/></radialGradient>
</defs>
<rect x="{-B - OKR}" y="{-B - OKV}" width="{W + 2 * (B + OKR) + PRJ}" height="{H + 2 * (B + OKV) + PRJ}" fill="url(#pap)"/>
{ram()}
{''.join(VETVICKY)}
<g fill="none" stroke="{T["stem"]}" stroke-width=".7" stroke-linecap="round">{''.join(STOPKY)}</g>
<path fill="{KURA}" fill-rule="evenodd" stroke="{INK}" stroke-width=".7" stroke-linejoin="round" d="{drevo_d}"/><path fill="{INK}" d="{''.join(srafy)}"/>
<g fill="none" stroke-linecap="round">{''.join(TRAVA)}</g>
{''.join(MALINY)}<g text-anchor="middle">{''.join(MED)}</g>
{''.join(TX)}
</svg>"""
doc = f"""<!doctype html><html><head><meta charset="utf-8"><title>{html.escape(CFG["title"])}</title><style>
{FACES}
@page {{ size:{SIRP}mm {VYSP:.2f}mm; margin:0 }} html,body {{ margin:0; padding:0 }} svg {{ display:block; position:fixed; left:0; top:0 }} text {{ font-family:'Tree',serif }}
body {{ -webkit-print-color-adjust:exact; print-color-adjust:exact; width:{SIRP}mm; height:{VYSP - .5:.2f}mm; overflow:hidden }}</style></head><body>{svg}</body></html>"""
h = os.path.join(VYSTUP, f"_{STROM}.html"); pdf = os.path.join(VYSTUP, f"_{STROM}.pdf")
tools.write_text(h, doc)
tools.print_pdf(h, pdf, "Printing the tree to PDF")
tisk = os.path.join(VYSTUP, NAZ + ".pdf")      # text converted to outlines, for the print shop
tools.outline_pdf(pdf, tisk)
print(tisk, os.path.getsize(tisk) // 1000, "kB")
