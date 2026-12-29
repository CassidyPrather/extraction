#!/usr/bin/env bash
# tools/film.sh OUT_DIR shot ...   films shots of tools/film.json with the game's own sound, 24 frames a second. SIZE=1280x720
cd "$(dirname "$0")/.."; O=$1; shift; mkdir -p "$O"
for s in "$@"; do
	W=${SIZE:-1280x720}; PRE=$(python3 -c "import json;print(json.load(open('tools/film.json'))['$s'].get('pre',2.0))"); LEN=$(python3 -c "import json;print(json.load(open('tools/film.json'))['$s']['secs'])")
	timeout ${T:-5000} xvfb-run -a -s "-screen 0 2560x1440x24" godot --xr-mode off --path . --resolution $W --write-movie "$O/$s.avi" --fixed-fps ${FPS:-24} --disable-vsync res://tools/film.tscn -- "$s" --bot > "$O/$s.log" 2>&1; grep -E "SCRIPT ERROR|SHADER ERROR|Done recording|at:" "$O/$s.log" | head -5
	D=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$O/$s.avi"); ffmpeg -v error -y -ss $(python3 -c "print(max(0,$D-0.3-$LEN))") -i "$O/$s.avi" -t $LEN -c:v libx264 -crf 17 -pix_fmt yuv420p -c:a aac -b:a 192k "$O/$s.mp4"
done
