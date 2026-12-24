# Plate 000 — engineering validation, interface v1 (sliced, NOT printed)

Print this before reprinting the tray or the collection. Interface `generator/interface_v1.json`:
44.45 mm pitch, 4 mm walls, 36.15 mm clear corridors, 0.15 mm footprint clearance,
Ø5 x 2.5 mm tray pegs, pocket clearance 0.3 mm radial. The first printed prototypes used v0
(38.1 mm pitch, 6 mm walls) and are not compatible.

## Parts

| Part | File | What to test |
|---|---|---|
| Tray test A + B (3 x 3 each, black) | `exports/stl/plate000/tray_test_{A,B}.stl` | Seam joins flat, no step (CAD: 0 mm³ overlap); pegs locate modules |
| Locator coupons (black) | `exports/stl/plate000/coupon_c15..c35.stl` | Pocket clearance 0.15/0.20/0.25/0.30/0.35 mm (1–5 notches): drop-in, no rocking, lift-out |
| Test bases 28 and 32 mm (black) | `exports/stl/plate000/gauge_28.stl`, `gauge_32.stl` | Push along the corridor, through the doors and across the seam (issue #1) |
| d66-12 corridor (4 colours) | `exports/modules/d66-12/` | Clearance with both gauges, door slots, grid readability, underside `12` |
| d66-21 room (4 colours) | `exports/modules/d66-21/` | Room movement, pilasters/posts, wall details, underside `21` |
| Doors 2.2 / 2.4 / 2.6 mm | `exports/doors/door_t*_A2L.3mf` | Which thickness slides in by hand and stands firmly (issue #4) |

Black parts: put them on one plate in Bambu Studio (single colour, slot 1). The modules and doors
have ready projects (`*_A2L.3mf`) with all four AMS slots assigned.

## Automated checks (geometry only)

- `tools/clearance_check.py` (report `reports/clearance_v1.md`): every corridor, junction and exit passes
  28 mm and 32 mm bases with 1.5 mm/side allowance, except start-4's diagonal pinch for 32 mm.
  v0 fails everywhere, matching the physical prototype.
- Tray test seam: union = sum (0 mm³ overlap). Coupons closed; volume falls with clearance.
- Modules: four closed colour regions each, zero overlap, door slots cut, underside ID recorded.
- Doors: two closed regions each; 0.35/0.25/0.15 mm side play in the 2.9 mm slot.

## Record results

Use `print-logs/TEMPLATE.md`: which coupon fits, base clearance (28/32 mm) at straights, turns,
junctions and doorways, door fit, seam flatness, colour bleed, underside ID legibility.
