#!/bin/sh
# Renders and packs several places one after the other. night.sh PLACE...
cd "$(dirname "$0")" || exit 1
for p in "$@"; do
  sh render.sh "$p" 2048 "${OUT_SAMPLES:-48}" "${ROOM_SAMPLES:-110}" && (cd ../../live && python pack_world.py "$p") || echo "$p FAILED"
done
