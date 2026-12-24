#!/usr/bin/env bash
# tests/run.sh [test ...]   all of them side by side, about a minute
cd "$(dirname "$0")/.."; T=("$@"); [ ${#T[@]} = 0 ] && T=(reach bag heron open tower rope home miss)
one() { timeout ${LIMIT:-110} godot --headless --xr-mode off --path . --fixed-fps ${FPS:-45} res://tests/bot.tscn -- --bot $1 > /tmp/bot_$1.log 2>&1; r=$?; grep -vE "^$|Godot Engine|leaked|still in use|cleanup|at: clear" /tmp/bot_$1.log | head -${LINES_MAX:-60}; [ $r = 124 ] && echo "TIMED OUT $1"; }
for t in "${T[@]}"; do one $t & done; wait
