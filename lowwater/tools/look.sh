#!/usr/bin/env bash
# tools/look.sh OUT.png name[:script[:yaw]] ...   close looks at models from things.py or game scripts
cd "$(dirname "$0")/.."; timeout ${T:-100} xvfb-run -a -s "-screen 0 1600x1200x24" godot --xr-mode off --path . --audio-driver Dummy --resolution ${SIZE:-640x480} res://tools/look.tscn -- "$@" 2>&1 | grep -vE "^$|Godot Engine|Vulkan|ALSA|at: (init|_)"
