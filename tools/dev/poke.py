"""poke.py STATE.mlN find VALUE | dump ADDR LEN | set ADDR SIZE VALUE [...] : looks at / changes main RAM inside a melonDS savestate (tests only)."""
import re, sys
d = bytearray(open(sys.argv[1], 'rb').read()); a = open('work/arm9.bin', 'rb').read(); B = 0x02000000
o = d.find(a[0x1000:0x1100]) - 0x1000; assert o > 0, 'main RAM not found'
c, v = sys.argv[2], [int(x, 0) for x in sys.argv[3:]]
if c == 'find':
    for n in (2, 4):
        if v[0] < 1 << 8 * n:
            r = [m.start() + B for m in re.finditer(re.escape(v[0].to_bytes(n, 'little')), bytes(d[o:o + 0x400000]))]
            print(n, len(r), [hex(x) for x in r if not x % 2][:40])
elif c == 'dump':
    for i in range(0, v[1], 16): print(f'{v[0] + i:08x}', d[o + v[0] - B + i:][:min(16, v[1] - i)].hex(' ', 2))
else:
    for x, n, w in zip(v[::3], v[1::3], v[2::3]): d[o + x - B:o + x - B + n] = w.to_bytes(n, 'little')
    open(sys.argv[1], 'wb').write(d)
