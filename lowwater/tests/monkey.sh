#!/usr/bin/env bash
# tests/monkey.sh SEED [DAYS] [game options, e.g. --smooth-turn --swap-sticks]: plays at random, a day in about a minute, and never stops checking. Prints BUG lines.
# env: DESK=1 at a desk, QUIT=0.3 how often it quits and reloads (0: the same every time), HZ=90 FPS=45, LIMIT=900 seconds, BACK='"tin","bell"' already home, CASE=bow one short case, SILENT=1 no sound
cd "$(dirname "$0")/.."; G=$PWD; D=${LOGS:-/tmp/monkey}; export SEED=${1:-1} DAYS=${2:-2}; shift; shift
export NAV=$D/nav T=res://tests/monkey.gd XDG_DATA_HOME=$D/data/$SEED; mkdir -p $D/nav $D/log; rm -rf "$D/data/$SEED"; mkdir -p $XDG_DATA_HOME
if [ "$BACK" ]; then U="$XDG_DATA_HOME/godot/app_userdata/Low Water"; mkdir -p "$U"; echo "{\"day\":5,\"back\":[$BACK],\"due\":[],\"ammo\":24,\"gun\":6}" > "$U/save.json"; fi
L=$D/log/${CASE:-s}$SEED.log; : > $L; n=0; base=$SEED
while :; do
	timeout ${LIMIT:-900} stdbuf -oL godot --headless --xr-mode off --audio-driver Dummy --path $G --fixed-fps ${FPS:-45} -s res://tests/run.gd -- "$@" >> $L 2>&1; c=$?
	[ $c = 7 ] && [ $n -lt ${RESTARTS:-6} ] || break; n=$((n+1)); SEED=$((base*1000+n)); export SEED
done
echo "== seed $base exit $c restarts $n"; grep -aE "^(BUG|END|loaded|QUIT|DAY)|SCRIPT ERROR|^ERROR|CrashHandler" $L | grep -vE "leaked|still in use|ObjectDB" | cut -c1-${W:-420} | awk '{k=$0; if($1=="BUG")k=$1$2; if(c[k]++<3)print}' | head -40
