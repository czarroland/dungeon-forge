# Plate 000 — engineering validation (sliced, NOT printed)

Interface `generator/interface_v0.json` (candidate): 38.1 mm pitch, 0.15 mm footprint
clearance, 6.4 mm foundation, 6 mm walls, 14 mm above floor, Ø5 x 2.5 mm tray pegs,
pocket clearance 0.3 mm radial. Everything here is an estimate from Bambu Studio
2.9.2.65 with `profiles/a2l-04mm`; nothing has been printed or measured.

## Plates

| Plate | Contents | Slots | Est. time | Model g | Tower g | Purge g | Total g | Useful |
|---|---|---|---|---|---|---|---|---|
| `terrain/` (flush into infill ON) | d66-21 room 3x3, d66-12 corridor 3x1 | 1 black, 2 slate, 3 beige, 4 white | 4 h 38 m | 132.75 | 5.67 | 4.94 | 143.35 | 92.6 % |
| `baseline/` (flush into infill OFF) | same | same | 4 h 39 m | 132.74 | 5.70 | 6.15 | 144.60 | 91.8 % |
| `black/` | tray test sections A+B (3x3 each, seam), coupons 0.15/0.20/0.25/0.30/0.35 | 1 black | 2 h 10 m | 79.57 | 0 | 0 | 79.57 | 100 % |

Grams are from `tools/gcode_budget.py` (G-code extrusion by slot and phase).
Bambu's own result.json totals: terrain 137.75 g, baseline 138.96 g. 20 colour changes
on the terrain plate. Flush into infill saved about 1.2 g here (few changes, little
infill in the white layers).

## Geometry checks (automated)

- Module envelopes (SolidCraft): volume within 1.5 % of computed (pockets excluded),
  bbox exact, closed. d66-12 47 904 mm³, d66-21 119 119 mm³.
- Colour regions (Blender, `exports/stl/modules/*_checks.json`): every region closed
  (0 non-manifold edges), pairwise overlap 0.000 mm³ (ray-parity test), footprint
  114.0 x 38.8 / 114.0 x 114.0 at 21.4 mm high. Clear corridor width 25.8 mm.
- Tray test sections: seam union overlap 0 mm³. Coupons closed; volume falls
  monotonically with clearance.

## To test physically (see print-logs/TEMPLATE.md)

1. Coupons on the tray test: which clearance drops in, holds without rocking and lifts
   out cleanly. Mark n notches = variant n (1 = 0.15 … 5 = 0.35 mm).
2. Seam: sections A+B joined flat, no step; corridor d66-12 placed across the seam.
3. Room and corridor: drop in, rotate 90/180, lift out; exits line up; door gaps clear.
4. Bases: 25 mm bases in the corridor (25.8 mm clear); 32 mm bases only in rooms.
5. Colour: bleed at slate->white and black->slate; bones legible; underside ID readable.
