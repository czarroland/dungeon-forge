# Engineering mandate v1.0 — terrain first

## Target parameters
| Parameter | Target | Status |
| --- | --- | --- |
| Printer | Bambu Lab A2L + AMS Lite | User specified |
| Build volume | 330 × 320 × 325 mm | Vendor nominal; use installed slicer profile and actual printable area |
| Filament | Four ordinary matte PLAs, 1.75 mm | User specified |
| Nozzle | 0.4 mm | User specified |
| Grid | 25.4 mm clear playable cell | Design target |
| Foundation | 6 mm | Proposed, not validated |
| Wall height above floor | 14 mm | Proposed, not validated |
| Wall thickness | 6 mm | Proposed, not validated |
| Layer height | 0.16 mm | Proposed slicer baseline |
| Wall loops | 3 | Proposed baseline |
| Sparse infill | 25% | Proposed baseline; minimize total material |
| Supports | Zero target | Must inspect slice |
| Module | One-piece, no mandated painting/assembly | Requirement |

A2L manufacturer announcement: https://blog.bambulab.com/bambu-lab-a2l-creative-playground-extra-large/ . Nominal dimensions do not establish usable plate area after edge margins, purge tower and machine-specific constraints.

## Mechanical interface
- Define interior playable grid separately from external wall thickness/interface envelope. Never deduct a wall or decorative feature from promised clear cell without calling it out. Measure hero and monster base diameters before locking clearances, especially near doors. Target a genuinely flat standing surface even when flagstones have relief.
- Establish shared threshold datum, floor top Z, edge profile and side mating polarity; rotate/join modules with aligned room exits, no step or unintended gap. Prefer support-free integral captive geometry with no separate hardware; evaluate shallow keyed tongue/groove and non-brittle alternatives using tolerance coupons.
- Starting coupon experiment: vary clearance per mating side at 0.15, 0.20, 0.25, 0.30 and 0.35 mm. These are trial values, not working tolerances. Label underside. Measure printed coupons (not only CAD), record force, repeat-connect wear, rocking, retention and how easily tiles can be lifted apart. No aggressive scaling of connector dimensions to solve appearance problems.
- Prevent protrusions outside module envelope except controlled mating features; allow access to lift tiles. Geometry may need smaller integrated walls, fillets or chamfers after prints.
- Each architectural module needs a durable engraved ID underneath, not on playable surface. Keep scatter removable.

## Geometry compiler
Proposed component boundaries: layout schema -> independent foundation/interface -> licensed or procedural surface motifs -> segmented masonry and detail -> four region solids -> mesh/clearance validation -> STL + material-aware 3MF -> Bambu Studio plate pack.
- Input: millimeters, versioned footprint mask, exit locations/orientation, wall profile, palette, detail seed, source asset IDs, finish theme.
- Reuse meshes only after provenance and mesh validation; strip old bases and clips; position actual solid surfaces instead of expecting painted textures or game material shaders to print.
- Maintain deterministic geometry; use the selected Blender/SolidCraft MCP workflow and associated scripting after a local capability check. No dependency installation or MCP execution has been verified yet.
- Four shell/material regions must compose one watertight physical module, without non-manifold surfaces, unintentional overlapping volumes, zero-thickness detail, disconnected islands, or unprintably thin features. Validate triangle integrity, normals, box dimensions, separate material meshes, union/interface, connector and miniature clearance. Use repeatable test renders and numerical geometry tests.
- Geometry-only STL export (millimeters) plus per-region meshes if useful. Standard 3MF supports material properties but is not guaranteed to carry Bambu-specific plate/profile/AMS mapping; import as one multipart object, confirm actual filament assignment and collision-free packing. Export/reopen the Bambu Studio project and verify colors/scale before publishing.

3MF specification: https://github.com/3MFConsortium/spec_core/blob/master/3MF%20Core%20Specification.md

## Blender + SolidCraft implementation workflow
Rob selected Blender MCP and SolidCraft MCP as the intended authoring and engineering toolchain. Their actual installed versions, supported operations and interop formats must be checked locally before work. Separate appearance from fit-critical geometry:
1. SolidCraft MCP: establish versioned parametric datum, foundation/interlock, threshold, footprint, connector coupons and dimensional reference solids if supported.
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
Production-ready requires: documented original or approved asset provenance, dimensions/orientation/mating verified, physical base clearance, valid fused material regions, no unintended collisions, successful real slicer preview with four slot assignments, documented material/time and a successful test print on the target printer. Record failures as failures. Simulated renders and reference images are aesthetic targets only.
