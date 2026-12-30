#!/bin/bash
# battle.sh SESSION ROM_NAME : load.sh, then Gongsun Zan attacks Daixian: savestate 2 = placing the unit, 3 = unit menu of the first turn (about 90 s)
cd "$(dirname "$0")/../.."; tools/dev/load.sh $1 $2; export EMU=$1
.venv/bin/python tools/emu/go.py work/s/$2 230,15 135,74 135,74 w1 113,60 w1 kA w1 kA w1 128,143 w1 kR w1 160,142 w1 kR w1 160,142 w1 kA w2 kA w3 kA w3 kA w3 w2 =p SAVE2 w1 kA w3 =u SAVE3
