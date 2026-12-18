"""Computes the positions of the boxes (<definition>_layout.json): no overlaps, no crossing branches, no branch behind someone else's box.
Run it the first time and whenever an ancestor is added or removed: TREE=<definition.json> python layout.py [seed]
Takes seconds to tens of minutes depending on the number of ancestors; candidates are evaluated on all CPU cores (CORES=n limits it).
The result is saved only when it is clean; look over the whole picture afterwards."""
import json, math, multiprocessing, os, random, sys
for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"): os.environ.setdefault(_v, "1")
import numpy as np
from shapely import STRtree
from shapely.geometry import LineString

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
if len(sys.argv) > 1 and not sys.argv[1].isdigit(): sys.exit(__doc__)
SEM = int(sys.argv[1]) if len(sys.argv) > 1 else 2013
sys.argv = ["x"]
ns = {"__file__": os.path.join(HERE, "tree.py"), "__name__": "layout"}      # tree.py stops by itself after the geometry part
with open(os.path.join(HERE, "tree.py"), encoding="utf-8") as _f:
    _src = compile(_f.read(), _f.name, "exec")
try:
    exec(_src, ns)
    sys.exit("tree.py did not stop for layout.py (the LayoutOnly marker is missing).")
except ns.get("LayoutOnly", ()):
    pass
