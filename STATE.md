# Current project state — 2026-12-20

Private repo czarroland/dungeon-forge; separate from digital four-against-darkness repository. Parent brand Play With Yourself Systems, tagline Always on the edge of adventure. Terrain line Goblin Forge; future miniature line Goblin Toe Monster Foundry.

## Milestones
- M0 repository/docs/research: documented in README, AGENTS, ENGINEERING, ART_DIRECTION, candidate asset register. No generator implemented yet.
- M1 layout schema: done, unverified. Schema `dungeon-forge/layout/1`; all 42 chart shapes (6 starting + 36 d66) transcribed from Rob's rulebook into `layouts/` by Rob's decision; contact sheet `renders/layouts_contact_sheet.png`. Every file `verified: false` until Rob checks it against the book. d66-34 adapted (circle centred on a square).
- M2 tray interface and four-material geometry engine: first pass. Interface v0 (`generator/interface_v0.json`), SolidCraft envelope generator (`generator/envelope_ts.py`), Blender four-region detailer (`generator/blender_module.py`), Bambu plate builder (`tools/bambu_plate.py`). Polygon outlines only; rounded corners and circles still refused.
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
- Masonry is regular coursed brick; the references call for irregular stone blocks, chunky caps, pilasters and arched doors (ART_DIRECTION.md).
- Rounded/circular layouts (start-3, d66-25, d66-34, d66-36) need envelope support.
- Physical print of Plate 000; then lock clearance and pitch.
