"""Tile every module preview into one overview image.

python3 tools/preview_sheet.py renders/modules_overview.png [top|preview]
"""
import glob, math, os, sys
from PIL import Image, ImageDraw

out = sys.argv[1]; kind = sys.argv[2] if len(sys.argv) > 2 else "preview"
files = sorted(glob.glob(f"exports/modules/*/*_{kind}.png"))
TW, TH, COLS = 440, 340, 6
sheet = Image.new("RGB", (COLS * TW, math.ceil(len(files) / COLS) * TH), (18, 20, 24))
d = ImageDraw.Draw(sheet)
for k, f in enumerate(files):
    im = Image.open(f).convert("RGB"); im.thumbnail((TW - 10, TH - 30))
    x, y = (k % COLS) * TW, (k // COLS) * TH
    sheet.paste(im, (x + (TW - im.width) // 2, y + 24 + (TH - 30 - im.height) // 2))
    d.text((x + 8, y + 6), os.path.basename(f).replace(f"_{kind}.png", ""), fill=(230, 220, 200))
os.makedirs(os.path.dirname(out), exist_ok=True); sheet.save(out); print(out, len(files))
