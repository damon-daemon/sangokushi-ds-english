"""hot.py OLD.nds NEW.nds STATE.mlN : carries the changes of a new build into a savestate made with the old one (arm9 with added memory; tests only, not for changed overlays or pictures, not when the added memory grew: black screen)."""
import sys, ndspy.rom
def mem(p): return {s.ramAddress: s.data for s in ndspy.rom.NintendoDSRom.fromFile(p).loadArm9().sections}
a, b = mem(sys.argv[1]), mem(sys.argv[2]); d = bytearray(open(sys.argv[3], 'rb').read()); B = 0x02000000
k = bytes(a[B][0x1000:0x1100]); o = d.find(k) - 0x1000; assert o > 0, 'main RAM not found'; n = 0
for r, y in b.items():
    if not B <= r < B + 0x400000: continue
    x = a.get(r, b'').ljust(len(y), b'\0')
    for i, v in enumerate(y):
        if v != x[i]: d[o + r - B + i] = v; n += 1
open(sys.argv[3], 'wb').write(d); print(n, 'bytes changed')
