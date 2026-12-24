"""Shared 2D geometry for module generation (pure Python, also imported inside Blender).

A layout (layouts/*.json, grid cells, y down) becomes world polygons in mm (y up,
counter-clockwise): the outline with rounded vertices sampled as arcs, plus any
circles. Exits on the same side and line in neighbouring cells merge into one gap
so wide openings have no wall stubs.
"""
import json, math, os

HERE = os.path.dirname(os.path.abspath(__file__))
INTERFACE = os.environ.get("DF_INTERFACE", "interface_v1.json")   # v0 = first printed prototypes
IF = json.load(open(os.path.join(HERE, INTERFACE)))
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


# ---------------------------------------------------------------- shared features
def point_in(polys, x, y):
    """Even-odd point-in-polygon over several polygons."""
    inside = False
    for poly in polys:
        n = len(poly)
        for i in range(n):
            (x1, y1), (x2, y2) = poly[i], poly[(i + 1) % n]
            if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
                inside = not inside
    return inside


def door_posts(L, ox=0.0):
    """Gate-post rectangles (x0, y0, x1, y1) beside every door gap, on the room side, sunk 0.3 into the wall."""
    dp = IF["door_post_mm"]; jw, jd = dp["width"], dp["depth"]; out = []
    for typ, side, (x0, y0, x1, y1) in gaps(L, ox):
        if typ not in ("door", "entrance_door"): continue
        if side in "NS":   # within the wall band (plus jd into the room if the interface asks for it)
            yy0, yy1 = (y0 - jd, y1) if side == "N" else (y0, y1 + jd)
            out += [(x0 - jw, yy0, x0, yy1), (x1, yy0, x1 + jw, yy1)]
        else:
            xx0, xx1 = (x0 - jd, x1) if side == "E" else (x0, x1 + jd)
            out += [(xx0, y0 - jw, xx1, y0), (xx0, y1, xx1, y1 + jw)]
    return out


def pilasters(L, ox=0.0):
    """Square pilasters in real (~90 deg) room corners, clear of exit gaps. Rooms only."""
    if L["kind"] != "room": return []
    sh, _, _ = shapes(L, ox)
    Fg = [inset(s, g) for s in sh]; In = [inset(s, g + t) for s in sh]
    w = IF["pilaster_mm"]["size"]
    gb = [(x0 - 2, y0 - 2, x1 + 2, y1 + 2) for _, _, (x0, y0, x1, y1) in gaps(L, ox)]
    out = []
    for poly in In:
        n = len(poly)
        for i in range(n):
            c = poly[i]; pa = poly[i - 1]; pb = poly[(i + 1) % n]
            la = math.dist(c, pa); lb = math.dist(pb, c)
            if la < 2 * w or lb < 2 * w: continue
            ua = ((c[0] - pa[0]) / la, (c[1] - pa[1]) / la); ub = ((pb[0] - c[0]) / lb, (pb[1] - c[1]) / lb)
            if ua[0] * ub[1] - ua[1] * ub[0] < 0.95: continue   # right-angle corners only
            px, py = c[0] + (ua[0] - ub[0]) * 0.8, c[1] + (ua[1] - ub[1]) * 0.8   # behind the corner: must be wall
            if not point_in(Fg, px, py) or any(point_in([q], px, py) for q in In): continue
            q = [(c[0] - ua[0] * u + ub[0] * v, c[1] - ua[1] * u + ub[1] * v)
                 for u, v in ((-0.3, -0.3), (w, -0.3), (w, w), (-0.3, w))]
            qx = [p[0] for p in q]; qy = [p[1] for p in q]
            if any(min(qx) < b[2] and max(qx) > b[0] and min(qy) < b[3] and max(qy) > b[1] for b in gb): continue
            out.append(q)
    return out


def door_slots(L, ox=0.0):
    """Slot boxes (x0, y0, x1, y1) cut into both wall ends of every door gap for removable doors."""
    ds = IF["door_slot_mm"]; jd = IF["door_post_mm"]["depth"]; out = []
    for typ, side, (x0, y0, x1, y1) in gaps(L, ox):
        if typ not in ("door", "entrance_door"): continue
        if side in "NS":
            lo = y0 - jd if side == "N" else y0; hi = y1 if side == "N" else y1 + jd   # wall band + post
            c = (lo + hi) / 2
            out += [(x0 - ds["depth"], c - ds["width"] / 2, x0 + 0.5, c + ds["width"] / 2),
                    (x1 - 0.5, c - ds["width"] / 2, x1 + ds["depth"], c + ds["width"] / 2)]
        else:
            lo = x0 - jd if side == "E" else x0; hi = x1 if side == "E" else x1 + jd
            c = (lo + hi) / 2
            out += [(c - ds["width"] / 2, y0 - ds["depth"], c + ds["width"] / 2, y0 + 0.5),
                    (c - ds["width"] / 2, y1 - 0.5, c + ds["width"] / 2, y1 + ds["depth"])]
    return out


def walkable_cells(L):
    """Cells whose whole square lies inside the outline/circles (grid units)."""
    pts = [tuple(p) for p in L["outline"]]
    polys = [round_vertices(pts, L.get("rounded", []))]
    for c in L.get("circles", []):
        polys.append([(c["center"][0] + c["r"] * math.cos(2 * math.pi * k / 72),
                       c["center"][1] + c["r"] * math.sin(2 * math.pi * k / 72)) for k in range(72)])
    xs = [p[0] for q in polys for p in q]; ys = [p[1] for q in polys for p in q]
    inside = lambda x, y: any(point_in([q], x, y) for q in polys)
    out = []
    for i in range(int(min(xs)), int(math.ceil(max(xs)))):
        for j in range(int(min(ys)), int(math.ceil(max(ys)))):
            e = 0.02
            if all(inside(i + u, j + v) for u in (e, 0.5, 1 - e) for v in (e, 0.5, 1 - e)):
                out.append((i, j))
    return out


def underside_id(L):
    """(big, small) underside label: d66 tiles show their chart code, starting rooms START n."""
    return (str(L["roll"]), "d66") if L["table"] == "d66" else (f"S{L['roll']}", "START")
