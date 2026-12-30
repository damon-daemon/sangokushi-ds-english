#!/bin/bash
# load.sh SESSION ROM_NAME [SAVE] : fresh session with work/ROM_NAME.nds, the saved game SAVE (default work/map.sav, file 1) loaded, on the map, savestate 1 (about 40 s)
cd "$(dirname "$0")/../.."; export EMU=$1; [ -s work/emu$EMU/sway.pid ] && { tools/emu/stop.sh; sleep 1; }; cp "${3:-work/map.sav}" work/$2.sav; tools/emu/start.sh work/$2.nds 9 >/dev/null
.venv/bin/python tools/emu/go.py work/s/$2 w20 kStart w3 kStart w3 kA w2 kA w2 kLeft w1 kA w5 kA w3 =0 SAVE1 w1
