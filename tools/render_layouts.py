"""Draw every layout in layouts/ on one contact sheet for checking against the book.

python3 tools/render_layouts.py renders/layouts_contact_sheet.png
Floor = light grey, walls = black outline, rounded corners and circles drawn,
exits: door = brown bar, opening = gap marker (green), entrance = red.
"""
import glob, json, math, os, sys
from PIL import Image, ImageDraw, ImageFont

out = sys.argv[1] if len(sys.argv) > 1 else "renders/layouts_contact_sheet.png"
files = sorted(glob.glob("layouts/starting/*.json")) + sorted(glob.glob("layouts/d66/*.json"))
C, PAD, COLS = 22, 14, 7      # px per cell, padding, sheet columns
BOX = 9 * C + 2 * PAD
img = Image.new("RGB", (COLS * BOX, math.ceil(len(files) / COLS) * (BOX + 18)), "white")
d = ImageDraw.Draw(img)


def rounded_poly(pts, rounds, steps=8):
    """Replace listed vertices by a quarter-ish arc of radius r (cells)."""
    out = []
    n = len(pts)
    rmap = {tuple(r["vertex"]): r["r"] for r in rounds}
    for i, p in enumerate(pts):
        r = rmap.get(tuple(p))
        if not r:
            out.append(p); continue
        a, b = pts[i - 1], pts[(i + 1) % n]
        da = [(a[0] - p[0]), (a[1] - p[1])]; la = math.hypot(*da)
        db = [(b[0] - p[0]), (b[1] - p[1])]; lb = math.hypot(*db)
        s = (p[0] + da[0] / la * r, p[1] + da[1] / la * r)
        e = (p[0] + db[0] / lb * r, p[1] + db[1] / lb * r)
        for k in range(steps + 1):  # quadratic Bezier with the corner as control point
            t = k / steps
            out.append(((1 - t) ** 2 * s[0] + 2 * (1 - t) * t * p[0] + t * t * e[0],
                        (1 - t) ** 2 * s[1] + 2 * (1 - t) * t * p[1] + t * t * e[1]))
    return out


for k, f in enumerate(files):
    L = json.load(open(f))
    ox, oy = (k % COLS) * BOX + PAD, (k // COLS) * (BOX + 18) + PAD + 14
    for gx in range(10):
        d.line([(ox + gx * C, oy), (ox + gx * C, oy + 9 * C)], fill=(230, 230, 236))
    for gy in range(10):
        d.line([(ox, oy + gy * C), (ox + 9 * C, oy + gy * C)], fill=(230, 230, 236))
    tf = lambda p: (ox + p[0] * C, oy + p[1] * C)
    poly = [tf(p) for p in rounded_poly(L["outline"], L.get("rounded", []))]
    d.polygon(poly, fill=(205, 205, 210))
    for c in L.get("circles", []):
        cx, cy = tf(c["center"]); r = c["r"] * C
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(205, 205, 210))
    d.line(poly + [poly[0]], fill="black", width=2)
    for c in L.get("circles", []):
        cx, cy = tf(c["center"]); r = c["r"] * C
        d.arc([cx - r, cy - r, cx + r, cy + r], 0, 360, fill="black", width=2)
    col = {"door": (140, 80, 30), "opening": (40, 160, 60), "entrance": (210, 40, 40), "entrance_door": (210, 40, 40)}
    for e in L["exits"]:
        x, y = e["cell"]
        seg = {"N": ((x + .2, y), (x + .8, y)), "S": ((x + .2, y + 1), (x + .8, y + 1)),
               "W": ((x, y + .2), (x, y + .8)), "E": ((x + 1, y + .2), (x + 1, y + .8))}[e["side"]]
        d.line([tf(seg[0]), tf(seg[1])], fill=col[e["type"]], width=6)
    label = f"{L['id']}  {'C' if L['kind'] == 'corridor' else 'R'}  {L['size'][0]:g}x{L['size'][1]:g}"
    d.text((ox, oy - 14), label, fill="black")
os.makedirs(os.path.dirname(out), exist_ok=True)
img.save(out)
print(out, len(files))
