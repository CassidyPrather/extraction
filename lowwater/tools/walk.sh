#!/usr/bin/env bash
# tools/walk.sh OUT_DIR [act ...]   films what a Heron does and lays each act out in a strip, with the second on every picture. MEASURE=1 only measures, which is quicker
cd "$(dirname "$0")/.."; O=$1; shift; mkdir -p "$O/frames"
if [ "$MEASURE" ]; then timeout ${T:-115} godot --headless --xr-mode off --path . res://tools/walk.tscn -- "$O/frames" "$@" 2>&1 | grep -vE "^$|Godot Engine|leaked|still in use|at: (cleanup|clear)"; exit; fi
FILM=1 timeout ${T:-115} xvfb-run -a -s "-screen 0 1280x960x24" godot --xr-mode off --path . --audio-driver Dummy --resolution ${SIZE:-640x480} res://tools/walk.tscn -- "$O/frames" "$@" 2>&1 | grep -vE "^$|Godot Engine|Vulkan|ALSA|leaked|still in use|at: (init|_|cleanup|clear)"
for a in "$@"; do montage -label '%t' "$O/frames/${a}_"??.??.png -tile ${ACROSS:-4}x -geometry +3+3 -background '#222' -fill white "$O/$a.png"; done
