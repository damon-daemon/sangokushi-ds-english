"""who.py ADDRESS [DEPTH] : the arm9 function around ADDRESS and its callers, upwards."""
import sys, struct
o = open('work/arm9.bin', 'rb').read(); B = 0x02000000; W = lambda a: struct.unpack_from('<I', o, a - B)[0]
C = {}
for a in range(B, B + len(o) - 3, 4):
    x = W(a)
    if x >> 24 == 0xeb: C.setdefault(a + 8 + (((x & 0xffffff) ^ 0x800000) - 0x800000) * 4, []).append(a)
def fn(a):
    while a not in C and a > B: a -= 4
    return a
def go(a, d, k):
    f = fn(a); r = [i + B for i in range(0, len(o) - 3, 4) if W(i + B) == f]
    print('  ' * k + f'{a:08x} in {f:08x}', 'pointers ' + ' '.join(map(hex, r)) if r else '')
    if d:
        for c in C.get(f, [])[:8]: go(c, d - 1, k + 1)
go(int(sys.argv[1], 16), int(sys.argv[2]) if len(sys.argv) > 2 else 3, 0)
