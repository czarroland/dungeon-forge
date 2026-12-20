"""Flatten a Bambu Studio system preset by merging its `inherits` chain.

python3 flatten_bambu_preset.py SYSTEM_DIR/{machine|process|filament}/NAME.json OUT.json
The CLI does not resolve `inherits`, so values in parent presets are lost unless
the preset is flattened first.
"""
import json, os, sys

def load(path):
    d = json.load(open(path))
    parent = d.get("inherits")
    if parent:
        base = load(os.path.join(os.path.dirname(path), parent + ".json"))
        base.update(d)
        d = base
    return d

src, out = sys.argv[1], sys.argv[2]
d = load(src)
d.pop("inherits", None)
d["from"] = "system"  # keep the preset recognised as a system one
json.dump(d, open(out, "w"), indent=1)
print(out, d.get("name"), {k: d.get(k) for k in ("layer_height", "filament_density", "nozzle_diameter") if k in d})
