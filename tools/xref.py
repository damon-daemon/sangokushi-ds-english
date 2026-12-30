"""Words of arm9 / the overlays equal to an address, and calls (bl) to it. xref.py ADDRESS [ADDRESS...] ; a range A-B lists every literal inside it. Run from the project folder."""
import glob, struct, sys
IM = [('arm9', 0x2000000, open('work/arm9.bin', 'rb').read())] + [(p[8:10], int(p[-12:-4], 16), open(p, 'rb').read()) for p in sorted(glob.glob('work/ov/*.bin'))]
def lits(lo, hi):
    for n, b, d in IM:
        for i in range(0, len(d) - 3, 4):
            w = int.from_bytes(d[i:i + 4], 'little')
            if lo <= w < hi: yield n, b + i, w
def calls(t):
    for n, b, d in IM:
        for i in range(0, len(d) - 3, 4):
            w = int.from_bytes(d[i:i + 4], 'little')
            if w >> 25 & 7 == 5:
                o = w & 0xffffff; o -= (o & 0x800000) << 1
                if b + i + 8 + 4 * o == t: yield n, b + i, 'bl' if w >> 24 & 1 else 'b'
if __name__ == '__main__':
    for a in sys.argv[1:]:
        lo, _, hi = a.partition('-'); lo = int(lo, 16); hi = int(hi, 16) if hi else lo + 1
        for n, at, w in lits(lo, hi): print(f'{n} {at:08x} = {w:08x}')
        if hi == lo + 1:
            for n, at, k in calls(lo): print(f'{n} {at:08x} {k} {lo:08x}')
