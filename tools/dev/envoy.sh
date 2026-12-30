#!/bin/bash
# envoy.sh SESSION ROM : work/map.sav, the computer rulers forced to offer Gongsun Zan (ruler 1) an alliance; ends the month; savestate 4 = the envoy waits for an answer (about 65 s)
cd "$(dirname "$0")/../.."; rm -f work/$2.ml1; tools/dev/load.sh $1 $2 >/dev/null 2>&1; N=0xe1a00000
.venv/bin/python tools/dev/poke.py work/$2.ml1 set 0x20747dc 4 0xea000006 0x207480c 4 $N 0x207482c 4 $N 0x207483c 4 $N 0x207484c 4 0xe3a01001 0x20736ac 4 0xea000001 0x2074dd0 4 0xe5900000 0x207369c 4 $N 0x2073684 4 $N
EMU=$1 .venv/bin/python tools/emu/go.py work/s/$2 LOAD1 w1 kB w0.8 kA w10 kA w2 =0 SAVE4 w1
