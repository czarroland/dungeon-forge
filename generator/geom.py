"""Shared 2D geometry for module generation (pure Python, also imported inside Blender).

A layout (layouts/*.json, grid cells, y down) becomes world polygons in mm (y up,
counter-clockwise): the outline with rounded vertices sampled as arcs, plus any
circles. Exits on the same side and line in neighbouring cells merge into one gap
so wide openings have no wall stubs.
"""
import json, math, os

HERE = os.path.dirname(os.path.abspath(__file__))
IF = json.load(open(os.path.join(HERE, "interface_v0.json")))
P = IF["pitch_mm"]; g = IF["footprint_clearance_mm"]; F = IF["foundation_top_mm"]
t = IF["wall_thickness_mm"]
FLOOR = F + IF["flagstone_height_mm"]
TOP = FLOOR + IF["wall_height_above_floor_mm"]


def area(poly):
    return 0.5 * sum(poly[i][0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * poly[i][1]
                     for i in range(len(poly)))


def clean(poly, eps=1e-6):
    """Drop repeated and exactly collinear points."""
    out = []
    for p in poly:
        if not out or math.dist(p, out[-1]) > 1e-4: out.append(p)
    if len(out) > 1 and math.dist(out[0], out[-1]) <= 1e-4: out.pop()
    changed = True
    while changed and len(out) > 3:
        changed = False
        for i in range(len(out)):
            a, b, c = out[i - 1], out[i], out[(i + 1) % len(out)]
            cr = (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0])
            if abs(cr) < eps * max(1.0, math.dist(a, b) * math.dist(b, c)):
                out.pop(i); changed = True; break
    return out


def inset(poly, d):
    """Offset a polygon by d to the LEFT of travel (inward for CCW), mitred."""
    poly = clean(poly); n = len(poly); lines = []
    for i in range(n):
        (x1, y1), (x2, y2) = poly[i], poly[(i + 1) % n]
        L = math.hypot(x2 - x1, y2 - y1); nx, ny = -(y2 - y1) / L, (x2 - x1) / L
        lines.append(((x1 + nx * d, y1 + ny * d), (x2 - x1, y2 - y1)))
    out = []
    for i in range(n):
        (p, r), (q, s) = lines[i - 1], lines[i]
        den = r[0] * s[1] - r[1] * s[0]
        if abs(den) < 1e-12:
            out.append(q); continue
        u = ((q[0] - p[0]) * s[1] - (q[1] - p[1]) * s[0]) / den
        out.append((p[0] + u * r[0], p[1] + u * r[1]))
    return out


def round_vertices(pts, rounds, seg=12):
    rmap = {tuple(r["vertex"]): r["r"] for r in rounds}
    out = []
    n = len(pts)
    for i, p in enumerate(pts):
        r = rmap.get(tuple(p))
        if not r:
            out.append(p); continue
        a, b = pts[i - 1], pts[(i + 1) % n]
        da = ((a[0] - p[0]), (a[1] - p[1])); la = math.hypot(*da); da = (da[0] / la, da[1] / la)
        db = ((b[0] - p[0]), (b[1] - p[1])); lb = math.hypot(*db); db = (db[0] / lb, db[1] / lb)
        th = math.acos(max(-1, min(1, da[0] * db[0] + da[1] * db[1])))
        tl = r / math.tan(th / 2)
        bis = (da[0] + db[0], da[1] + db[1]); bl = math.hypot(*bis); bis = (bis[0] / bl, bis[1] / bl)
        c = (p[0] + bis[0] * r / math.sin(th / 2), p[1] + bis[1] * r / math.sin(th / 2))
        s = (p[0] + da[0] * tl, p[1] + da[1] * tl); e = (p[0] + db[0] * tl, p[1] + db[1] * tl)
        a0 = math.atan2(s[1] - c[1], s[0] - c[0]); a1 = math.atan2(e[1] - c[1], e[0] - c[0])
        dA = (a1 - a0 + math.pi) % (2 * math.pi) - math.pi
        for k in range(seg + 1):
            ang = a0 + dA * k / seg
            out.append((c[0] + r * math.cos(ang), c[1] + r * math.sin(ang)))
    return out


def shapes(L, ox=0.0):
    """World polygons (mm, CCW): outline (arcs sampled) + circles. Returns (shapes, H cells, W cells)."""
    pts = [tuple(p) for p in L["outline"]]
    ys = [p[1] for p in pts]; xs = [p[0] for p in pts]
    for c in L.get("circles", []):
        ys += [c["center"][1] - c["r"], c["center"][1] + c["r"]]; xs += [c["center"][0] - c["r"], c["center"][0] + c["r"]]
    H = max(ys); W = max(xs)
    cellpoly = round_vertices(pts, L.get("rounded", []))
    out = [cellpoly]
    for c in L.get("circles", []):
        out.append([(c["center"][0] + c["r"] * math.cos(2 * math.pi * k / 72),
                     c["center"][1] + c["r"] * math.sin(2 * math.pi * k / 72)) for k in range(72)])
    res = []
    for poly in out:
        w = [(ox + x * P, (H - y) * P) for x, y in poly]
        if area(w) < 0: w.reverse()
        res.append(clean(w))
    return res, int(math.ceil(H - 1e-9)), int(math.ceil(W - 1e-9))


def gaps(L, ox=0.0):
    """Merged exit gaps: list of (type, side, (x0, y0, x1, y1)) wall-band rectangles in mm."""
    _, H, _ = shapes(L, ox)
    rank = {"opening": 0, "entrance": 1, "door": 2, "entrance_door": 3}
    groups = {}
    for e in L["exits"]:
        x, y = e["cell"]; s = e["side"]
        key = (s, y if s in "NS" else x)
        groups.setdefault(key, []).append(e)
    out = []
    lo, hi = g + t, P - g - t
    for (s, line), es in groups.items():
        idx = sorted(e["cell"][0] if s in "NS" else e["cell"][1] for e in es)
        runs, cur = [], [idx[0]]
        for v in idx[1:]:
            if v == cur[-1] + 1: cur.append(v)
            else: runs.append(cur); cur = [v]
        runs.append(cur)
        for run in runs:
            typ = max((e["type"] for e in es if (e["cell"][0] if s in "NS" else e["cell"][1]) in run), key=rank.get)
            if s in "NS":
                X0, X1 = ox + run[0] * P + lo, ox + run[-1] * P + hi
                Yc = (H - line - 1) * P
                r = (X0, Yc + P - g - t, X1, Yc + P - g) if s == "N" else (X0, Yc + g, X1, Yc + g + t)
            else:
                Y0, Y1 = (H - run[-1] - 1) * P + lo, (H - run[0] - 1) * P + hi
                Xc = ox + line * P
                r = (Xc + P - g - t, Y0, Xc + P - g, Y1) if s == "E" else (Xc + g, Y0, Xc + g + t, Y1)
            out.append((typ, s, r))
    return out


def load(path):
    return json.load(open(path))
