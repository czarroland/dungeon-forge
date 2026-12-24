# Goblin Forge

**Play With Yourself Systems — Always on the edge of adventure.**

Goblin Forge is a private, terrain-first fabrication project for physical solo dungeon crawls, including Four Against Darkness-compatible tabletop use. It transforms original or appropriately licensed geometry into complete, drop-in, four-color FDM dungeon modules with a reusable interlocking map tray, packaged as reproducible production plates.

The innovation is the fabrication pipeline and playable design, not sculpting every stone from scratch. The digital `four-against-darkness` project remains separate.

## Start here

- [AGENTS.md](AGENTS.md): operating instructions for Codex.
- [ENGINEERING.md](ENGINEERING.md): dimensions, mechanical and manufacturing standards.
- [ART_DIRECTION.md](ART_DIRECTION.md): four-color visual language.
- [references/ASSET_RESEARCH.md](references/ASSET_RESEARCH.md): candidate geometry sources and license evidence.
- [references/asset-provenance.csv](references/asset-provenance.csv): candidate asset registry; no meshes have been imported.
- [STATE.md](STATE.md): milestones, first plate, and open questions.

## Target platform

Bambu Lab A2L, AMS Lite, 0.4 mm nozzle, ordinary 1.75 mm matte PLA. Black, slate grey, beige and white are the initial terrain palette. Design for a reusable 20 × 28-cell map tray (candidate 25.4 mm pitch, subject to miniature-clearance testing), integrated half-height walls, support-free modules where practical, and no required painting or assembly of individual room modules. The tray itself is assembled from reusable sections. Every print is a candidate until successfully sliced and physically validated.

## Map tray

Build the dungeon as you explore: place each room or corridor into the black tray's universal locating grid; unexplored cells remain dark. Six tray sections are a proposed split at the candidate one-inch pitch. Exact pitch, connector geometry, section count and final footprint remain subject to physical tests. See [ENGINEERING.md](ENGINEERING.md).

## Finished files

`exports/modules/<id>/` holds every chart module as a ready four-colour Bambu project (`<id>_A2L.3mf`), its A2L slice, colour STLs, previews and checks; see [exports/modules/README.md](exports/modules/README.md), [SUMMARY.md](exports/modules/SUMMARY.md) and `renders/modules_overview.png`.

## Print plan

[print_plan/PLAN.md](print_plan/PLAN.md) lists how many of each plate to print, sized by a 1000-game simulation of 4AD map generation (`tools/simulate_4ad.py`, [reports/simulation_1000.json](reports/simulation_1000.json)). Three of each d66 module cover 90% of simulated games with no missing tile. Open `print_plan/goblin_forge_print_plan.3mf` in Bambu Studio: all 35 distinct plates are in that one project. Rebuild it with `python3 tools/print_plan.py`.

## Current status

All 42 modules generated, checked and sliced; Plate 000 sliced. No physical prints yet. Terrain is the immediate focus; Goblin Toe Monster Foundry (0.2 mm nozzle, four-color miniatures) is a later companion line.
