# Goblin Forge — Codex instructions

## Mission
Build a reproducible manufacturing pipeline for original, interlocking, four-color dungeon terrain for physical solo dungeon crawling (including compatibility with Four Against Darkness). The distinctive work is room geometry, material separation, printable engineering, and packed plates. Reuse suitable openly licensed geometry rather than sculpting every stone by hand.

Read ENGINEERING.md, ART_DIRECTION.md, STATE.md, and references/ASSET_RESEARCH.md before changing models. Treat STATE.md as the current verified state, not a wishlist.

## Non-negotiables
- Terrain first. Goblin Toe Monster Foundry miniatures (0.2 mm nozzle) follow only after terrain proof of concept; use separate slicer profiles.
- Target Rob's Bambu Lab A2L, AMS Lite, 0.4 mm nozzle, 1.75 mm matte PLA, four colors: black, slate grey, beige, white; 25.4 mm playable grid.
- Each module is one complete print with integrated low walls and a concealed, universal, tool-free interlock. No separate clips, magnets, glue or mandatory painting/assembly. Target zero supports. Removable scatter is a separate exception, not required to assemble a room.
- Room layouts should be original or supplied by Rob as his own designs. Support generic grid-based layout inputs and d66 indexing; do not reproduce published 4AD chart illustrations, exact proprietary maps, text or artwork. No official affiliation implied.
- Never import models solely because they are free to download. Record creator, exact source URL, version, file hash, license and modifications; inspect license scope and conflicts before import. Prefer CC0/CC BY. Keep ShareAlike and noncommercial assets isolated. No unlicensed, ND, unclear, restricted or proprietary material in builds.
- Separate reusable appearance geometry from independently engineered foundations and connectors. Strip incompatible legacy bases/connectors from approved imports. Do not reuse a named connector system without separate rights and mechanical verification.
- Make geometric parameters and random seed explicit. Prefer deterministic generator + automated mesh checks + visual render + slicer inspection to hand-edited one-off models. Store source, not only final STL.
- Do not fake actual print results. Report estimated/sliced/printed separately. Do not mark a module production-ready before physical testing. Do not fabricate material use, fit or durability results.
- Use actual Bambu Studio A2L profile and four real spool assignments before declaring 3MF ready; verify imported materials and slice preview. Never assume generic 3MF is a complete machine-specific plate.
- Preserve stock firmware and separate digital project; no printer settings or device actions without Rob's instruction.

## Required local toolchain
- Use Blender MCP and SolidCraft MCP together when available in Rob's local Codex environment. First discover their actual tools/capabilities and run a small non-destructive smoke test; do not invent calls, assume connectivity, or silently substitute a different workflow.
- SolidCraft: parametric mechanical CAD for foundation, grid, wall/door envelope, integral interlock, tolerance coupons and dimension checks, subject to its verified capabilities. Blender: import and repair approved meshes, remove legacy bases/connectors, integrate original decorative geometry, sculpt/segment four material regions, inspect scale and normals, render and export. Use scripts and versioned parameters around both for repeatability.
- Inventory available local and licensed third-party geometry (including previously researched OpenForge and Quaternius candidates) before creating redundant artwork; reuse suitable mesh portions with provenance and license requirements preserved. Keep original geometry where imported assets aren't suitable. Do not alter the digital game repository or upstream originals.
- Save editable sources (e.g. .blend and available parametric CAD source), tool/test logs, stable material IDs and deterministic export scripts. Exchange meshes at verified millimeter scale and preserve reference datums. Verify exported dimensions rather than relying on tool units.
- Bambu Studio remains the final machine-specific slice/pack/AMS mapping gate. No printing or device actions without Rob's instruction. If either MCP is unavailable, report the blocker and use documented local scripts only as a transparent fallback; don't claim MCP execution.

## Work sequence
1. Plate 000: test universal interlock geometry; print tolerance coupons and a room/corridor.
2. Validate playable clearance against Rob's actual miniature bases (dimension currently unknown), one-piece geometry, color regions, support avoidance and slicer output.
3. Compare baseline slicing vs flush-to-infill, then with a useful mixed-color scatter object. Record actual material/time evidence; do not optimize only visible purge.
4. After Rob approves physical prints, freeze interface version and build out original room/corridor variants, with six starter and 36 d66-indexed original modules as a collection goal.
5. Update STATE.md and print logs with verified changes, file paths and outstanding decisions.

Keep scope tight, use the approved palette and don't add a new dependency, license commitment, or manufacture a full collection before the proof plate. No external assets imported at initialization.
