# A2L 0.4 mm profiles (flattened)

Bambu Studio's command line ignores preset `inherits`, so these are the installed
Bambu system presets (Bambu Studio 2.9.2.65) with their parents merged in:

- `machine.json` — Bambu Lab A2L 0.4 nozzle (bed 330 x 320 x 325)
- `process.json` — 0.16 mm Standard @BBL A2L with the mandate's 3 wall loops and 25 % sparse infill
- `filament_1..4.json` — Bambu PLA Matte @BBL A2L 0.4 nozzle, standing in for Deeplee Matte PLA:
  1 black, 2 slate grey, 3 beige, 4 white (colour values approximate)

Regenerate with `tools/flatten_bambu_preset.py` if Bambu Studio updates.

Local change (2026-12-24): `nozzle_temperature_range_high` is 230 (Bambu's preset says 240) on all four
filaments. Bambu's A2L colour change flushes at that temperature, and matte PLA drooling at 240 °C is a likely
cause of false "nozzle clumping detected" pauses, since the clumping sensor sits at the purge wiper and is
checked on every colour change. Printing stays at 220 °C. Re-apply after regenerating these files.
