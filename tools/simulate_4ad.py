"""Monte Carlo of Four Against Darkness dungeon generation, to size the print run.

python3 tools/simulate_4ad.py [--games 1000] [--seed 1] [--out reports/simulation_1000.json]

Follows the rulebook's mapping procedure on a 20 x 28 grid:
- d6 starting room drawn at the bottom of the grid; then the party picks an
  unexplored exit and rolls d66 for the next tile, placed in whichever of the 8
  rotations/mirrors connects to that exit and keeps the most squares; parts that
  overlap other tiles or leave the grid are truncated (the tile still counts).
- 2d6 Tile Content Table per new tile. Major Foes: Boss (11, any tile), Weird
  Monster (10, rooms), dragon's lair (12, rooms). On each Major Foe roll d6 plus
  the number met so far: 6+ is the Final Boss and the map stops growing.
- When no unexplored exit is left, empty tiles are searched (d6, -1 in corridors):
  5-6 finds a secret door to a new tile; 0-1 wandering monsters (5 weird, 6 boss
  count as Major Foes). If nothing is left to search, the dungeon ends.
- The party never dies early (a deliberate overestimate of map size).
Reports, per module, how many copies appear in one dungeon (all placed tiles stay
on the table), plus doors in play, tiles per game and truncations.
"""
import argparse, glob, json, math, os, random, sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "generator"))
import geom

GW, GH = 20, 28
SIDE = {"N": (0, -1), "S": (0, 1), "E": (1, 0), "W": (-1, 0)}       # grid y grows downwards (south)
OPP = {"N": "S", "S": "N", "E": "W", "W": "E"}


def covered_cells(L):
    """Squares a tile occupies: centre inside the outline/circles."""
    pts = [tuple(p) for p in L["outline"]]
    polys = [geom.round_vertices(pts, L.get("rounded", []))]
    for c in L.get("circles", []):
        polys.append([(c["center"][0] + c["r"] * math.cos(2 * math.pi * k / 72),
                       c["center"][1] + c["r"] * math.sin(2 * math.pi * k / 72)) for k in range(72)])
    xs = [p[0] for q in polys for p in q]; ys = [p[1] for q in polys for p in q]
    return [(i, j) for i in range(int(min(xs)), int(math.ceil(max(xs)))) for j in range(int(min(ys)), int(math.ceil(max(ys))))
            if any(geom.point_in([q], i + 0.5, j + 0.5) for q in polys)]


def orientations(cells, exits):
    """All 8 rotations/mirrors, each normalised to a 0-based bounding box."""
    out = []
    for mirror in (False, True):
        for rot in range(4):
            def tc(x, y):
                if mirror: x = -x
                for _ in range(rot): x, y = -y, x
                return x, y
            def ts(s):
                d = SIDE[s]; dx, dy = tc(*d)
                return {v: k for k, v in SIDE.items()}[(dx, dy)]
            cs = [tc(x + 0.5, y + 0.5) for x, y in cells]
            mnx = min(math.floor(x) for x, _ in cs); mny = min(math.floor(y) for _, y in cs)
            cc = [(math.floor(x) - mnx, math.floor(y) - mny) for x, y in cs]
            ex = []
            for (x, y), s, t in exits:
                px, py = tc(x + 0.5, y + 0.5)
                ex.append(((math.floor(px) - mnx, math.floor(py) - mny), ts(s), t))
            out.append((cc, ex))
    return out


def load_tiles(repo):
    tiles = {}
    for f in sorted(glob.glob(os.path.join(repo, "layouts", "*", "*.json"))):
        L = json.load(open(f))
        cells = covered_cells(L)
        cs = set(cells)
        exits = [((e["cell"][0], e["cell"][1]), e["side"], e["type"]) for e in L["exits"] if tuple(e["cell"]) in cs]
        tiles[L["id"]] = {"kind": L["kind"], "orients": orientations(cells, exits)}
    return tiles


