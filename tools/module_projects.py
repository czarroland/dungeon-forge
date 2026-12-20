"""Four-colour Bambu Studio project + A2L slice + material budget for each module.

python3 tools/module_projects.py [ID ...]      (default: every exports/modules/<id>/)

For exports/modules/<id>/ writes <id>_A2L.3mf (project, AMS slots 1 black,
2 slate, 3 beige, 4 white, flush into infill on), <id>_A2L.gcode.3mf (sliced,
auto-arranged on the A2L bed) and <id>_budget.txt, then rebuilds
exports/modules/SUMMARY.md and summary.csv from every module's files.
"""
import glob, json, os, re, shutil, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bambu_plate

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MOD = os.path.join(REPO, "exports", "modules")


def build(mid):
    d = os.path.join(MOD, mid)
    work = os.path.join(d, ".work"); os.makedirs(work, exist_ok=True)
    bambu_plate.main(work, [f"{os.path.join(d, mid)}@20,20"], arrange="1")
    shutil.move(os.path.join(work, "plate.3mf"), os.path.join(d, f"{mid}_A2L.3mf"))
    shutil.move(os.path.join(work, "plate.gcode.3mf"), os.path.join(d, f"{mid}_A2L.gcode.3mf"))
    shutil.move(os.path.join(work, "budget.txt"), os.path.join(d, f"{mid}_budget.txt"))
    res = os.path.join(work, "bambu_result.json")
    if os.path.exists(res): shutil.move(res, os.path.join(d, f"{mid}_bambu_result.json"))
    shutil.rmtree(work)


def summary():
    rows = []
    for d in sorted(glob.glob(os.path.join(MOD, "*/"))):
        mid = os.path.basename(d.rstrip("/"))
        ck = json.load(open(os.path.join(d, f"{mid}_checks.json"))) if os.path.exists(os.path.join(d, f"{mid}_checks.json")) else {}
        bt = open(os.path.join(d, f"{mid}_budget.txt")).read() if os.path.exists(os.path.join(d, f"{mid}_budget.txt")) else ""
        m = re.search(r"all\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+total ([\d.]+) g, useful ([\d.]+) %", bt)
        tm = re.search(r"time: (.+)", bt); tc = re.search(r"tool changes: (\d+)", bt)
        bb = ck.get("bbox", [[0, 0, 0], [0, 0, 0]])
        rows.append({"id": mid, "checks_ok": ck.get("ok"), "size_mm": f"{bb[1][0] - bb[0][0]:.1f} x {bb[1][1] - bb[0][1]:.1f} x {bb[1][2]:.1f}",
                     "time": tm.group(1).strip() if tm else "", "tool_changes": tc.group(1) if tc else "",
                     "object_g": m.group(1) if m else "", "tower_g": m.group(2) if m else "", "purge_g": m.group(3) if m else "",
                     "total_g": m.group(4) if m else "", "useful_pct": m.group(5) if m else ""})
    keys = list(rows[0]) if rows else []
    with open(os.path.join(MOD, "summary.csv"), "w") as f:
        f.write(",".join(keys) + "\n")
        for r in rows: f.write(",".join(str(r[k]) for k in keys) + "\n")
    with open(os.path.join(MOD, "SUMMARY.md"), "w") as f:
        f.write("# Module collection — geometry checks and A2L slice estimates\n\n"
                "Estimates from Bambu Studio 2.9.2.65 (profiles/a2l-04mm: 0.16 mm, 3 walls, 25 % infill, "
                "Bambu PLA Matte standing in for Deeplee Matte PLA; flush into infill on). Not printed.\n\n"
                "| Module | Checks | Size (mm) | Time | Colour changes | Object g | Tower g | Purge g | Total g | Useful |\n"
                "|---|---|---|---|---|---|---|---|---|---|\n")
        for r in rows:
            f.write(f"| [{r['id']}]({r['id']}/) | {'ok' if r['checks_ok'] else 'FAIL'} | {r['size_mm']} | {r['time']} | {r['tool_changes']} | "
                    f"{r['object_g']} | {r['tower_g']} | {r['purge_g']} | {r['total_g']} | {r['useful_pct']} % |\n")
        tot = lambda k: sum(float(r[k]) for r in rows if r[k])
        f.write(f"| **all {len(rows)}** | | | | | {tot('object_g'):.0f} | {tot('tower_g'):.0f} | {tot('purge_g'):.0f} | {tot('total_g'):.0f} | |\n")
    print("summary:", len(rows), "modules")


if __name__ == "__main__":
    ids = sys.argv[1:] or sorted(os.path.basename(p.rstrip("/")) for p in glob.glob(os.path.join(MOD, "*/")))
    for mid in ids:
        try:
            build(mid); print(mid, "ok", flush=True)
        except SystemExit as e:
            print(mid, "FAILED", str(e)[:300], flush=True)
    summary()
