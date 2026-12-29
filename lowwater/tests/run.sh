#!/usr/bin/env bash
# tests/run.sh [test ...]   all of them side by side, about a minute. JOBS=5: five at a time. HZ=72 FPS=72: as a headset of that rate would step the world
cd "$(dirname "$0")/.."; T=("$@"); [ ${#T[@]} = 0 ] && T=(reach bag heron open tower rope home miss vr dock days real ashore hands odds peek side)
L=${LOGS:-$(mktemp -d /tmp/bots.XXXX)}; one() { XDG_DATA_HOME=$L/data_$1 timeout ${LIMIT:-110} godot --headless --xr-mode off --path . --fixed-fps ${FPS:-45} res://tests/bot.tscn -- --bot $1 > $L/$1.log 2>&1; r=$?; [ $r = 134 ] && [ -z "$2" ] && { one $1 again; return; }          # signal 11 in the engine's own audio thread, when hurried like this
	grep -vE "^$|Godot Engine|leaked|still in use|cleanup|at: clear" $L/$1.log | head -${LINES_MAX:-60}; [ $r = 124 ] && echo "TIMED OUT $1"; }
for t in "${T[@]}"; do while [ $(jobs -rp | wc -l) -ge ${JOBS:-14} ]; do wait -n; done; one $t & done; wait
