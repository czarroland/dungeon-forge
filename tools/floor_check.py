#!/usr/bin/env python3
"""Check exported module STLs: nothing but black/beige floor sits over the centre of a walkable cell.
A vertical ray at each cell centre must not hit slate or white above FLOOR + 1 mm.
  python3 tools/floor_check.py [ID ...]"""
import json, struct, sys, pathlib
import numpy as np
R = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(R / "generator")); import geom


def stl(path):
    b = path.read_bytes()
    if b[:5] == b"solid" and b"facet" in b[:400]:
        v = [list(map(float, l.split()[1:])) for l in b.decode().splitlines() if l.strip().startswith("vertex")]
        return np.array(v).reshape(-1, 3, 3)
    n = struct.unpack("<I", b[80:84])[0]
    a = np.frombuffer(b[84:84 + n * 50], dtype=np.dtype([("n", "<3f4"), ("v", "<9f4"), ("a", "<u2")]))
    return a["v"].reshape(-1, 3, 3).astype(float)


def top_hit(T, x, y):
    a, b, c = T[:, 0, :2], T[:, 1, :2], T[:, 2, :2]
    def cr(p, q): return (q[:, 0] - p[:, 0]) * (y - p[:, 1]) - (q[:, 1] - p[:, 1]) * (x - p[:, 0])
    d1, d2, d3 = cr(a, b), cr(b, c), cr(c, a)
    flat = np.abs((b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])) > 1e-6
    inside = flat & (((d1 >= 0) & (d2 >= 0) & (d3 >= 0)) | ((d1 <= 0) & (d2 <= 0) & (d3 <= 0)))
    if not inside.any(): return None
    zs = T[inside, :, 2].max(axis=1)
    return float(zs.max())


FLOOR = geom.FLOOR
ids = sys.argv[1:] or sorted(p.name for p in (R / "exports/modules").iterdir() if p.is_dir())
bad = 0
for mid in ids:
    lay = json.load(open(R / "layouts" / ("starting" if mid.startswith("start") else "d66") / f"{mid}.json"))
    _, Hc, _ = geom.shapes(lay, 0.0)
    pts = [((i + 0.5) * geom.P, (Hc - j - 0.5) * geom.P) for i, j in geom.walkable_cells(lay)]
    fails = []
    for col in ("slate", "white"):
        f = R / "exports/modules" / mid / f"{mid}_{col}.stl"
        if not f.exists(): continue
        T = stl(f)
        for x, y in pts:
            z = top_hit(T, x, y)
            if z is not None and z > FLOOR + 1.0: fails.append((col, round(x), round(y), round(z, 1)))
    bad += bool(fails)
    print(mid, "ok" if not fails else f"FAIL {fails[:4]}")
print("modules with junk over the floor:", bad)
sys.exit(1 if bad else 0)
