#!/usr/bin/env bash
# tools/shoot.sh OUT_DIR [view ...]   SIZE=1600x900 by default; views are split over two processes
cd "$(dirname "$0")/.."; O=$1; shift; mkdir -p "$O"
V=("$@"); [ ${#V[@]} = 0 ] && mapfile -t V < <(python3 -c "import json;print('\n'.join(json.load(open('${VIEWS:-tools/views.json}'))))")
E=$(godot --headless --path . --check-only -s tools/shot.gd 2>&1 | grep -A2 "Parse Error"); [ -z "$E" ] || { echo "$E"; exit 1; }
run() { [ $# = 0 ] || timeout ${T:-110} xvfb-run -a -s "-screen 0 3200x1800x24" godot --xr-mode off --path . --audio-driver Dummy --resolution ${SIZE:-1600x900} res://tools/shot.tscn -- "$O" "$@" 2>&1 | grep -vE "^$|Godot Engine|Vulkan|ALSA|at: (init|_)"; }
A=(); B=(); for i in "${!V[@]}"; do ((i % 2)) && B+=("${V[$i]}") || A+=("${V[$i]}"); done
run "${A[@]}" & run "${B[@]}" & wait
