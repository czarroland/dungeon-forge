"""Pack the whole print run into plates and build ONE multi-plate Bambu Studio project.

python3 tools/print_plan.py [--d66-copies 3] [--doors 12] [--door-thickness 24] [--no-slice]

Distinct plates are packed once and printed several times:
  * "d66 set" plates: one of each d66 module -> print each plate --d66-copies times
  * "starts + doors" plates: the 6 starting rooms and the doors -> print once
  * "tray" plates: one tray section each (black only) -> print once
Packing: max-rects with 90 deg rotation, 4 mm gaps, 5 mm bed margin, and the
prime-tower corner kept free (tray plates: one section each, 2 mm margin) on multi-colour plates. Bambu Studio's own
--load-assemble-list builds the project (parts merged per object, AMS slots
1 black, 2 slate, 3 beige, 4 white), flush into infill is switched on for every
object, then every plate is sliced. Writes print_plan/goblin_forge_print_plan.3mf,
.gcode.3mf, plan.json and PLAN.md.
"""
import argparse, json, math, os, re, shutil, struct, subprocess, sys, zipfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(REPO, "print_plan")
PRO = os.path.join(REPO, "profiles", "a2l-04mm")
SLOTS = {"black": 1, "slate": 2, "beige": 3, "white": 4}
BED = (330.0, 320.0); MARGIN = 5.0; GAP = 4.0
TOWERS = [(5.0, 220.0, 60.0, 315.0), (5.0, 5.0, 60.0, 60.0), (270.0, 5.0, 325.0, 60.0), (270.0, 220.0, 325.0, 315.0)]
# prime-tower keep-out candidates on multi-colour plates (back-left is Bambu's default); the packer
# picks, per plate, the corner that lets the most model area fit and writes it to the project


def stl_read(path):
    d = open(path, "rb").read(); n = struct.unpack_from("<I", d, 80)[0]
    return d, n


def _tri(d, n):
    import numpy as np
    return np.frombuffer(d, dtype=np.dtype([("v", "<12f4"), ("a", "<u2")]), count=n, offset=84)


def stl_bbox(path):
    d, n = stl_read(path)
    v = _tri(d, n)["v"][:, 3:].reshape(-1, 3)
    return [float(x) for x in v.min(axis=0)], [float(x) for x in v.max(axis=0)]


def stl_rot90(src, dst):
    import numpy as np
    d, n = stl_read(src); t = _tri(d, n).copy()
    v = t["v"].reshape(-1, 4, 3); x = v[:, :, 0].copy()
    v[:, :, 0] = -v[:, :, 1]; v[:, :, 1] = x        # normal + 3 vertices: (x, y) -> (-y, x)
    t["v"] = v.reshape(-1, 12)
    with open(dst, "wb") as f: f.write(d[:84]); f.write(t.tobytes())


class Item:
    def __init__(self, name, parts, copies):
        self.name, self.parts, self.copies = name, parts, copies   # parts: [(path, slot)]
        mn = [1e9] * 2; mx = [-1e9] * 2
        for p, _ in parts:
            a, b = stl_bbox(p)
            for k in range(2): mn[k] = min(mn[k], a[k]); mx[k] = max(mx[k], b[k])
        self.mn, self.w, self.h = mn, mx[0] - mn[0], mx[1] - mn[1]
        self.rot = False

    def rotated(self):
        os.makedirs(os.path.join(OUT, "parts"), exist_ok=True)
        rp = []
        for p, s in self.parts:
            dst = os.path.join(OUT, "parts", os.path.basename(p).replace(".stl", "_r90.stl"))
            stl_rot90(p, dst); rp.append((dst, s))
        it = Item(self.name, rp, self.copies); it.rot = True; return it


