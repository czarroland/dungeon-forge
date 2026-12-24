# Engineering mandate v1.1 — tray-first terrain

## Target parameters
| Parameter | Target | Status |
| --- | --- | --- |
| Printer | Bambu Lab A2L + AMS Lite | User specified |
| Build volume | 330 × 320 × 325 mm | Vendor nominal; use installed slicer profile and actual printable area |
| Filament | Four ordinary matte PLAs, 1.75 mm | User specified |
| Nozzle | 0.4 mm | User specified |
| Map | 20 × 28 cells | Tray architecture approved; confirm edition-specific dimensions |
| Grid pitch | **44.45 mm (1.75 in), interface v1, Rob 2026-12-24**; 1-wide corridor 36.15 mm clear | 28 and 32 mm bases pass `tools/clearance_check.py` (start-4 pinch: 32 mm without full allowance); physical test pending |
| Tray | Reusable black, interlocking sections, drop-in locating grid | Approved architecture; section count and detail unvalidated |
| Foundation | 6 mm | Proposed, not validated |
| Wall height above floor | 14 mm | Proposed, not validated |
| Wall thickness | 4 mm (v1; v0 prototypes 6 mm) | Chosen with the 1.75 in pitch so every module fits the A2L bed |
| Layer height | 0.16 mm | Proposed slicer baseline |
| Wall loops | 3 | Proposed baseline |
| Sparse infill | 25% | Proposed baseline; minimize total material |
| Supports | Zero target | Must inspect slice |
| Module | One-piece, no mandated painting/assembly | Requirement |

A2L manufacturer announcement: https://blog.bambulab.com/bambu-lab-a2l-creative-playground-extra-large/ . Nominal dimensions do not establish usable plate area after edge margins, purge tower and machine-specific constraints.

## Interface v1 (2026-12-24, after the first physical prototypes)

`generator/interface_v1.json` is the single source for every dimension; `generator/geom.py`
reads it (set `DF_INTERFACE=interface_v0.json` to regenerate the printed v0 prototypes).
v0 (38.1 mm pitch, 6 mm walls) parts are not interoperable with v1.

- Pitch 44.45 mm, walls 4 mm inside the footprint, footprint clearance 0.15 mm: 1-cell clear width 36.15 mm.
- Base clearance regression for 28 and 32 mm bases + 1.5 mm/side handling allowance along every
  cell, step, junction and exit (`tools/clearance_check.py`, report in `reports/clearance_v1.md`).
