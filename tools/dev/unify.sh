#!/bin/bash
# unify.sh SESSION ROM : the realm is unified by He Jin (needs work/ROM_ch.ml1, see ending.sh): ending texts, officer roll, The End
cd "$(dirname "$0")/../.."; S=$1; R=$2; cp work/${R}_ch.ml1 work/$R.ml1; P=work/s/uni; rm -f ${P}_*
F=$(.venv/bin/python tools/dev/poke.py work/$R.ml1 dump 0x21c5412 1 | cut -d' ' -f2)
.venv/bin/python tools/dev/poke.py work/$R.ml1 set 0x21c5412 1 $((0x$F | 2)) 0x21c5a68 1 0
EMU=$S .venv/bin/python tools/emu/go.py $P LOAD1 w1 kA w6 =0 w3 =1 w3 =2 w3 =3 w3 =4 w3 =5 w3 =6 w3 =7 w3 =8 w3 =9 w3 =10 w3 =11
