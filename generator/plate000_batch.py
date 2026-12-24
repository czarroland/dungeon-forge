"""SolidCraft batch for the Plate 000 black test parts at the current interface.

  python3 generator/plate000_batch.py BATCH_DIR

- tray_test_A / tray_test_B: 3 x 3 tray sections that join across a seam
  (A: wall W/S/N, knobs E; B: wall E/S/N, sockets W). A corridor laid across
  the seam tests seam-spanning modules.
- coupon_cNN: 1 x 1 foundation pieces with peg pockets of radial clearance
  0.15/0.20/0.25/0.30/0.35 mm (1..5 notches on the south edge).
- gauge_28 / gauge_32: round test bases (3 mm thick, 1 or 2 notches) to push
  through corridors, doorways and junctions (issue #1).
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geom, tray_batch
from geom import IF, P, g, F

bdir = sys.argv[1]
steps, exp = [], []
for name, args in (("tray_test_A", (3, 3, True, False, True, True)), ("tray_test_B", (3, 3, False, True, True, True))):
    st, e = tray_batch.section(name, *args, ox=0.0 if name.endswith("A") else 3 * P)
    steps += st; exp.append(e)
pd, ph = IF["tray_peg_diameter_mm"], IF["tray_peg_height_mm"]
W = P - 2 * g
for k, c in enumerate([0.15, 0.20, 0.25, 0.30, 0.35]):
    n = f"coupon_c{round(c * 100)}"; ox = 400 + k * (P + 15)
    steps.append({"command": "solid.box", "params": {"length": W, "width": W, "height": F, "corner": [ox + g, g, 0],
                  "operation": "new", "body_name": n, "name": f"Cp_{n}"}})
    for vx, vy in ((0, 0), (P, 0), (0, P), (P, P)):
        steps.append({"command": "solid.cylinder", "params": {"radius": pd / 2 + c, "height": ph + 0.4 + 1, "base": [ox + vx, vy, -1],
                      "operation": "cut", "targets": [n], "name": f"Pk_{n}_{vx}_{vy}"}})
    for i in range(k + 1):
        steps.append({"command": "solid.box", "params": {"length": 1.2, "width": 1.5, "height": 2.5,
                      "corner": [ox + P / 2 - k * 1.5 + i * 3 - 0.6, g - 0.01, F - 2.5 + 0.01], "operation": "cut",
                      "targets": [n], "name": f"Nt_{n}_{i}"}})
    exp.append({"name": n})
for k, d in enumerate((28, 32)):
    n = f"gauge_{d}"; ox = 800 + k * 50
    steps.append({"command": "solid.cylinder", "params": {"diameter": d, "height": 3.0, "base": [ox, 20, 0],
                  "operation": "new", "body_name": n, "name": f"G_{n}"}})
    for i in range(k + 1):
        steps.append({"command": "solid.box", "params": {"length": 1.4, "width": 2.0, "height": 2.0,
                      "corner": [ox - 2 + i * 3, 20 + d / 2 - 1.5, 1.01], "operation": "cut", "targets": [n], "name": f"Gn_{n}_{i}"}})
    exp.append({"name": n})
for e in exp:
    steps.append({"command": "export", "params": {"path": os.path.join(bdir, e["name"] + ".stl"), "bodies": [e["name"]]}})
json.dump({"commands": steps}, open(os.path.join(bdir, "plate000_batch.json"), "w"))
json.dump(exp, open(os.path.join(bdir, "plate000_expected.json"), "w"), indent=1)
print("plate000_batch.json", len(steps), "steps;", ", ".join(e["name"] for e in exp))
