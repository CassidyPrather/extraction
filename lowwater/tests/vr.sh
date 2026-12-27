#!/usr/bin/env bash
# tests/vr.sh [out.png]   the headset path under Monado's pretend headset (MONADO=prefix; see ../scripts/xr_check.sh for building it)
cd "$(dirname "$0")/.."; MONADO=${MONADO:-$HOME/monado}; export XDG_RUNTIME_DIR=$(mktemp -d /tmp/xr.XXXX) XR_RUNTIME_JSON=$MONADO/share/openxr/1/openxr_monado.json
export XRT_COMPOSITOR_NULL=1 SIMULATED_ENABLE=1 SIMULATED_LEFT=${CTRL:-wmr} SIMULATED_RIGHT=${CTRL:-wmr}; mkfifo $XDG_RUNTIME_DIR/in
"$MONADO/bin/monado-service" < $XDG_RUNTIME_DIR/in > $XDG_RUNTIME_DIR/monado.log 2>&1 & M=$!; exec 9> $XDG_RUNTIME_DIR/in; sleep 3
timeout ${T:-150} xvfb-run -a -s "-screen 0 1280x720x24" godot --path . --audio-driver Dummy --xr-mode on --resolution 640x360 res://tests/vr.tscn -- "$@" > $XDG_RUNTIME_DIR/game.log 2>&1; echo "exit $?"
grep -E "^(vr|eye|belt|left_hand|right_hand) |ERROR|WARNING|SCRIPT|  at: |XR_ERROR|rejected" $XDG_RUNTIME_DIR/game.log | grep -vE "leaked|still in use|at: (cleanup|clear)" | head -${LINES_MAX:-40}
kill $M; echo "log: $XDG_RUNTIME_DIR/monado.log"
