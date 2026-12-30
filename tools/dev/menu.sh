#!/bin/bash
# menu.sh SESSION ROM_NAME [STEP...] : fresh session with work/ROM_NAME.nds without a saved game, start menu, then the steps of go.py (about 30 s)
cd "$(dirname "$0")/../.."; export EMU=$1; n=$2; shift 2; [ -s work/emu$EMU/sway.pid ] && { tools/emu/stop.sh; sleep 1; }; [ "$KEEP" ] || rm -f work/$n.sav
tools/emu/start.sh work/$n.nds 9 >/dev/null 2>&1; .venv/bin/python tools/emu/go.py work/s/$n w9 kStart w3 kStart w3 kStart w3 "$@"
