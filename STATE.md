# Current project state — 2026-12-20

Private repo czarroland/dungeon-forge; separate from digital four-against-darkness repository. Parent brand Play With Yourself Systems, tagline Always on the edge of adventure. Terrain line Goblin Forge; future miniature line Goblin Toe Monster Foundry.

## Milestones
- M0 repository/docs/research: documented in README, AGENTS, ENGINEERING, ART_DIRECTION, candidate asset register. No generator implemented yet.
- M1 layout schema: done, unverified. Schema `dungeon-forge/layout/1`; all 42 chart shapes (6 starting + 36 d66) transcribed from Rob's rulebook into `layouts/` by Rob's decision; contact sheet `renders/layouts_contact_sheet.png`. Every file `verified: false` until Rob checks it against the book. d66-34 adapted (circle centred on a square).
- M2 tray interface and four-material geometry engine: working. Interface v0 (`generator/interface_v0.json`), shared 2D geometry with arcs, circles and merged exits (`generator/geom.py`), SolidCraft envelope batches + checker (`generator/envelope_batch.py`), Blender four-region styling in the reference look (`generator/blender_module.py`), Bambu projects and slices (`tools/module_projects.py`). See `generator/README.md`.
- M5 collection (geometry): all 42 modules generated in `exports/modules/` with four-colour Bambu projects, A2L slices, budgets, previews (`exports/modules/SUMMARY.md`, `renders/modules_overview.png`). Not printed; layouts unverified by Rob.
- M3 Plate 000: geometry built and sliced (terrain 4-colour plate + baseline + black tray/coupon plate), see `plates/000-engineering-validation/`. Not printed.
- M4 Plate 001 The Forgotten Crypt: pending; proposed five original modules and two scatter objects after successful Plate 000.
- M5 complete collection and test logs: pending.
- M6 themed expansions and separate 0.2 mm Goblin Toe pipeline: pending.

## Next local Codex session
1. Read root documents. Discover and smoke-test local Blender MCP, SolidCraft MCP and associated Python tooling and exact Bambu Studio A2L printer profile. Do not assume external software installed.
2. Define versioned layout/tray schema and interface datum. Confirm Rob's 4AD edition map boundary and measure actual hero and monster bases; 25.4 mm pitch is provisional, not guaranteed clear standing width.
3. Create two small interlocking black tray sections and locating-interface coupons, straight corridor and a small drop-in room with integrated low walls. Test rotation, tray seam-spanning placement and lift-out before printing the full tray. Use proposed dimensions; parameterize. Use one optional approved decorative motif if its rights are verified, otherwise original geometry.
4. Make Plate 000 with black-only tray proof parts, four-region terrain proof parts and an optionally useful scatter item. Separate plates if needed for efficient slicing. Save source, STL and 3MF project, mesh validation and preview screenshots. Fit on actual 330 × 320 mm nominal bed with slicer margins and prime tower. No model is production-ready yet.
5. Slice baseline and flush variants, document estimated material breakdown, time and changes, then print a physical coupon. Record fit, clearances, stability, aesthetics, failures and corrections in print logs. Rob approves final fit and appearance. Do not print 42 candidates before validation.

## Confirmed architecture decision — tray first
Rob approved the reusable physical map-boundary tray. Target 20 × 28 cells, candidate 25.4 mm pitch (nominal 508 × 711.2 mm interior), 560 cells, proposed six sections at that pitch only. Tray sections interlock; independent room and corridor modules drop into a universal underside locating grid. Unexplored space remains black. This supersedes mandatory room-to-room interlock. Exact pitch, miniature clearance, section split, board footprint and locator geometry remain unvalidated; Plate 000 must test these before a full tray is printed.

## Confirmed toolchain direction
Rob explicitly selected Blender MCP and SolidCraft MCP for the local Codex implementation and wants to reuse available suitable, openly licensed mesh geometry from existing sources. SolidCraft is the intended mechanical/parametric lane, Blender the mesh/art/material lane, with Bambu Studio the manufacturing validation lane. Exact tool capabilities and interoperability remain to be verified tomorrow; neither MCP was exercised in this GitHub documentation update.

## Suggested structure (create only as work requires)
layouts/{starting,d66}, generator/{tray,foundations,flagstones,masonry,ornamentation,materials}, scatter, profiles/a2l-04mm, plates/000-engineering-validation, plates/001-forgotten-crypt, tests, renders, exports/{stl,3mf}, print-logs, references, third_party (approved assets only; segregated by exact license).

## Confirmed context
Rob purchased matte black, white, slate grey and beige PLA. Current painted heroes: dwarf, rogue, wizard and cleric; painted elf is not in the party. Painted monster/scatter collection exists. Terrain first, with 0.4 mm nozzle; 0.2 mm miniature printing is future work. Four-color prints should be complete playable objects with no required paint.

## Outstanding
Exact installed slicer version, spool profiles, actual base dimensions, edition map boundary, tray pitch, tray seam/locator tolerance, section split, nominal vs printable area, material assignment round-trip, asset rights at exact-file level/mesh suitability, print statistics and physical prototypes are all unverified. No STL, 3MF, imported mesh or device changes have been made.

## Decisions 2026-12-20

