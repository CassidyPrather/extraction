#!/usr/bin/env bash
# tools/fp.sh OUT_DIR pose[+] ...   gun open letter0..5[back] reply0..5[back] letter note lantern belt empty tin bell clock cornet ironcat; + adds two close looks. BARE=1 leaves the town out, which is quicker
cd "$(dirname "$0")/.."; mkdir -p "$1"; timeout ${T:-100} xvfb-run -a -s "-screen 0 1600x1200x24" godot --xr-mode off --path . --audio-driver Dummy --fixed-fps 10 --resolution ${SIZE:-800x600} res://tools/fp.tscn -- --bot "$@" 2>&1 | grep -E "ERROR|rror:|at:" | head -20
