# Finished modules — Four Against Darkness chart, Goblin Forge style

One folder per chart entry (6 starting rooms `start-1..6`, 36 d66 tiles `d66-11..66`).
Every module is one complete four-colour print that drops onto the black map tray's
locating pegs in any rotation. Overview: [`renders/modules_overview.png`](../../renders/modules_overview.png),
numbers: [`SUMMARY.md`](SUMMARY.md).

## In each `exports/modules/<id>/`

| File | What it is |
|---|---|
| `<id>_A2L.3mf` | **Open this in Bambu Studio.** One object, four parts already on AMS slots 1 black, 2 slate grey, 3 beige, 4 white; flush into infill on. |
| `<id>_A2L.gcode.3mf` | The same, sliced for the A2L (0.4 nozzle, 0.16 mm, 3 walls, 25 % infill). Check the preview before sending. |
| `<id>_black.stl` … `<id>_white.stl` | The four colour regions as separate STLs (touching, not overlapping) for any slicer. |
| `<id>.stl` | All four regions in one STL (single-colour printing). |
| `<id>_preview.png`, `<id>_top.png` | Renders: three-quarter view and top view in the print colours. |
| `<id>_checks.json` | Automated checks: every region closed (0 non-manifold edges), pairwise overlap 0 mm³, bounding box. |
| `<id>_budget.txt` | Material by slot and by object / prime tower / purge, colour changes, time (from the G-code). |
| `<id>.blend` | Blender source of the colour regions. |

## Style (per ART_DIRECTION.md and Rob's reference photos)

- **Black** — 6.4 mm foundation with tray pockets and the module ID engraved underneath; mortar joints.
- **Slate** — walls of irregular coursed stone (course heights 2.8–4.6 mm, staggered head joints,
  some blocks set back), corner pilasters in rooms, gate posts at doors, bevelled flagstones
  of varied size with jagged cracks.
- **Beige** — chunky segmented capstones with chipped edges, raised post and pilaster caps,
  worn flagstones, door thresholds.
- **White** — bones on the floor (2–4 per room, 1 per corridor).

Grid 38.1 mm (1.5 in), walls 6 mm thick and 14 mm above the floor (21.4 mm total,
25.4 mm at the gate posts). 1-square corridors are 25.8 mm clear.

## Status

Geometry checked and sliced only. **Nothing has been printed.** Fit, clearances and
colour bleed are untested; print Plate 000 (`plates/000-engineering-validation/`)
first. The layouts are transcribed from the rulebook and still need Rob's check.
