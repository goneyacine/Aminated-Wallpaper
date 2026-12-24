#!/bin/sh
# Renders every saved layer, one after another (never two at once: 7 GB of memory). Finished layers are skipped when run again.
cd "$(dirname "$0")/.." || exit 1
mkdir -p out/render
for job in "outside --day --samples 64" "room --samples 48" "items --samples 48" "room --day --samples 64" "items --day --samples 64"; do
  name=$(echo "$job" | sed 's/ --day.*/_day/; s/ --samples.*//')
  [ -f "out/render/$name.done" ] && continue
  [ "$(df -m . | awk 'NR==2{print $4}')" -lt 2200 ] && { echo "less than 2.2 GB free, stopping"; exit 3; }
  start=$(date +%s)
  nice -n 15 tools/blender-4.5.9-windows-x64/blender.exe -b --factory-startup --python-exit-code 1 -P scene/export_layers.py -- --layer $job > "out/render/$name.log" 2>&1 || { echo "$name failed"; tail -5 "out/render/$name.log"; exit 1; }
  touch "out/render/$name.done"
  echo "$name done in $(( ($(date +%s) - start) / 60 )) min"
done
echo "all layers done"
