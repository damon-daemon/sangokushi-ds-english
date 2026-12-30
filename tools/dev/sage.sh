#!/bin/bash
# sage.sh SESSION ROM KIND(0-3) SAGE(1-7): a sage calls on He Jin at the start of the month (needs work/ROM_ch.ml1, see ending.sh; about 30 s)
cd "$(dirname "$0")/../.."; S=$1; R=$2; K=$3; G=$4; cp work/${R}_ch.ml1 work/$R.ml1; P=work/s/sage$K; rm -f ${P}_*; N=0xe1a00000
C=$(.venv/bin/python - work/$R.ml1 <<'P'
import sys, struct
d = open(sys.argv[1], 'rb').read(); a = open('work/arm9.bin', 'rb').read(); o = d.find(a[0x1000:0x1100]) - 0x1000 - 0x2000000
r = struct.unpack_from('<I', d, o + 0x21c5428)[0]; h = struct.unpack_from('<H', d, o + r)[0]; print([i for i in range(46) if struct.unpack_from('<H', d, o + 0x21c5a54 + 0x34 * i + 4)[0] == h][0]); print(hex(r), hex(h), file=sys.stderr)
P
); echo city $C
.venv/bin/python tools/dev/poke.py work/$R.ml1 set $((0x21dba7c + G)) 1 $C 0x205081c 4 $N 0x2050854 4 $N 0x2050868 4 $((0xe3a09000 + K))
EMU=$S .venv/bin/python tools/emu/go.py $P LOAD1 w1 kA w7 =0 w2 =1 kA w2 =2 kA w2 =3 kA w2 =4 kA w2 =5 kA w2 =6
