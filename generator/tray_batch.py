"""SolidCraft batch files for the 4AD map tray (20 x 28 cells) at the interface pitch.

  python3 generator/tray_batch.py write BATCH_DIR [SECTIONS_PER_BATCH]
  python3 generator/tray_batch.py check BATCH_DIR

Each section: open lattice of ribs on the grid lines, a locating peg on every
interior vertex, a wall around the outside of the map (top flush with module
foundations), jigsaw knobs on east/north seams and pads with sockets on
west/south seams. Explicit features only (no patterns), so every boolean lands
in the section's own body. Section sizes are chosen to fit the A2L bed.
"""
import json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geom
from geom import IF, P
from envelope_batch import stl_stats

rw, rh = IF["tray_rib_width_mm"], IF["tray_rib_height_mm"]
pd, ph, pc = IF["tray_peg_diameter_mm"], IF["tray_peg_height_mm"], IF["tray_peg_chamfer_mm"]
F = IF["foundation_top_mm"]; wt = 4.0
nw, nl, hd, clr, padL, padW = 4.0, 2.0, 6.0, 0.2, 10.0, 14.0
MAP = (20, 28); BED = (330.0, 320.0); MARGIN = 5.0


def split(n, maxc):
    k = math.ceil(n / maxc); base, extra = divmod(n, k)
    return [base + 1] * extra + [base] * (k - extra)