- Grid pitch 38.1 mm (1.5 in), chosen by Rob so 1-wide corridors stay playable with 6 mm walls inside the footprint: 25.8 mm clear. Rob's bases go up to 32 mm: those fit rooms (2+ cells) but **not** 1-wide corridors. Open: thinner walls, 2 in pitch, or accept.
- Map tray at 38.1 mm: 20 x 28 cells = 762 x 1066.8 mm interior; at 7-cell sections that is 3 x 4 = 12 A2L sections (recompute and validate before printing a tray).
- Colour by height bands to keep changes low: black foundation/mortar < 6.4 mm; slate walls and flagstones; beige capstones, worn stones, thresholds; white bones on the floor. Every module uses all four colours, no paint.
- Room layouts follow the 4AD chart (see AGENTS.md).

## Outstanding
- Rob to verify the 42 layouts against the book and the contact sheet.
- Style v1 is in (irregular courses, recessed blocks, chipped segmented caps, pilasters, gate posts, cracked bevelled flagstones). Not yet: arched door heads, wall niches/reliefs, rounded individual stones; doors are open gaps with gate posts.
- Physical print of Plate 000; then lock clearance and pitch.

## Collection build 2026-12-20 (geometry and slices only)
- All 42 modules pass the automated checks (closed regions, zero region overlap, exact footprint).
- Masonry and cap cutters are applied in groups; groups that would open the mesh are undone and counted in each `_checks.json` (`skipped_cutter_groups`). start-4 and start-5 (diagonal walls) lost 14 masonry groups each and look plainer; d66-25/34/36 and start-3 lost 4-9. Improve the diagonal/arc masonry before release.
- d66-46 uses `style_seed: 7` (the default seed left one open edge).
- Whole collection, one of each: about 5.0 kg in models, 0.24 kg prime tower, 0.22 kg purge (`exports/modules/SUMMARY.md`).

## Interface v1 — prototype feedback 2026-12-23/24 (issues #1-#5)
Rob printed v0 (38.1 mm, 6 mm walls): even 28 mm bases could not pass corridors, the movement grid was hard to
count, and doors/IDs were requested. Rob chose 1.75 in pitch with 4 mm walls (keeps every module within the
A2L bed; d66-34 corridors shortened to 1 cell). Implemented, geometry-checked and sliced only — not printed:
- #1/#2 one pitch for tray, modules, doors, coupons; clearance regression passes 28 and 32 mm everywhere
  except start-4 (diagonal zig-zag pinch: 32 mm fits with 0.36 mm/side, not the full 1.5 mm allowance).
- #3 one flagstone per cell with black grid lines; #4 door slots + printable doors in three thicknesses;
  #5 d66 code / START n engraved underneath, recorded in each `_checks.json`.
- Wall details (sconces, skull niches, rings) added per Rob's request.
- Next: print Plate 000 v1 (coupons, tray seam, corridor + room + doors, 28/32 mm gauges) before reprinting.

## Print quantities 2026-12-24 (simulation, not printed)
- `tools/simulate_4ad.py` plays out 1000 map generations (d6 start, d66 tiles placed through exits, wandering
  monsters, Final Boss at d6 + Major Foes >= 6; the party never dies, so it is an upper bound on map size).
  Tiles per game: mean 15.8, median 14, p95 39. Doors opened: median 8, p95 27.
- Copies of every d66 vs games never short of a tile: 1 -> 36%, 2 -> 67%, 3 -> 90%, 4 -> 98%.
  Rob chose 3 of each d66, 1 of each start, 12 doors (2.4 mm).
- `tools/print_plan.py` packs that into 35 distinct plates (67 prints) in one Bambu project with a prime-tower
  corner per plate and flush into infill: about 18.6 kg and 709 printer hours (slicer estimates, after the carved stone pass below).
- `tools/floor_check.py` checks every module for walls or details hanging over a cell centre. It found a masonry
  boolean that left a slate sheet over d66-35's floor; `safe_cut` now rolls such cuts back. All 42 modules pass.

## Carved stone, sculpted sconces, anti-clump flush 2026-12-24 (sliced, not printed)
- Stone is real carved geometry (a normal map cannot print), modelled on the ashlar reference photos
  (`generator/stone_field.py`, settings `stone_field` in interface_v1.json; replaces the old masonry
  grooves, floor seams and the 0.3 mm grain):
  - walls: courses of rectangular blocks laid out along each wall loop, 0.9 mm wide x 0.95 mm deep
    mortar, chamfered block edges, pitted faces (max 0.38 mm), some blocks set back; at least 1.8 mm
    core is kept behind every carved face.
  - floors: each grid square is 1-4 flagstones (shallow grey seams; the black grid line still marks the
    movement square, #3) with rounded irregular edges and a crinkled, pitted face; up to 0.9 mm of the
    1.0 mm slab.
  - caps: rough blocks with rounded edges.
  Carve-only, so clearances only grow and colour regions never overlap. Door slots, wall details and
  bones keep a faded untextured margin (bones follow their real shape). The mesh is refined adaptively
  where the relief changes. `tools/render_stone.py` renders close-ups under a raking light.
- Sconces are sculpted in Blender (shield backplate with rivets, 45 deg arm, flared cup with rolled rim,
  twisting three-lick flame), voxel-fused and smoothed; all overhangs at most 45 deg.
  `tools/render_closeup.py` renders one. Build totals: 190 sconces, 125 skulls, 70 rings, 34 dropped.
- Colour-change flush at 230 °C instead of 240 °C (profiles/a2l-04mm/README.md) to cut drool that trips
  the A2L's clumping sensor at the purge wiper.
- Known issue: the standalone `exports/doors/door_t*_A2L` projects slice in black only; the doors in the
  print plan are correct (planks slot 3, straps slot 1).
- Size: carved module STLs are 10-40 MB; the print plan project is 577 MB, so large files go through Git LFS (.gitattributes).
