# Goblin Forge — Codex instructions

## Mission
Build a reproducible manufacturing pipeline for original, four-color drop-in dungeon terrain on a reusable interlocking map tray for physical solo dungeon crawling (including compatibility with Four Against Darkness). The distinctive work is room geometry, material separation, printable engineering, and packed plates. Reuse suitable openly licensed geometry rather than sculpting every stone by hand.

Read ENGINEERING.md, ART_DIRECTION.md, STATE.md, and references/ASSET_RESEARCH.md before changing models. Treat STATE.md as the current verified state, not a wishlist.

## Non-negotiables
- Terrain first. Goblin Toe Monster Foundry miniatures (0.2 mm nozzle) follow only after terrain proof of concept; use separate slicer profiles.
- Target Rob's Bambu Lab A2L, AMS Lite, 0.4 mm nozzle, 1.75 mm matte PLA, four colors: black, slate grey, beige, white; 20 × 28-cell map boundary with 25.4 mm candidate pitch (not frozen until actual miniature clearance is tested).
- Each terrain module is one complete drop-in print with integrated low walls and a standardized underside locating interface. Rob approved tray-first architecture: the tray sections interlock, rooms locate to the tray, and room-to-room mechanical connectors are not mandatory. No separate clips, magnets, glue or mandatory painting/assembly of room modules. The reusable tray may consist of interlocking sections. Target zero supports. Removable scatter is a separate exception, not required to assemble a room.
- Room layouts: Rob decided (2026-12-20) that the module collection follows the 42 room/corridor shapes of the 4AD Tile Generation chart in his own rulebook (6 starting + 36 d66), transcribed as grid data in `layouts/` (schema `dungeon-forge/layout/1`). Store only grid data (outline, exits, notes), never the book's artwork, scans or text. Original layouts remain welcome alongside. No official affiliation implied.
- Never import models solely because they are free to download. Record creator, exact source URL, version, file hash, license and modifications; inspect license scope and conflicts before import. Prefer CC0/CC BY. Keep ShareAlike and noncommercial assets isolated. No unlicensed, ND, unclear, restricted or proprietary material in builds.
- Separate reusable appearance geometry from independently engineered foundations and connectors. Strip incompatible legacy bases/connectors from approved imports. Do not reuse a named connector system without separate rights and mechanical verification.
- Make geometric parameters and random seed explicit. Prefer deterministic generator + automated mesh checks + visual render + slicer inspection to hand-edited one-off models. Store source, not only final STL.
- Do not fake actual print results. Report estimated/sliced/printed separately. Do not mark a module production-ready before physical testing. Do not fabricate material use, fit or durability results.
- Use actual Bambu Studio A2L profile and four real spool assignments before declaring 3MF ready; verify imported materials and slice preview. Never assume generic 3MF is a complete machine-specific plate.
- Preserve stock firmware and separate digital project; no printer settings or device actions without Rob's instruction.

## Map tray decision
- Rob approved the map-boundary tray as the primary architecture. The target 20 × 28 grid has 560 cells; nominal 508 × 711.2 mm interior at 25.4 mm pitch. This pitch is provisional, not guaranteed clear floor width. A 2 × 3 section layout (10 cells wide, 9/9/10 cells long) is a candidate, not validated. Keep tray black and single-color where practical; place room/corridor modules as the dungeon is revealed. Verify Rob's rulebook edition and measure his miniature bases. See ENGINEERING.md for implementation and acceptance gates.

## Required local toolchain
- Use Blender MCP and SolidCraft MCP together when available in Rob's local Codex environment. First discover their actual tools/capabilities and run a small non-destructive smoke test; do not invent calls, assume connectivity, or silently substitute a different workflow.
- SolidCraft: parametric mechanical CAD for tray sections, foundation, grid datum, underside locating interface, wall/door envelope, tray interlock, tolerance coupons and dimension checks, subject to its verified capabilities. Blender: import and repair approved meshes, remove legacy bases/connectors, integrate original decorative geometry, sculpt/segment four material regions, inspect scale and normals, render and export. Use scripts and versioned parameters around both for repeatability.
- Inventory available local and licensed third-party geometry (including previously researched OpenForge and Quaternius candidates) before creating redundant artwork; reuse suitable mesh portions with provenance and license requirements preserved. Keep original geometry where imported assets aren't suitable. Do not alter the digital game repository or upstream originals.
- Save editable sources (e.g. .blend and available parametric CAD source), tool/test logs, stable material IDs and deterministic export scripts. Exchange meshes at verified millimeter scale and preserve reference datums. Verify exported dimensions rather than relying on tool units.
- Bambu Studio remains the final machine-specific slice/pack/AMS mapping gate. No printing or device actions without Rob's instruction. If either MCP is unavailable, report the blocker and use documented local scripts only as a transparent fallback; don't claim MCP execution.

## Work sequence
1. Plate 000: prototype tray section seam, underside locator tolerance coupons, one corridor and one room. Check lift-out, rotation, seam-spanning footprints and base clearances before freezing pitch/interface; do not print the full tray yet.
2. Validate playable clearance against Rob's actual miniature bases (dimension currently unknown), one-piece geometry, color regions, support avoidance and slicer output.
3. Compare baseline slicing vs flush-to-infill, then with a useful mixed-color scatter object. Record actual material/time evidence; do not optimize only visible purge.
4. After Rob approves physical prints, freeze interface version and build out the 42 chart-based modules (six starter + 36 d66) from `layouts/`.
5. Update STATE.md and print logs with verified changes, file paths and outstanding decisions.

Keep scope tight, use the approved palette and don't add a new dependency, license commitment, or manufacture a full collection before the proof plate. No external assets imported at initialization.