- Movement grid: each logical cell is one flagstone framed by a 1.6 mm black line; decorative seams
  are 0.5 mm grey grooves that never reach the black (issue #3).
- Door slots: 2.9 mm wide, 1.8 mm deep in both wall ends of every door gap, open at the top; doors
  print flat (beige panel 2.2/2.4/2.6 mm + black straps), `generator/blender_door.py` (issue #4).
- Gate posts stay inside the wall thickness and rise 4 mm above it; pilasters only in right-angle room corners.
- Underside label: d66 tiles engrave their chart code large (e.g. `21` with `d66`), starting rooms `S1`..`S6`
  with `START`, mirrored to read from below, in a cell centre clear of all pockets (issue #5).
- Wall details: sconces (slate bracket, beige flame at cap height), skull niches (white skull flush
  with the face), iron rings; interior faces only, nothing projecting below 4.5 mm above the floor.
- Tray: 15 sections (columns 7/7/6, rows 6/6/6/5/5), largest 322.7 x 278.2 mm (`generator/tray_batch.py`).

## Map tray architecture (approved 2026-12-19)

Rob approved the tray-first architecture: a reusable, black, modular map-boundary tray is the physical equivalent of the mapping sheet. Drop complete room/corridor prints into its locating grid during exploration, one at a time; unoccupied cells remain dark. Tray sections interlock with one another, not necessarily the room modules. The room-to-room interlock formerly proposed is superseded by a shared underside-to-tray interface. Architecture remains one piece per terrain module, without clips, magnets, glue, mandatory painting or post-assembly of the module itself.

- Map target: 20 × 28 cells (560), matching the commonly documented Four Against Darkness recommended grid; confirm against Rob's edition before finalizing. Reference: https://marklord.info/2021/09/14/four-against-darkness-graph-paper-20-squares-by-28-squares/
- Candidate pitch 25.4 mm (1 in), giving nominal map interior 508 × 711.2 mm (20 × 28 in). This is pitch, NOT a promise of 25.4 mm clear standing area inside walls. Border and interlock may add external dimensions. Pitch is unresolved: measure the physical miniature bases and test 6 mm walls and door clearance; consider thinner walls, alternate wall placement or a larger pitch if needed, then recalculate all tray dimensions and section count.
- At 25.4 mm pitch, candidate six-section layout is 2 columns of 10 cells × 3 rows of 9, 9 and 10 cells (254 × 228.6 or 254 mm per section, excluding the edge envelope). A2L nominal bed is 330 × 320 mm; actual profile, edge features, seam and printer margins must be checked. Do not print the full tray before validation.
- Use black-only PLA for tray sections where practical. Make the tray rigid, flat, thin/light enough for handling and storage, with a readable boundary and discreet cell indexing if useful. Consider a shallow regular locator pattern and underside keys sized for lift-out and rotation, with no compulsory hardware. Keep the map datum continuous at section seams; avoid cross-seam steps or unsupported spanning rooms. The exact locating/section connector geometry is not selected yet.
- Rooms and corridors: independent complete drop-in modules with footprints aligned to the common pitch, underside identification, same threshold level, clear exits, stable feet, and sufficient clearance to remove a single module without disrupting neighboring rooms or the tray. Check rotations, footprints crossing tray seams, adjacent exposed walls, collisions, and play space. Keep decorative features away from fit-critical surfaces.
- Start Plate 000 with small black tray sections that mate across a seam, locator clearance coupons, at least one corridor and one room, including a seam-spanning and rotated test arrangement. Use single-color parts for tray proof and the intended four-color module palette for terrain proof. Investigate fit, flatness, retention, lift-out, base clearance and tolerance before freezing interface or ramping production.

## Mechanical interface
- Define interior playable grid separately from external wall thickness/interface envelope. Never deduct a wall or decorative feature from promised clear cell without calling it out. Measure hero and monster base diameters before locking clearances, especially near doors. Target a genuinely flat standing surface even when flagstones have relief.
- Establish shared tray and threshold datums, floor top Z, tray-section edge profile and underside locating pattern; rotate/drop modules into the tray with aligned room exits, no step or unintended gap. Prefer support-free integral geometry with no separate hardware; evaluate tray seam connectors and underside locating features separately using tolerance coupons.
- Starting coupon experiment: vary clearance per mating side at 0.15, 0.20, 0.25, 0.30 and 0.35 mm. These are trial values, not working tolerances. Label underside. Measure printed coupons (not only CAD), record force, repeat-connect wear, rocking, retention and how easily tiles can be lifted apart. No aggressive scaling of connector dimensions to solve appearance problems.
- Prevent terrain protrusions outside the grid-aligned footprint except verified underside locating features; restrict seam connectors to tray sections; allow access to lift tiles. Geometry may need smaller integrated walls, fillets or chamfers after prints.
- Each architectural module needs a durable engraved ID underneath, not on playable surface. Keep scatter removable.

## Geometry compiler
Proposed component boundaries: layout schema + tray pitch/section schema -> independent tray/foundation/interface -> licensed or procedural surface motifs -> segmented masonry and detail -> four region solids -> mesh/clearance validation -> STL + material-aware 3MF -> Bambu Studio plate pack.
- Input: millimeters, versioned footprint mask, exit locations/orientation, wall profile, palette, detail seed, source asset IDs, finish theme.
- Reuse meshes only after provenance and mesh validation; strip old bases and clips; position actual solid surfaces instead of expecting painted textures or game material shaders to print.
- Maintain deterministic geometry; use the selected Blender/SolidCraft MCP workflow and associated scripting after a local capability check. No dependency installation or MCP execution has been verified yet.
- Four shell/material regions must compose one watertight physical module, without non-manifold surfaces, unintentional overlapping volumes, zero-thickness detail, disconnected islands, or unprintably thin features. Validate triangle integrity, normals, box dimensions, separate material meshes, union/interface, connector and miniature clearance. Use repeatable test renders and numerical geometry tests.
- Geometry-only STL export (millimeters) plus per-region meshes if useful. Standard 3MF supports material properties but is not guaranteed to carry Bambu-specific plate/profile/AMS mapping; import as one multipart object, confirm actual filament assignment and collision-free packing. Export/reopen the Bambu Studio project and verify colors/scale before publishing.

3MF specification: https://github.com/3MFConsortium/spec_core/blob/master/3MF%20Core%20Specification.md

## Blender + SolidCraft implementation workflow
Rob selected Blender MCP and SolidCraft MCP as the intended authoring and engineering toolchain. Their actual installed versions, supported operations and interop formats must be checked locally before work. Separate appearance from fit-critical geometry:
1. SolidCraft MCP: establish versioned parametric datum, tray section/interlock, foundation/underside locator, threshold, footprint, connector coupons and dimensional reference solids if supported.
2. Blender MCP: inspect and adapt existing approved geometry; isolate surface stonework, remove incompatible bases and connectors, incorporate motifs within the CAD envelope, build four named material regions, render and evaluate.
3. Round-trip via a verified supported format with explicit units and scale calibration; retain editable CAD and .blend source, original source references, transformation history and export scripts. Keep connector geometry dimensionally controlled when performing Blender mesh operations.
4. Validate watertight geometry, region boundaries, dimensions, overhangs, clearances and fit. Use actual Bambu Studio installed profiles for multipart object import, physical spool assignment, packing and flush comparison.
5. Record actual MCP capabilities, versions, outputs and reproducibility instructions; do not claim a live local tool was tested when it wasn't.

## Purge and plate economics
- Prefer grouping colors vertically and batching compatible objects by layer. Minimize color transitions without sacrificing appearance. Same palette for every object on a plate.
- Start from calibrated manufacturer purge volumes and tower settings; test lighter-after-darker bleed before any reduction. Do not force unsafe under-purging. Verify all material transitions in preview.
- First compare baseline vs flush into internal infill. Next add a genuinely useful mixed-color scatter item (rubble, stone barricade, sarcophagus, storage spacer), sized/height-matched to active transition layers. A finished scatter object cannot absorb later purge. Mixed colors must not affect fit-critical interfaces or visible bone/white details.
- Keep prime tower if the slicer requires it; flushing does not eliminate all waste or priming. Never increase infill/print unnecessary objects merely to make a purge number look better.
- Record slicer and firmware version, profile name, four filament types, nozzle, layer height, wall loops, infill, plate layout, color-change count, model material, discarded flush, prime tower, support, total mass and elapsed/estimated time, actual print failures. If slicer categories do not measure recovered purge independently, report it as unknown, not a guessed mass.
- Compare total grams per useful accepted module against baseline and log results. Only lock a manufacturing profile once physically tested.
Source: Bambu Lab support notes, https://forum.bambulab.com/t/flush-filament-into-objects-and-infill/109720 ; official linked wiki https://wiki.bambulab.com/en/software/bambu-studio/reduce-wasting-during-filament-change (wiki could not be fetched in research; verify in installed slicer).

## Acceptance gate
Production-ready requires: confirmed playable pitch, mating tray sections and lift-out/rotation/seam-spanning module tests, plus documented original or approved asset provenance, dimensions/orientation/mating verified, physical base clearance, valid fused material regions, no unintended collisions, successful real slicer preview with four slot assignments, documented material/time and a successful test print on the target printer. Record failures as failures. Simulated renders and reference images are aesthetic targets only.
