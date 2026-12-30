"""lst.py OVERLAY|A9 FROM TO : compact listing, literals resolved, one line; S[x] = field of the name-entry state 0x023190e0"""
import contextlib, glob, io, re, sys
sys.path.insert(0, 'tools'); import disasm
f, B = ('work/arm9.bin', 0x2000000) if sys.argv[1] == 'A9' else (glob.glob(f'work/ov/{sys.argv[1]}_*.bin')[0], 0x22fbd40); d = open(f, 'rb').read(); o = io.StringIO()
with contextlib.redirect_stdout(o):
    for x in disasm.listing(d, B, int(sys.argv[2], 16), int(sys.argv[3], 16)) or (): print(x)
t = '|'.join(re.sub(' +', ' ', re.sub(r'\[pc, #-?0x[0-9a-f]+\]\s*; =', '=', l[2:])).strip() for l in o.getvalue().splitlines())
t = re.sub(r'ldr r0, =0x023190e0\|[0-9a-f]{6} ldr r0, \[r0, #(0x\w+|\d)\]', r'r0=S[\1]', t); t = re.sub(r'ldr r1, =0x023190e0\|[0-9a-f]{6} str r0, \[r1, #(0x\w+|\d)\]', r'S[\1]=r0', t); print(t)
