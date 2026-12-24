"""Base clearance regression for every layout (issue #1).

python3 tools/clearance_check.py [LAYOUT.json ...]   (default: all layouts)

For each round base gauge in the interface (28 and 32 mm) plus the handling
allowance on each side, a disc is swept along every path a figure takes: each
walkable cell centre, every step between 4-adjacent walkable cells, and from
each exit cell out through its gap to the module edge. The disc must stay inside
the free floor (room interiors + exit gaps) and clear of gate posts and
pilasters. Prints a table and exits non-zero on any failure.
"""
import glob, math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "generator"))
import geom
from geom import IF, P, g, t, inset, point_in


def seg_dist(px, py, a, b):
    (x1, y1), (x2, y2) = a, b; dx, dy = x2 - x1, y2 - y1; L2 = dx * dx + dy * dy
    u = 0 if L2 == 0 else max(0, min(1, ((px - x1) * dx + (py - y1) * dy) / L2))
    return math.hypot(px - (x1 + u * dx), py - (y1 + u * dy))


def check(L):
    sh, H, W = geom.shapes(L)
    free = [inset(s, g + t) for s in sh]
    gaps = [r for _, _, r in geom.gaps(L)]
    gap_polys = [[(r[0], r[1]), (r[2], r[1]), (r[2], r[3]), (r[0], r[3])] for r in gaps]
    blocks = [[(r[0], r[1]), (r[2], r[1]), (r[2], r[3]), (r[0], r[3])] for r in geom.door_posts(L)] + geom.pilasters(L)
    in_free = lambda x, y: any(point_in([q], x, y) for q in free + gap_polys)
    # boundary segments of the free region: polygon edges whose midpoint is not inside another free shape
    segs = []
    for k, q in enumerate(free + gap_polys):
        others = [o for m, o in enumerate(free + gap_polys) if m != k]
        pieces = []
        for i in range(len(q)):          # classify short pieces, so a door gap splits a long wall edge
            a0, b0 = q[i], q[(i + 1) % len(q)]; n_ = max(1, int(math.dist(a0, b0) / 0.5))
            pieces += [((a0[0] + (b0[0] - a0[0]) * k / n_, a0[1] + (b0[1] - a0[1]) * k / n_),
                        (a0[0] + (b0[0] - a0[0]) * (k + 1) / n_, a0[1] + (b0[1] - a0[1]) * (k + 1) / n_)) for k in range(n_)]
        for a, b in pieces:
            mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
            nx, ny = -(b[1] - a[1]), (b[0] - a[0]); nl = math.hypot(nx, ny) or 1
            # an edge bounds the free region if just outside it is not free
            ox_, oy_ = mx - nx / nl * 0.05 * (1 if geom.area(q) > 0 else -1), my - ny / nl * 0.05 * (1 if geom.area(q) > 0 else -1)
            if not any(point_in([o], ox_, oy_) for o in others):
                segs.append((a, b))
    # the outer edge of an exit gap is the module boundary: the next tile continues there
    outer = []
    for _, side, r in geom.gaps(L):
        outer.append({"N": ((r[0], r[3]), (r[2], r[3])), "S": ((r[0], r[1]), (r[2], r[1])),
                      "E": ((r[2], r[1]), (r[2], r[3])), "W": ((r[0], r[1]), (r[0], r[3]))}[side])
    on = lambda s_, o_: all(seg_dist(p_[0], p_[1], *o_) < 1e-6 for p_ in s_)
    segs = [s_ for s_ in segs if not any(on(s_, o_) for o_ in outer)]
    for b in blocks:
        for i in range(len(b)): segs.append((b[i], b[(i + 1) % len(b)]))
    cells = geom.walkable_cells(L)
    cc = lambda c: ((c[0] + 0.5) * P, (H - c[1] - 0.5) * P)
    paths = [[cc(c)] for c in cells]
    cs = set(cells)
    for (i, j) in cells:
        for d in ((1, 0), (0, 1)):
            if (i + d[0], j + d[1]) in cs:
                a, b = cc((i, j)), cc((i + d[0], j + d[1]))
                paths.append([(a[0] + (b[0] - a[0]) * k / 8, a[1] + (b[1] - a[1]) * k / 8) for k in range(9)])
    for e in L["exits"]:
        if tuple(e["cell"]) not in cs: continue
        a = cc(e["cell"]); dx, dy = {"N": (0, 1), "S": (0, -1), "E": (1, 0), "W": (-1, 0)}[e["side"]]
        reach = P / 2 - g - 0.01
        paths.append([(a[0] + dx * reach * k / 8, a[1] + dy * reach * k / 8) for k in range(9)])
    res = {}
    for gauge in IF.get("base_gauges_mm", [28, 32]):
        r = gauge / 2 + IF.get("base_handling_allowance_mm", 1.5)
        worst, fails = 1e9, 0
        for path in paths:
            for (x, y) in path:
                inside_ok = in_free(x, y) or any(seg_dist(x, y, *s) < 1e-6 for s in segs)
                # the disc edge may sit exactly on the module edge at exits (continues into the next tile)
                d = min(seg_dist(x, y, *s) for s in segs) if segs else 1e9
                edge_ok = d >= r - 1e-6
                if not (inside_ok and edge_ok): fails += 1
                worst = min(worst, d - r)
        res[gauge] = (fails, worst)
    return len(cells), len(paths), res


if __name__ == "__main__":
    files = sys.argv[1:] or sorted(glob.glob("layouts/starting/*.json")) + sorted(glob.glob("layouts/d66/*.json"))
    bad = 0
    print(f"interface {geom.INTERFACE}: pitch {P} mm, wall {t} mm, clear 1-cell width {P - 2 * g - 2 * t:.2f} mm, "
          f"allowance {IF.get('base_handling_allowance_mm', 1.5)} mm/side")
    print(f"{'layout':9s} {'cells':>5s} {'paths':>5s} " + " ".join(f"{str(gg) + ' mm':>18s}" for gg in IF.get("base_gauges_mm", [28, 32])))
    for f in files:
        L = geom.load(f); n, np_, res = check(L)
        row = []
        for gg in IF.get("base_gauges_mm", [28, 32]):
            fails, worst = res[gg]; bad += fails > 0
            row.append(f"{'PASS' if fails == 0 else 'FAIL ' + str(fails):>8s} {worst:+7.2f} mm")
        print(f"{L['id']:9s} {n:5d} {np_:5d} " + " ".join(row))
    print("failing layouts x gauges:", bad)
    sys.exit(1 if bad else 0)