ns["R"].seed(SEM)
hrana, vel, sirka, W, gen, ZZ = ns["hrana"], ns["vel"], ns["sirka"], ns["W"], ns["gen"], ns["ZZ"]
P = ns["uvolni"](ns["vychozi"]()); ids = list(P); V = {n: vel(n) for n in ids}
orig = {n: tuple(p) for n, p in P.items()}
CIZI = np.array([[m in (n, n // 2) for m in ids] for n in ids])          # the box itself and the child's box do not count

def za_cizim():
    C = np.array([hrana(P, n, 40) for n in ids])                     # (N, 41, 2) branch points
    X, A = np.array([P[m] for m in ids]), np.array([V[m] for m in ids])
    k = (((C[:, None, :, 0] - X[None, :, None, 0]) / A[None, :, None, 0]) ** 2 + ((C[:, None, :, 1] - X[None, :, None, 1]) / A[None, :, None, 1]) ** 2 < 1).sum(2)
    k[(np.abs(C[:, 20, None, 0] - X[None, :, 0]) > 170 * ZZ) | (np.abs(C[:, 20, None, 1] - X[None, :, 1]) > 170 * ZZ)] = 0
    k[CIZI] = 0
    return [(ids[i], ids[j], int(k[i, j])) for i, j in zip(*np.nonzero(k))]
def krizeni():
    L = [LineString(hrana(P, n, 24)) for n in ids]
    o = []
    for i, j in zip(*STRtree(L).query(L, predicate="intersects")):
        a, b = ids[i], ids[j]
        if i < j and not (a // 2 == b // 2 or a // 2 == b or b // 2 == a): o.append((a, b))
    return o
def prekryvy():
    return [(a, b) for i, a in enumerate(ids) for b in ids[i + 1:]
            if math.hypot((P[a][0] - P[b][0]) / (V[a][0] + V[b][0] + 1), (P[a][1] - P[b][1]) / (V[a][1] + V[b][1] + 1)) < 1]
def srovnej(kol=900):
    for it in range(kol):
        s = {n: [0., 0.] for n in ids}
        for i, a in enumerate(ids):
            xa, ya = P[a]; va = V[a]
            for b in ids[i + 1:]:
                dy = P[b][1] - ya
                if dy > 45 * ZZ or dy < -45 * ZZ: continue
                dx = P[b][0] - xa
                if dx > 70 * ZZ or dx < -70 * ZZ: continue
                A, B = va[0] + V[b][0] + 3.5, va[1] + V[b][1] + 4
                q = math.hypot(dx / A, dy / B) or .01
                if q < 1:
                    k = (1 - q) * .5
                    s[a][0] -= dx / q * k; s[a][1] -= dy / q * k; s[b][0] += dx / q * k; s[b][1] += dy / q * k
        if it < kol - 100:
            for n in ids:
                c = hrana(P, n, 12); w = sirka(n) * .5
                for m in ids:
                    if m in (n, n // 2): continue
                    x, y = P[m]
                    if abs(c[6][0] - x) > 130 * ZZ or abs(c[6][1] - y) > 110 * ZZ: continue
                    A, B = V[m][0] + w * .8 + 1, V[m][1] + w * .8 + 1
                    for i in range(1, 12):
                        dx, dy = x - c[i][0], y - c[i][1]; q = math.hypot(dx / A, dy / B) or .01
                        if q < 1:
                            k = (1 - q) * .5; t = i / 12
                            s[m][0] += dx / q * k * .6; s[m][1] += dy / q * k * .6
                            s[n][0] -= dx / q * k * t; s[n][1] -= dy / q * k * t
                            if n // 2 in s: s[n // 2][0] -= dx / q * k * (1 - t) * .5; s[n // 2][1] -= dy / q * k * (1 - t) * .5
        for n in ids:
            f = s[n]; f[0] += (orig[n][0] - P[n][0]) * .003; f[1] += (orig[n][1] - P[n][1]) * .003
            if n < 8: f[0] *= .2; f[1] *= .2
            l = math.hypot(*f)
            if l > 1.5: f[0] *= 1.5 / l; f[1] *= 1.5 / l
            a, b = V[n]
            P[n] = [min(max(P[n][0] + f[0], 34 + a), W - 34 - a), min(max(P[n][1] + f[1], 36 + b), 716 - b)]
            if n > 3 and abs(P[n][0] - ns["CX"]) < 105 + a and P[n][1] > 578 - b: P[n][1] = 578 - b     # room for the trunk
def cena():
    return 100 * len(krizeni()) + 3 * sum(k for *_, k in za_cizim()) + .05 * sum(math.dist(P[n], P[n // 2]) for n in ids if n > 3)
def podstrom(n):
    return [m for m in ids if m >= n and m >> (gen(m) - gen(n)) == n]
def stav(t):
    print(t, "| crossings", krizeni(), "| behind a box", za_cizim(), "| overlaps", prekryvy(), flush=True)

def zkus(arg):
    """cost of the layout after each attempt in the batch (runs in a worker process on its own copy of P)"""
    stav_P, davka = arg
    P.clear(); P.update({k: list(v) for k, v in stav_P.items()})
    o = []
    for k in davka:
        x = k[1]
        if k[0] == "p":
            y = k[2]
            P[x], P[y] = P[y], P[x]; o.append((cena(), {x: list(P[x]), y: list(P[y])})); P[x], P[y] = P[y], P[x]
        else:
            zal = list(P[x]); g, d = k[2], k[3]
            P[x] = [zal[0] + d * math.cos(math.radians(g)), zal[1] + d * math.sin(math.radians(g))]
            o.append((cena() + d * .2 + sum(40 * (1 - h) for r in ids if r != x for h in (math.hypot((P[r][0] - P[x][0]) / (V[r][0] + V[x][0]), (P[r][1] - P[x][1]) / (V[r][1] + V[x][1])),) if h < 1), {x: list(P[x])}))
            P[x] = zal
    return o

srovnej(); stav("start")
def jader():
    """worker processes: CORES, or all usable cores but two"""
    v = os.environ.get("CORES", "")
    if v:
        if not v.isdigit() or int(v) < 1: sys.exit("CORES must be a whole number, at least 1.")
        return int(v)
    n = len(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else os.cpu_count() or 2
    return max(1, n - 2)
JADER = jader()
POOL = multiprocessing.get_context("fork").Pool(JADER)      # fork: the workers inherit the loaded tree (Linux, macOS, WSL)
minule = None
for kolo in range(16):
    spatne = krizeni() + [(n, m) for n, m, _ in za_cizim()]
    if not spatne and not prekryvy(): break
    siroko = spatne == minule; minule = spatne      # stuck on the same conflict: search a wider neighbourhood with longer moves
    for par in spatne:
        zaklad = cena(); nej = (zaklad - (.1 if siroko else 2), None)      # when stuck, even a small gain counts
        okoli = {x for q in par for x in (q, q // 2, q ^ 1, 2 * q, 2 * q + 1) + ((q // 4, (q // 2) ^ 1, 4 * q, 4 * q + 1, 4 * q + 2, 4 * q + 3) if siroko else ()) if x in P and x > 15}
        kand = []                                # all attempts in the same order as before, the cores compute the cost concurrently
        for x in okoli:
            kand += [("p", x, y) for y in ids if not (y < 16 or y == x or math.dist(P[x], P[y]) > 110 * ZZ)]      # swap two boxes
            kand += [("s", x, g, d) for g in range(0, 360, 15 if siroko else 30) for d in ((12, 24, 40, 70, 110) if siroko else (12, 24, 40))]                             # or move one
        davky = [kand[i::JADER] for i in range(JADER)]
        ceny = [None] * len(kand)
        for i, vys in enumerate(POOL.map(zkus, [(dict(P), dv) for dv in davky])): ceny[i::JADER] = vys
        for k, (c, zmena) in zip(kand, ceny):
            if c < nej[0]: nej = (c, zmena)
        if nej[1]: P.update({k: list(v) for k, v in nej[1].items()})
    orig = {n: tuple(p) for n, p in P.items()}
    srovnej(500); stav(f"round {kolo}")
POOL.close(); POOL.join()
sys.path.insert(0, HERE); import tools
if krizeni() or za_cizim() or prekryvy():
    tools.write_text(os.path.join(ns["DIR"], ns["STROM"] + "_layout_failed.json"), json.dumps(P)); sys.exit("No clean layout found, try another seed (first argument).")
tools.write_text(os.path.join(ns["DIR"], ns["STROM"] + "_layout.json"), json.dumps(P)); print("saved, boxes:", len(ids))
