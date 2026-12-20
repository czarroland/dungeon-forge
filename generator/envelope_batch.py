"""SolidCraft batch files for module envelopes (foundation, tray pockets, walls with
merged exit gaps), plus a checker for the exported STLs.

  python3 generator/envelope_batch.py write BATCH_DIR N_PER_BATCH LAYOUT.json...
      -> BATCH_DIR/env_batch_<k>.json (run each with the SolidCraft `batch` tool,
         `path` = that file, after a `new_design`) and BATCH_DIR/env_expected.json
  python3 generator/envelope_batch.py check BATCH_DIR STL_DIR
      -> compares each exported <id>_envelope.stl with the expected volume/bbox

Bodies sit 400 mm apart along X inside a batch; exports are written into
BATCH_DIR (SolidCraft may only write to its own temp folder).
"""
import json, math, os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geom
from geom import P, g, F, t, TOP, IF

pr = IF["tray_peg_diameter_mm"] / 2 + IF["pocket_radial_clearance_mm"]
pdep = IF["tray_peg_height_mm"] + IF["pocket_extra_depth_mm"]


def module_steps(L, ox, outdir):
    n = L["id"].replace("-", "_")
    sh, H, W = geom.shapes(L, ox)
    st = []
    r4 = lambda pp: [[round(x, 4), round(y, 4)] for x, y in pp]
    for i, s in enumerate(sh):
        fg = geom.inset(s, g)
        st += [{"command": "sketch.create", "params": {"plane": "XY", "name": f"Foot_{n}_{i}"}},
               {"command": "sketch.line", "params": {"points": r4(fg), "closed": True}},
               {"command": "sketch.finish", "params": {}},
               {"command": "solid.extrude", "params": {"sketch": f"Foot_{n}_{i}", "distance": TOP,
                    "operation": "new" if i == 0 else "join", **({"body_name": n} if i == 0 else {"targets": [n]}),
                    "name": f"Mass_{n}_{i}"}}]
    for i, s in enumerate(sh):
        st += [{"command": "sketch.create", "params": {"plane": "XY", "offset": F, "name": f"Inner_{n}_{i}"}},
               {"command": "sketch.line", "params": {"points": r4(geom.inset(s, g + t)), "closed": True}},
               {"command": "sketch.finish", "params": {}},
               {"command": "solid.extrude", "params": {"sketch": f"Inner_{n}_{i}", "distance": TOP - F + 1,
                    "operation": "cut", "targets": [n], "name": f"Room_{n}_{i}"}}]
    gaplen = 0.0
    for k, (typ, side, (x0, y0, x1, y1)) in enumerate(geom.gaps(L, ox)):
        if side == "N": y0, y1 = y0 - 0.5, y1 + 1
        elif side == "S": y0, y1 = y0 - 1, y1 + 0.5
        elif side == "E": x0, x1 = x0 - 0.5, x1 + 1
        else: x0, x1 = x0 - 1, x1 + 0.5
        gaplen += (x1 - x0) if side in "NS" else (y1 - y0)
        st.append({"command": "solid.box", "params": {"length": round(x1 - x0, 4), "width": round(y1 - y0, 4),
                   "height": TOP - F + 1, "corner": [round(x0, 4), round(y0, 4), F], "operation": "cut",
                   "targets": [n], "name": f"Exit_{n}_{k}"}})
    st += [{"command": "solid.cylinder", "params": {"radius": pr, "height": pdep + 1, "base": [ox, 0, -1],
             "operation": "cut", "targets": [n], "name": f"Pocket_{n}"}},
           {"command": "solid.pattern.rectangular", "params": {"features": [f"Pocket_{n}"], "dir1": [1, 0, 0],
             "count1": W + 1, "spacing1": P, "dir2": [0, 1, 0], "count2": H + 1, "spacing2": P, "name": f"Pockets_{n}"}},
           {"command": "export", "params": {"path": os.path.join(outdir, f"{L['id']}_envelope.stl"), "bodies": [n]}}]
    exp = {"id": L["id"], "ox": ox}
    if len(sh) == 1:
        fg, inn = geom.inset(sh[0], g), geom.inset(sh[0], g + t)
        exp["volume_no_pockets"] = geom.area(fg) * TOP - geom.area(inn) * (TOP - F) - \
            sum(((r[2] - r[0]) if s in "NS" else (r[3] - r[1])) * t * (TOP - F) for _, s, r in geom.gaps(L, ox))
    xs = [p[0] for s in sh for p in geom.inset(s, g)]; ys = [p[1] for s in sh for p in geom.inset(s, g)]
    exp["bbox"] = [[min(xs) - ox, min(ys), 0], [max(xs) - ox, max(ys), TOP]]
    return st, exp


def stl_stats(path):
    d = open(path, "rb").read(); n = struct.unpack_from("<I", d, 80)[0]
    v = 0.0; mn = [1e9] * 3; mx = [-1e9] * 3
    for i in range(n):
        a = struct.unpack_from("<9f", d, 84 + 50 * i + 12)
        p = [a[0:3], a[3:6], a[6:9]]
        v += (p[0][0] * (p[1][1] * p[2][2] - p[1][2] * p[2][1]) - p[0][1] * (p[1][0] * p[2][2] - p[1][2] * p[2][0])
              + p[0][2] * (p[1][0] * p[2][1] - p[1][1] * p[2][0])) / 6
        for q in p:
            for k in range(3): mn[k] = min(mn[k], q[k]); mx[k] = max(mx[k], q[k])
    return v, mn, mx


if __name__ == "__main__":
    if sys.argv[1] == "write":
        bdir, per, files = sys.argv[2], int(sys.argv[3]), sys.argv[4:]
        exps = []
        for b in range(0, len(files), per):
            steps = []
            for k, f in enumerate(files[b:b + per]):
                s, e = module_steps(geom.load(f), k * 400.0, bdir); steps += s; exps.append(e)
            json.dump({"commands": steps}, open(os.path.join(bdir, f"env_batch_{b // per}.json"), "w"))
            print(f"env_batch_{b // per}.json", len(steps), "steps")
        json.dump(exps, open(os.path.join(bdir, "env_expected.json"), "w"), indent=1)
    else:
        bdir, sdir = sys.argv[2], sys.argv[3]
        bad = 0
        for e in json.load(open(os.path.join(bdir, "env_expected.json"))):
            v, mn, mx = stl_stats(os.path.join(sdir, f"{e['id']}_envelope.stl"))
            mn[0] -= e["ox"]; mx[0] -= e["ox"]
            okb = all(abs(mn[k] - e["bbox"][0][k]) < 0.05 and abs(mx[k] - e["bbox"][1][k]) < 0.05 for k in range(3))
            ev = e.get("volume_no_pockets")
            okv = ev is None or (v <= ev * 1.001 and v >= ev * 0.985)
            bad += not (okb and okv)
            print(f"{e['id']:8s} vol {v:10.1f}  expected {ev if ev is None else round(ev, 1)!s:>10}  "
                  f"bbox {'ok' if okb else 'BAD ' + str([[round(x, 2) for x in mn], [round(x, 2) for x in mx]])}  {'OK' if okb and okv else 'FAIL'}")
        print("failures:", bad)