def pack_one(todo, keep_out, margin=MARGIN):
    MARGIN = margin
    W, H = BED[0] - 2 * MARGIN, BED[1] - 2 * MARGIN
    free = [(0.0, 0.0, W, H)]
    if keep_out:
        x0, y0, x1, y1 = keep_out
        free = split_free(free, (x0 - MARGIN, y0 - MARGIN, x1 - x0, y1 - y0))
    placed, rest = [], []
    for it in todo:
        best = None
        for c in (it, it.rotated() if not it.rot and abs(it.w - it.h) > 1 else None):
            if c is None: continue
            w, h = c.w + GAP, c.h + GAP
            for (fx, fy, fw, fh) in free:
                if w <= fw + GAP and h <= fh + GAP:
                    score = min(fw - w, fh - h)
                    if best is None or score < best[0]: best = (score, c, fx, fy, w, h)
        if best is None: rest.append(it); continue
        _, c, fx, fy, w, h = best
        placed.append((c, fx + MARGIN, fy + MARGIN))
        free = split_free(free, (fx, fy, w, h))
    return placed, rest


def pack(items, keep_outs, margin=MARGIN):
    """Max-rects (best short side fit), trying each prime-tower corner per plate.
    Returns [(placed [(item, x, y)], keep_out)]; positions are the item's min corner."""
    plates = []
    todo = sorted(items, key=lambda it: -max(it.w, it.h) * min(it.w, it.h))
    while todo:
        tries = [(pack_one(todo, ko, margin), ko) for ko in (keep_outs or [None])]
        (placed, rest), ko = max(tries, key=lambda t: (sum(c.w * c.h for c, _, _ in t[0][0]), -len(t[0][1])))
        if not placed: raise SystemExit("an item does not fit on the bed: " + ", ".join(i.name for i in rest))
        plates.append((placed, ko)); todo = rest
    return plates


def split_free(free, r):
    rx, ry, rw, rh = r; out = []
    for (fx, fy, fw, fh) in free:
        if rx >= fx + fw or rx + rw <= fx or ry >= fy + fh or ry + rh <= fy:
            out.append((fx, fy, fw, fh)); continue
        if rx > fx: out.append((fx, fy, rx - fx, fh))
        if rx + rw < fx + fw: out.append((rx + rw, fy, fx + fw - rx - rw, fh))
        if ry > fy: out.append((fx, fy, fw, ry - fy))
        if ry + rh < fy + fh: out.append((fx, ry + rh, fw, fy + fh - ry - rh))
    return [a for a in out if not any(a != b and a[0] >= b[0] and a[1] >= b[1] and a[0] + a[2] <= b[0] + b[2]
                                      and a[1] + a[3] <= b[1] + b[3] for b in out) and a[2] > 1 and a[3] > 1]


def module_item(mid, copies):
    d = os.path.join(REPO, "exports", "modules", mid)
    parts = [(os.path.join(d, f"{mid}_{r}.stl"), s) for r, s in SLOTS.items() if os.path.exists(os.path.join(d, f"{mid}_{r}.stl"))]
    return Item(mid, parts, copies)


def bambu(*args):
    r = subprocess.run(["flatpak", "run", "--command=bambu-studio", "com.bambulab.BambuStudio", *args],
                       cwd=OUT, capture_output=True, text=True)
    for f in ("result.json",):
        p = os.path.join(OUT, f)
        if os.path.exists(p): os.replace(p, os.path.join(OUT, "bambu_" + f))
    return r


def plate_label(p):
    """Short plate label shown in Bambu Studio: how many to print first, then what is on it."""
    items = [i.replace(" (rotated)", "") for i in p["items"]]
    doors = sum(1 for i in items if i.startswith("door_")); rest = [i.replace("_", " ") for i in items if not i.startswith("door_")]
    return f"PRINT x{p['copies']} - " + ", ".join(rest) + (f" + {doors} doors" if doors else "")


