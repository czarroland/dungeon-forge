"""Material budget of a Bambu .gcode.3mf (or .gcode): grams per AMS slot, split into
printed object, prime tower and purge (flush), plus print time.

python3 gcode_budget.py PLATE.gcode.3mf [--density 1.32] [--diameter 1.75]

The active slot follows `T<n>` commands. Extrusion between `; FLUSH_START` and
`; FLUSH_END` is counted as purge; `; FEATURE: Prime tower` as tower;
everything else as object. Relative (M83) and absolute (M82) E are both handled.
"""
import argparse, math, re, sys, zipfile

ap = argparse.ArgumentParser()
ap.add_argument("path")
ap.add_argument("--density", type=float, default=1.32)
ap.add_argument("--diameter", type=float, default=1.75)
a = ap.parse_args()

if a.path.endswith(".3mf"):
    z = zipfile.ZipFile(a.path)
    names = sorted(n for n in z.namelist() if re.match(r"Metadata/plate_\d+\.gcode$", n))
    text = "\n".join(z.read(n).decode(errors="ignore") for n in names)
else:
    text = open(a.path, errors="ignore").read()

g_per_mm = math.pi * (a.diameter / 2) ** 2 * a.density / 1000
use = {}  # slot -> {"object": mm, "tower": mm, "purge": mm}
tool, feature, in_change, rel, lastE = None, "", False, True, 0.0
hm = re.search(r"^; filament: ([\d,]+)", text, re.M)  # slots used, 1-based; the first is loaded at start
if hm:
    tool = int(hm.group(1).split(",")[0])
for line in text.splitlines():
    s = line.strip()
    if s.startswith("; FEATURE:"):
        feature = s.split(":", 1)[1].strip().lower(); continue
    m = re.match(r"T(\d+)\b", s)
    if m and int(m.group(1)) < 16:
        tool = int(m.group(1)) + 1; continue
    if s.startswith("; FLUSH_START"):
        in_change = True; continue
    if s.startswith("; FLUSH_END"):
        in_change = False; continue
    if s.startswith("M83"): rel = True; continue
    if s.startswith("M82"): rel = False; continue
    if s.startswith("G92") and " E" in s:
        lastE = float(re.search(r"E(-?[\d.]+)", s).group(1)); continue
    if not (s.startswith("G1") or s.startswith("G0") or s.startswith("G2") or s.startswith("G3")):
        continue
    m = re.search(r"\bE(-?[\d.]+)", s.split(";")[0])
    if not m or tool is None:
        continue
    e = float(m.group(1))
    de = e if rel else e - lastE
    if not rel: lastE = e
    if de <= 0:
        continue
    kind = "purge" if in_change else ("tower" if "prime tower" in feature else "object")
    use.setdefault(tool, {"object": 0.0, "tower": 0.0, "purge": 0.0})[kind] += de

tm = re.search(r"total estimated time: ([^\n;]+)", text)
tot = {"object": 0.0, "tower": 0.0, "purge": 0.0}
print(f"{'slot':>4} {'object g':>9} {'tower g':>8} {'purge g':>8}")
for slot in sorted(use):
    u = {k: v * g_per_mm for k, v in use[slot].items()}
    for k in tot: tot[k] += u[k]
    print(f"{slot:>4} {u['object']:9.2f} {u['tower']:8.2f} {u['purge']:8.2f}")
all_g = sum(tot.values())
print(f" all {tot['object']:9.2f} {tot['tower']:8.2f} {tot['purge']:8.2f}   total {all_g:.2f} g, "
      f"useful {100 * tot['object'] / all_g:.1f} %")
print("time:", tm.group(1).strip() if tm else "?")
print("tool changes:", len(re.findall(r"^M620 S\d+A", text, re.M)))
