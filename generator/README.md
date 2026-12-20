# Module generator

Layout JSON → printable four-colour module, deterministic (seed = layout id).

| Step | Tool | File |
|---|---|---|
| Parameters | — | `interface_v0.json` (pitch 38.1, walls 6 x 14 above floor, pockets, style sizes) |
| 2D geometry | Python | `geom.py`: layout → world polygons (rounded corners as arcs, circles), merged exit gaps, mitred insets |
| Fit-critical envelope | **SolidCraft** (`batch` with `path`) | `envelope_batch.py write` → batch JSON per 14 modules; foundation, tray pockets on every grid vertex, walls with exit gaps; `envelope_batch.py check` compares exported STLs with computed volume/bbox |
| Colour regions + style | **Blender 5.3** (background) | `blender_module.py`: black foundation + underside ID; slate irregular masonry, pilasters, gate posts, bevelled cracked flagstones; beige chipped capstones, worn stones, thresholds; white bones. Masonry is cut in groups and any group that would open the mesh is undone (`skipped_cutter_groups` in the checks). Checks: closed regions, pairwise overlap by ray parity, bbox. |
| Print project | **Bambu Studio 2.9** CLI | `../tools/module_projects.py` (via `../tools/bambu_plate.py`): assemble the four STLs into one object, AMS slots 1–4, flush into infill, slice for the A2L, G-code material budget |

Run everything:

```bash
python3 generator/envelope_batch.py write /tmp/solidcraft-mcp-*/env 14 layouts/starting/*.json layouts/d66/*.json
# SolidCraft: new_design, then batch {path: .../env_batch_<k>.json} for each k
python3 generator/envelope_batch.py check /tmp/solidcraft-mcp-*/env /tmp/solidcraft-mcp-*/env
cp /tmp/solidcraft-mcp-*/env/*_envelope.stl exports/envelopes/
tools/build_modules.sh            # Blender, all 42 (or give ids)
python3 tools/module_projects.py  # Bambu projects, slices, SUMMARY.md
python3 tools/preview_sheet.py renders/modules_overview.png
```

Blender and Bambu Studio are flatpaks here: absolute paths, never /tmp.
SolidCraft writes only inside its own temp folder.
