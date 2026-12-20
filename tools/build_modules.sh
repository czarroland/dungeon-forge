#!/usr/bin/env bash
# Build every module's four colour regions from its SolidCraft envelope.
#   tools/build_modules.sh [ID ...]   (default: all layouts)
# Output: exports/modules/<id>/<id>_{black,slate,beige,white}.stl, <id>.stl,
# <id>.blend, <id>_preview.png, <id>_top.png, <id>_checks.json; log in exports/modules/build.log
set -u
R=$(cd "$(dirname "$0")/.." && pwd)
ids=("$@")
if [ ${#ids[@]} -eq 0 ]; then
  ids=($(ls "$R"/layouts/starting/*.json "$R"/layouts/d66/*.json | xargs -n1 basename | sed 's/.json$//'))
fi
mkdir -p "$R/exports/modules"
for id in "${ids[@]}"; do
  d=$([ "${id%%-*}" = start ] && echo starting || echo d66)
  mkdir -p "$R/exports/modules/$id"
  t0=$(date +%s)
  out=$(flatpak run org.blender.Blender -b -P "$R/generator/blender_module.py" -- \
        "$R/exports/envelopes/${id}_envelope.stl" "$R/layouts/$d/$id.json" "$R/exports/modules/$id/$id" 2>&1)
  ok=$(echo "$out" | grep -o '"ok": [a-z]*' | tail -1)
  err=$(echo "$out" | grep -E "Error|Traceback" | head -2 | tr '\n' ' ')
  echo "$id $((`date +%s`-t0))s ${ok:-NO-CHECKS} $err" | tee -a "$R/exports/modules/build.log"
  rm -f "$R/exports/modules/$id/"*.blend1
done