def label_plates(path, labels):
    """Write plate names into a Bambu 3MF (the CLI's assemble list drops them). Rewrites the zip in place."""
    from xml.sax.saxutils import quoteattr
    def fix(m):
        blk = m.group(0); pid = int(re.search(r'plater_id" value="(\d+)"', blk).group(1))
        return re.sub(r'<metadata key="plater_name" value="[^"]*"/>',
                      lambda _: f'<metadata key="plater_name" value={quoteattr(labels[pid - 1])}/>', blk, count=1)
    tmp = path + ".tmp"
    with zipfile.ZipFile(path) as zi, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zo:
        for info in zi.infolist():
            data = zi.read(info.filename)
            if info.filename == "Metadata/model_settings.config":
                data = re.sub(r"<plate>.*?</plate>", fix, data.decode(), flags=re.S).encode()
            zo.writestr(info, data)
    os.replace(tmp, path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--d66-copies", type=int, default=3); ap.add_argument("--doors", type=int, default=12)
    ap.add_argument("--door-thickness", default="24"); ap.add_argument("--no-slice", action="store_true")
    a = ap.parse_args()
    shutil.rmtree(OUT, ignore_errors=True); os.makedirs(OUT)
    d66 = [module_item(f"d66-{i}{j}", a.d66_copies) for i in range(1, 7) for j in range(1, 7)]
    starts = [module_item(f"start-{i}", 1) for i in range(1, 7)]
    dd = os.path.join(REPO, "exports", "doors")
    doors = [Item(f"door_{k + 1}", [(os.path.join(dd, f"door_t{a.door_thickness}_beige.stl"), 3),
                                    (os.path.join(dd, f"door_t{a.door_thickness}_black.stl"), 1)], 1) for k in range(a.doors)]
    tray = [Item(os.path.basename(p)[:-4], [(p, 1)], 1) for p in sorted(
        os.path.join(REPO, "exports", "tray", f) for f in os.listdir(os.path.join(REPO, "exports", "tray")) if f.endswith(".stl"))]
    groups = [("d66 set", a.d66_copies, pack(d66, TOWERS)), ("starting rooms + doors", 1, pack(starts + doors, TOWERS)),
              ("map tray", 1, pack(tray, None, margin=2.0))]
    plates, aidx = [], 0
    for gname, copies, gplates in groups:
        for k, (pl, ko) in enumerate(gplates):
            objs = []
            for it, x, y in pl:
                aidx += 1
                for path, slot in it.parts:
                    objs.append({"path": path, "count": 1, "filaments": [slot], "assemble_index": [aidx],
                                 "pos_x": [round(x - it.mn[0], 3)], "pos_y": [round(y - it.mn[1], 3)], "pos_z": [0], "subtype": "normal_part"})
            plates.append({"group": gname, "copies": copies, "name": f"{gname} {k + 1}/{len(gplates)} - print x{copies}",
                           "items": [it.name + (" (rotated)" if it.rot else "") for it, _, _ in pl], "objects": objs,
                           "tower": [ko[0] + 3, ko[1] + 3] if ko else [15.0, 261.736]})
    json.dump({"plates": [{"plate_name": p["name"], "need_arrange": False, "objects": p["objects"]} for p in plates]},
              open(os.path.join(OUT, "assemble_list.json"), "w"), indent=1)
    settings = f"{PRO}/machine.json;{PRO}/process.json"; fil = ";".join(f"{PRO}/filament_{i}.json" for i in range(1, 5))
    proj = os.path.join(OUT, "goblin_forge_print_plan.3mf"); raw = os.path.join(OUT, "assembled.3mf")
    r = bambu("--load-settings", settings, "--load-filaments", fil, "--load-assemble-list", os.path.join(OUT, "assemble_list.json"),
              "--export-3mf", raw)
    if not os.path.exists(raw): sys.exit("assemble failed:\n" + r.stdout[-1500:] + r.stderr[-1500:])
    zi, zo = zipfile.ZipFile(raw), zipfile.ZipFile(proj, "w", zipfile.ZIP_DEFLATED)
    for info in zi.infolist():
        data = zi.read(info.filename)
        if info.filename == "Metadata/project_settings.config":     # prime tower corner per plate
            cfg = json.loads(data.decode())
            cfg["wipe_tower_x"] = [str(round(p["tower"][0], 3)) for p in plates]
            cfg["wipe_tower_y"] = [str(round(p["tower"][1], 3)) for p in plates]
            data = json.dumps(cfg, indent=4).encode()
        if info.filename == "Metadata/model_settings.config":
            s = data.decode()
            s = re.sub(r'(<object id="\d+">)', r'\1\n    <metadata key="flush_into_infill" value="1"/>', s)
            data = s.encode()
        zo.writestr(info, data)
    zo.close(); os.remove(raw)
    labels = [plate_label(p) for p in plates]
    label_plates(proj, labels)
    report = {"plates": [{k: p[k] for k in ("name", "group", "copies", "items")} for p in plates]}
    if not a.no_slice:
        gc = os.path.join(OUT, "goblin_forge_print_plan.gcode.3mf")
        r = bambu("--load-settings", settings, "--load-filaments", fil, "--slice", "0", "--export-3mf", gc, proj)
        if not os.path.exists(gc): sys.exit("slice failed:\n" + r.stdout[-1500:] + r.stderr[-1500:])
        label_plates(gc, labels)
        z = zipfile.ZipFile(gc)
        for i, p in enumerate(report["plates"], 1):
            g = z.read(f"Metadata/plate_{i}.gcode").decode(errors="ignore")
            tmp = os.path.join(OUT, f".plate_{i}.gcode"); open(tmp, "w").write(g)
            b = subprocess.run([sys.executable, os.path.join(REPO, "tools", "gcode_budget.py"), tmp], capture_output=True, text=True).stdout
            os.remove(tmp)
            m = re.search(r"all\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+total ([\d.]+) g", b)
            tm = re.search(r"model printing time: ([^;\n]+)", g); tc = re.search(r"tool changes: (\d+)", b)
            slots = {int(x.group(1)): float(x.group(2)) for x in re.finditer(r"^\s+(\d)\s+([\d.]+)\s+[\d.]+\s+[\d.]+", b, re.M)}
            p.update({"time": tm.group(1).strip() if tm else "", "model_g": float(m.group(1)), "tower_g": float(m.group(2)),
                      "purge_g": float(m.group(3)), "total_g": float(m.group(4)), "tool_changes": int(tc.group(1)) if tc else 0,
                      "slot_g": slots})
    json.dump(report, open(os.path.join(OUT, "plan.json"), "w"), indent=1)
    write_md(report, a)
    print(open(os.path.join(OUT, "PLAN.md")).read())


def secs(t):
    s = 0
    for v, u in re.findall(r"(\d+)([dhms])", t): s += int(v) * {"d": 86400, "h": 3600, "m": 60, "s": 1}[u]
    return s


def write_md(rep, a):
    L = ["# Goblin Forge print plan (interface v1, Bambu Lab A2L, 4-colour AMS)", "",
         f"From 1000 simulated 4AD dungeons (`reports/simulation_1000.json`): {a.d66_copies} of every d66 module, "
         f"1 of each starting room, {a.doors} doors ({a.door_thickness[0]}.{a.door_thickness[1]} mm), 1 map tray.",
         "Open `goblin_forge_print_plan.3mf` in Bambu Studio: every plate below is in it once; print each plate the number of times shown.",
         "AMS: slot 1 black, 2 slate grey, 3 beige, 4 white. Estimates from the slicer, not printed.", "",
         "| Plate | Contents | Print | Time each | g each (model / tower / purge) | Colour changes |", "|---|---|---|---|---|---|"]
    tot_t = tot_g = 0.0; slot_tot = {1: 0, 2: 0, 3: 0, 4: 0}; n_prints = 0
    for i, p in enumerate(rep["plates"], 1):
        items = ", ".join(p["items"])
        if "total_g" in p:
            L.append(f"| {i} | {items} | x{p['copies']} | {p['time']} | {p['total_g']:.0f} ({p['model_g']:.0f} / {p['tower_g']:.0f} / {p['purge_g']:.0f}) | {p['tool_changes']} |")
            tot_t += secs(p["time"]) * p["copies"]; tot_g += p["total_g"] * p["copies"]
            for k, v in p["slot_g"].items(): slot_tot[k] += v * p["copies"]
        else:
            L.append(f"| {i} | {items} | x{p['copies']} | | | |")
        n_prints += p["copies"]
    L += ["", f"**{len(rep['plates'])} distinct plates, {n_prints} prints in total.**"]
    if tot_g:
        L += [f"**Total: {tot_g / 1000:.1f} kg filament, about {tot_t / 3600:.0f} printer hours.** "
              f"By colour (models only): black {slot_tot[1] / 1000:.1f} kg, slate {slot_tot[2] / 1000:.1f} kg, "
              f"beige {slot_tot[3] / 1000:.1f} kg, white {slot_tot[4] / 1000:.2f} kg."]
    open(os.path.join(OUT, "PLAN.md"), "w").write("\n".join(L) + "\n")


if __name__ == "__main__":
    main()
