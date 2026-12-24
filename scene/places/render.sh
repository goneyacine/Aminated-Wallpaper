#!/bin/sh
# Renders the light of one place: what is outside by day and by night, and the room. render.sh PLACE [WIDTH] [OUTSIDE SAMPLES] [ROOM SAMPLES]
cd "$(dirname "$0")" || exit 1
P=$1; W=${2:-2048}; O="../../live/data/raw/worlds"; B="../../tools/blender-4.5.9-windows-x64/blender.exe"; mkdir -p "$O"
go() { nice -n 15 "$B" -b --factory-startup --python-exit-code 1 -P "$@" 2>&1 | grep -E "Error|error|line [0-9]|done|VIEW"; }
go place.py -- "$P" lightday "$(cygpath -m "$O")/${P}_day.npz" "$W" "${3:-56}"
go place.py -- "$P" lightnight "$(cygpath -m "$O")/${P}_night.npz" "$W" "${3:-56}"
go rooms.py -- "$P" "$(cygpath -m "$O")/${P}_room.npz" "$W" "${4:-110}"
