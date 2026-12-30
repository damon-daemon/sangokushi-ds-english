#!/bin/bash
# ending.sh SESSION ROM N : ending of Challenge N (needs work/ROM_ch.ml1 = Challenge 1 at "End this month's orders?" of the running session); N = 0: "Challenge Failed" (about 40 s)
cd "$(dirname "$0")/../.."; S=$1; R=$2; N=$3; cp work/${R}_ch.ml1 work/$R.ml1; P=work/s/end$N; rm -f ${P}_*
if [ $N = 0 ]; then X=0x$(.venv/bin/python -c "print('%08x' % (0xeb000000 | (0x20d86e0 - 0x204a064 - 8) // 4 & 0xffffff))"); .venv/bin/python tools/dev/poke.py work/$R.ml1 set 0x204a060 4 0xe1a00000 0x204a064 4 $X
else .venv/bin/python tools/dev/poke.py work/$R.ml1 set 0x204a060 4 0xe1a00000 0x21c5410 1 $N; fi
EMU=$S .venv/bin/python tools/emu/go.py $P LOAD1 w1 kA w8 =0 w5 =1 kA w1.5 =2 kA w1.5 =3 kA w1.8 =4 kA w1.8 =5 kA w1.8 =6 kA w1.8 =7 kA w1.8 =8 kA w1.8 =9
