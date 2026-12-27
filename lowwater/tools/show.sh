#!/usr/bin/env bash
# tools/show.sh OUT_DIR [prop ...]     build the showroom and photograph it; OUT_DIR/sheet.jpg has them all
cd "$(dirname "$0")"; O=$1; shift; mkdir -p "$O"; python3 show.py "$@" || exit 1; cd ..
godot --headless --xr-mode off --path . -s tools/pack.gd -- show 2>&1 | grep -E "ERROR|rror:"
timeout ${T:-110} xvfb-run -a -s "-screen 0 1600x1200x24" godot --xr-mode off --path . --audio-driver Dummy --resolution ${SIZE:-700x620} res://tools/show.tscn -- "$O" 2>&1 | grep -E "SCRIPT|rror:|at: .*show"
N=$(python3 -c "import json;print(' '.join(f'$O/{n}_{s}.png' for n, v in json.load(open('build/show.json')).items() for s in range(len(v.get('cams', (0, 1))))))")
montage $N -tile ${COLS:-6}x -geometry 480x425+3+3 "$O/sheet.jpg"
