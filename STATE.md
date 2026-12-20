# Current project state — 2026-12-19

Private repo czarroland/dungeon-forge; separate from digital four-against-darkness repository. Parent brand Play With Yourself Systems, tagline Always on the edge of adventure. Terrain line Goblin Forge; future miniature line Goblin Toe Monster Foundry.

## Milestones
- M0 repository/docs/research: documented in README, AGENTS, ENGINEERING, ART_DIRECTION, candidate asset register. No generator implemented yet.
- M1 layout schema and original playable design: pending. Six starting and 36 d66-indexed original layouts are the collection objective; not copies of published charts.
- M2 tray interface and four-material geometry engine: pending.
- M3 Plate 000 physical engineering validation: pending. First priority.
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