def play(tiles, rng):
    occ = {}                    # (x, y) -> tile index
    placed = []                 # (id, kind, cells, truncated)
    frontier = []               # (cell, side, tile index, type) unexplored exits
    doors = 0

    def add(tid, orient, ox, oy, skip_exit=None):
        nonlocal doors
        cc, ex = orient
        cells = [(ox + x, oy + y) for x, y in cc]
        keep = [c for c in cells if 0 <= c[0] < GW and 0 <= c[1] < GH and c not in occ]
        idx = len(placed)
        for c in keep: occ[c] = idx
        placed.append((tid, tiles[tid]["kind"], keep, len(keep) < len(cells)))
        ks = set(keep)
        for (x, y), s, t in ex:
            c = (ox + x, oy + y)
            if c not in ks: continue
            if t in ("door", "entrance_door"): doors += 1
            if skip_exit is not None and (c, s) == skip_exit: continue
            n = (c[0] + SIDE[s][0], c[1] + SIDE[s][1])
            if 0 <= n[0] < GW and 0 <= n[1] < GH and n not in occ and t not in ("entrance", "entrance_door"):
                frontier.append((c, s, idx, t))
        return idx

    def place_new(tid, at_cell, side):
        """Connect tile tid through one of its exits to the free cell next to (at_cell, side)."""
        n = (at_cell[0] + SIDE[side][0], at_cell[1] + SIDE[side][1])
        best = []
        for orient in tiles[tid]["orients"]:
            cc, ex = orient
            for (x, y), s, t in ex:
                if s != OPP[side]: continue
                ox, oy = n[0] - x, n[1] - y
                score = sum(1 for (a, b) in cc if 0 <= ox + a < GW and 0 <= oy + b < GH and (ox + a, oy + b) not in occ)
                best.append((score, rng.random(), orient, ox, oy, ((n[0], n[1]), s)))
        if not best:      # no matching exit: attach any orientation by its first cell
            orient = rng.choice(tiles[tid]["orients"]); cc, _ = orient
            ox, oy = n[0] - cc[0][0], n[1] - cc[0][1]
            return add(tid, orient, ox, oy)
        best.sort(key=lambda b: (-b[0], b[1]))
        _, _, orient, ox, oy, used = best[0]
        return add(tid, orient, ox, oy, skip_exit=used)

    start = f"start-{rng.randint(1, 6)}"
    orient = tiles[start]["orients"][0]; cc, _ = orient
    w = max(x for x, _ in cc) + 1; h = max(y for _, y in cc) + 1
    add(start, orient, (GW - w) // 2, GH - h)
    majors, boss, searched = 0, False, set()
    door_conn = 0
    empties = []

    def major():
        nonlocal majors, boss
        if rng.randint(1, 6) + majors >= 6: boss = True
        majors += 1

    def content(idx):
        kind = placed[idx][1]; r = rng.randint(1, 6) + rng.randint(1, 6)
        if r == 11 or (kind == "room" and r in (10, 12)): major()
        elif r in (5, 9) or (kind == "corridor" and r in (4, 8, 10, 12)): empties.append(idx)

    guard = 0
    while not boss and guard < 500:
        guard += 1
        frontier = [f for f in frontier if (f[0][0] + SIDE[f[1]][0], f[0][1] + SIDE[f[1]][1]) not in occ]
        if frontier:
            f = frontier.pop(rng.randrange(len(frontier)))
            if f[3] in ("door", "entrance_door"): door_conn += 1
            tid = f"d66-{rng.randint(1, 6)}{rng.randint(1, 6)}"
            content(place_new(tid, f[0], f[1]))
            continue
        cand = [i for i in empties if i not in searched]
        if not cand: break
        i = rng.choice(cand); searched.add(i)
        r = rng.randint(1, 6) - (1 if placed[i][1] == "corridor" else 0)
        if r <= 1:
            w_ = rng.randint(1, 6)
            if w_ >= 5: major()
        elif r >= 5:   # secret door on a free side of that tile
            opts = [(c, s) for c in placed[i][2] for s in SIDE
                    if 0 <= c[0] + SIDE[s][0] < GW and 0 <= c[1] + SIDE[s][1] < GH and (c[0] + SIDE[s][0], c[1] + SIDE[s][1]) not in occ]
            if opts:
                c, s = rng.choice(opts); doors += 1; door_conn += 1
                tid = f"d66-{rng.randint(1, 6)}{rng.randint(1, 6)}"
                content(place_new(tid, c, s))
    return {"tiles": Counter(p[0] for p in placed), "n": len(placed), "truncated": sum(p[3] for p in placed),
            "doors": doors, "door_conn": door_conn, "boss": boss, "cells": len(occ)}


def pct(vals, q):
    v = sorted(vals); return v[min(len(v) - 1, int(math.ceil(q * len(v))) - 1)]


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--games", type=int, default=1000); ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--out", default="reports/simulation_1000.json")
    a = ap.parse_args()
    repo = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
    tiles = load_tiles(repo); rng = random.Random(a.seed)
    games = [play(tiles, rng) for _ in range(a.games)]
    ids = sorted(tiles, key=lambda s: (s.startswith("d66"), s))
    per = {}
    for tid in ids:
        v = [g["tiles"].get(tid, 0) for g in games]
        per[tid] = {"mean": sum(v) / len(v), "p90": pct(v, .90), "p95": pct(v, .95), "p99": pct(v, .99), "max": max(v),
                    "games_using": sum(1 for x in v if x)}
    summ = {k: {"mean": sum(g[k] for g in games) / len(games), "p50": pct([g[k] for g in games], .5),
                "p95": pct([g[k] for g in games], .95), "max": max(g[k] for g in games)} for k in ("n", "truncated", "doors", "door_conn", "cells")}
    summ["final_boss_found"] = sum(g["boss"] for g in games) / len(games)
    # copies needed so that a given share of games never runs short of ANY module
    def coverage(alloc):
        return sum(all(g["tiles"].get(t, 0) <= alloc[t] for t in ids) for g in games) / len(games)
    alloc95 = {t: per[t]["p95"] for t in ids}
    # uniform plan: k copies of every d66 module (+1 of each starting room)
    plans = {}
    for k in (1, 2, 3, 4):
        al = {t: (1 if t.startswith("start") else k) for t in ids}
        short = [sum(max(0, g["tiles"].get(t, 0) - al[t]) for t in ids) for g in games]
        plans[k] = {"modules_printed": sum(al.values()), "games_never_short": coverage(al),
                    "mean_tiles_short": sum(short) / len(short), "p95_tiles_short": pct(short, .95), "max_tiles_short": max(short)}
    res = {"games": a.games, "seed": a.seed, "per_module": per, "summary": summ,
           "plans_k_copies_each": plans,
           "coverage_if_print_p95_each": coverage(alloc95),
           "coverage_if_print_p99_each": coverage({t: per[t]["p99"] for t in ids}),
           "coverage_if_print_max_each": coverage({t: per[t]["max"] for t in ids})}
    os.makedirs(os.path.dirname(os.path.join(repo, a.out)), exist_ok=True)
    json.dump(res, open(os.path.join(repo, a.out), "w"), indent=1)
    print(f"{a.games} games: tiles/game mean {summ['n']['mean']:.1f} (p50 {summ['n']['p50']}, p95 {summ['n']['p95']}, max {summ['n']['max']}), "
          f"truncated/game {summ['truncated']['mean']:.1f}, doors/game {summ['doors']['mean']:.1f} (p95 {summ['doors']['p95']}), "
          f"squares used mean {summ['cells']['mean']:.0f}/560, Final Boss found in {summ['final_boss_found']:.0%}")
    print(f"{'module':8s} {'mean':>5s} {'p90':>4s} {'p95':>4s} {'p99':>4s} {'max':>4s} {'used in':>8s}")
    for t in ids:
        p = per[t]; print(f"{t:8s} {p['mean']:5.2f} {p['p90']:4d} {p['p95']:4d} {p['p99']:4d} {p['max']:4d} {p['games_using']:7d}")
    print(f"doors actually opened per game (exits taken through a door + secret doors): mean {summ['door_conn']['mean']:.1f}, "
          f"p50 {summ['door_conn']['p50']}, p95 {summ['door_conn']['p95']}, max {summ['door_conn']['max']}")
    for k, pl in plans.items():
        print(f"{k} of each d66 + 1 of each start = {pl['modules_printed']} modules: never short in {pl['games_never_short']:.1%} of games; "
              f"tiles short per game mean {pl['mean_tiles_short']:.2f}, p95 {pl['p95_tiles_short']}, max {pl['max_tiles_short']}")
    print("share of games fully covered if printing p95 / p99 / max of every module:",
          f"{res['coverage_if_print_p95_each']:.1%} / {res['coverage_if_print_p99_each']:.1%} / {res['coverage_if_print_max_each']:.1%}")