def max_cells(limit):
    return int((limit - MARGIN - wt - (nl + hd - 0.5)) // P)


COLS = split(MAP[0], max_cells(BED[0])); ROWS = split(MAP[1], max_cells(BED[1]))


def seg(r, d):
    return r * r * math.acos(d / r) - d * math.sqrt(r * r - d * d)


def section(name, C, R, rimW, rimE, rimS, rimN, ox):
    L, H = C * P, R * P; st = []; RH = rh + F
    def box(nm, x0, y0, z0, x1, y1, z1, op):
        p = {"length": round(x1 - x0, 4), "width": round(y1 - y0, 4), "height": round(z1 - z0, 4),
             "corner": [round(x0 + ox, 4), round(y0, 4), round(z0, 4)], "operation": op, "name": f"{nm}_{name}"}
        if op == "new": p["body_name"] = name
        else: p["targets"] = [name]
        st.append({"command": "solid.box", "params": p})
    def cyl(nm, x, y, z, d, h, op, top=None):
        p = {"base": [round(x + ox, 4), round(y, 4), z], "height": h, "operation": op, "targets": [name], "name": f"{nm}_{name}"}
        if top is None: p["diameter"] = d; st.append({"command": "solid.cylinder", "params": p})
        else: p["radius"] = d / 2; p["top_radius"] = top; st.append({"command": "solid.cone", "params": p})
    box("HalfW", 0, 0, 0, rw / 2, H, rh, "new")
    box("HalfE", L - rw / 2, 0, 0, L, H, rh, "join")
    box("HalfS", 0, 0, 0, L, rw / 2, rh, "join")
    box("HalfN", 0, H - rw / 2, 0, L, H, rh, "join")
    for i in range(1, C): box(f"RibX{i}", i * P - rw / 2, 0, 0, i * P + rw / 2, H, rh, "join")
    for j in range(1, R): box(f"RibY{j}", 0, j * P - rw / 2, 0, L, j * P + rw / 2, rh, "join")
    V = (C - 1) * rw * H * rh + (R - 1) * rw * L * rh - (C - 1) * (R - 1) * rw * rw * rh \
        + 2 * (rw / 2) * H * rh + 2 * (rw / 2) * L * rh - 2 * (R - 1) * (rw / 2) * rw * rh \
        - 2 * (C - 1) * (rw / 2) * rw * rh - 4 * (rw / 2) * (rw / 2) * rh
    ext0 = -wt if rimS else 0; ext1 = H + wt if rimN else H
    if rimW: box("RimW", -wt, ext0, 0, 0, ext1, RH, "join"); V += wt * (ext1 - ext0) * RH
    if rimE: box("RimE", L, ext0, 0, L + wt, ext1, RH, "join"); V += wt * (ext1 - ext0) * RH
    if rimS: box("RimS", 0, -wt, 0, L, 0, RH, "join"); V += wt * L * RH
    if rimN: box("RimN", 0, H, 0, L, H + wt, RH, "join"); V += wt * L * RH
    r1, r2 = pd / 2, pd / 2 - pc
    for i in range(1, C):
        for j in range(1, R):
            cyl(f"Peg{i}_{j}", i * P, j * P, rh, pd, ph - pc, "join")
            cyl(f"Tip{i}_{j}", i * P, j * P, rh + ph - pc, pd, pc, "join", top=r2)
    V += (C - 1) * (R - 1) * (math.pi * r1 * r1 * (ph - pc) + math.pi * pc / 3 * (r1 * r1 + r1 * r2 + r2 * r2))
    hr = hd / 2; knob = nl * nw * rh + math.pi * hr * hr * rh - seg(hr, hr - 0.5) * rh
    sr = hr + clr; sock = nl * (nw + 2 * clr) * rh + math.pi * sr * sr * rh - seg(sr, hr - 0.5) * rh
    pad = (padL - rw / 2) * padW * rh
    if not rimE:
        for j in range(R):
            yc = (j + 0.5) * P
            box(f"KnE{j}", L - 1, yc - nw / 2, 0, L + nl, yc + nw / 2, rh, "join")
            cyl(f"KhE{j}", L + nl + hr - 0.5, yc, 0, hd, rh, "join")
        V += R * knob
    if not rimN:
        for i in range(C):
            xc = (i + 0.5) * P
            box(f"KnN{i}", xc - nw / 2, H - 1, 0, xc + nw / 2, H + nl, rh, "join")
            cyl(f"KhN{i}", xc, H + nl + hr - 0.5, 0, hd, rh, "join")
        V += C * knob
    if not rimW:
        for j in range(R):
            yc = (j + 0.5) * P
            box(f"PdW{j}", 0, yc - padW / 2, 0, padL, yc + padW / 2, rh, "join")
            box(f"SnW{j}", -1, yc - nw / 2 - clr, -1, nl, yc + nw / 2 + clr, rh + 1, "cut")
            cyl(f"ShW{j}", nl + hr - 0.5, yc, -1, hd + 2 * clr, rh + 2, "cut")
        V += R * (pad - sock)
    if not rimS:
        for i in range(C):
            xc = (i + 0.5) * P
            box(f"PdS{i}", xc - padW / 2, 0, 0, xc + padW / 2, padL, rh, "join")
            box(f"SnS{i}", xc - nw / 2 - clr, -1, -1, xc + nw / 2 + clr, nl, rh + 1, "cut")
            cyl(f"ShS{i}", xc, nl + hr - 0.5, -1, hd + 2 * clr, rh + 2, "cut")
        V += C * (pad - sock)
    kx = nl + hd - 0.5
    mn = [-wt if rimW else 0, -wt if rimS else 0, 0]; mx = [L + wt if rimE else L + kx, H + wt if rimN else H + kx, RH if (rimW or rimE or rimS or rimN) else rh + ph]
    return st, {"name": name, "ox": ox, "volume": V, "bbox": [mn, mx], "size": [mx[0] - mn[0], mx[1] - mn[1]], "cells": [C, R]}


if __name__ == "__main__":
    bdir = sys.argv[2]
    if sys.argv[1] == "write":
        per = int(sys.argv[3]) if len(sys.argv) > 3 else 3
        secs = []
        for j, R in enumerate(ROWS):
            for i, C in enumerate(COLS):
                secs.append((f"tray_c{i}r{j}", C, R, i == 0, i == len(COLS) - 1, j == 0, j == len(ROWS) - 1))
        exps = []
        for b in range(0, len(secs), per):
            steps = []
            for k, s in enumerate(secs[b:b + per]):
                st, e = section(*s, ox=k * 400.0)
                st.append({"command": "export", "params": {"path": os.path.join(bdir, s[0] + ".stl"), "bodies": [s[0]]}})
                steps += st; exps.append(e)
            json.dump({"commands": steps}, open(os.path.join(bdir, f"tray_batch_{b // per}.json"), "w"))
            print(f"tray_batch_{b // per}.json", len(steps), "steps")
        json.dump(exps, open(os.path.join(bdir, "tray_expected.json"), "w"), indent=1)
        print("columns", COLS, "rows", ROWS, "sections", len(secs),
              "largest", max(e["size"][0] for e in exps), "x", max(e["size"][1] for e in exps), "mm")
    else:
        bad = 0
        for e in json.load(open(os.path.join(bdir, "tray_expected.json"))):
            v, mn, mx = stl_stats(os.path.join(bdir, e["name"] + ".stl"))
            mn[0] -= e["ox"]; mx[0] -= e["ox"]
            okv = abs(v - e["volume"]) / e["volume"] < 0.003
            okb = all(abs(mn[k] - e["bbox"][0][k]) < 0.05 and abs(mx[k] - e["bbox"][1][k]) < 0.05 for k in range(3))
            okbed = e["size"][0] <= BED[0] - MARGIN and e["size"][1] <= BED[1] - MARGIN
            bad += not (okv and okb and okbed)
            print(f"{e['name']:11s} {e['cells'][0]}x{e['cells'][1]} vol {v:9.0f} exp {e['volume']:9.0f} "
                  f"size {e['size'][0]:.1f}x{e['size'][1]:.1f} {'OK' if okv and okb and okbed else 'FAIL'}")
        print("failures:", bad)
