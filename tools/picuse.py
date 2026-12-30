"""Which code loads which entry of romfile.bin: calls of the loaders (functions that open files/romfile.bin) with constant arguments. picuse.py -> work/picuse.txt"""
import collections, struct, sys
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
from xref import IM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM); NAMES = (0x20ead80, 0x20ead94, 0x20eada8, 0x212787c)
def word(d, i): return struct.unpack_from('<I', d, i)[0]
def ispush(w): return w & 0xffff4000 == 0xe92d4000
def loaders():
    out = {}
    n, b, d = IM[0]
    for i in range(0, len(d) - 3, 4):
        if word(d, i) in NAMES:
            # the instruction that uses this literal, then the push before it
            for j in range(i - 4, max(0, i - 4096), -4):
                w = word(d, j)
                if w & 0x0f7f0000 == 0x051f0000 and j + 8 + (w & 0xfff) * (1 if w >> 23 & 1 else -1) == i:
                    k = j
                    while not ispush(word(d, k)): k -= 4
                    while word(d, k - 4) >> 16 == 0xe92d: k -= 4
                    out.setdefault(b + k, []).append(b + j)
    return out
def args(d, b, at):
    """constants in r0-r3 and on the stack at a call: straight-line look back of 24 instructions"""
    r = {}; st = {}
    s = at - 4 * 24
    for a in range(max(b, s), at, 4):
        w = d[a - b:a - b + 4]; i = next(md.disasm(w, a), None)
        if i is None: r = {}; st = {}; continue
        m, o = i.mnemonic, i.op_str.split(', ')
        if m in ('bl', 'blx'):
            for x in ('r0', 'r1', 'r2', 'r3', 'ip', 'lr'): r.pop(x, None)
        elif m == 'mov' and len(o) == 2: r[o[0]] = int(o[1][1:], 0) if o[1][0] == '#' else r.get(o[1])
        elif m == 'mvn' and len(o) == 2 and o[1][0] == '#': r[o[0]] = -1 - int(o[1][1:], 0)
        elif m == 'ldr' and '[pc, #' in i.op_str:
            q = a + 8 + int(i.op_str.split('#')[-1].rstrip(']'), 0); r[o[0]] = word(d, q - b) if 0 <= q - b < len(d) - 3 else None
        elif m in ('add', 'sub') and len(o) == 3 and o[2][0] == '#' and r.get(o[1]) is not None: r[o[0]] = r[o[1]] + int(o[2][1:], 0) * (1 if m == 'add' else -1)
        elif m == 'str' and o[1].startswith('[sp'):
            k = int(o[2].rstrip(']')[1:], 0) if len(o) == 3 else 0; st[k] = r.get(o[0])
        elif m.startswith(('str', 'cmp', 'tst', 'b', 'push')): pass
        else: r[o[0]] = None
    f = lambda v: '?' if v is None else str(v) if -1 <= v < 70000 else hex(v)
    return [f(r.get(x)) for x in ('r0', 'r1', 'r2', 'r3')] + [f(st.get(k)) for k in (0, 4, 8, 12, 16)]
if __name__ == '__main__':
    L = loaders(); print({hex(k): len(v) for k, v in L.items()}); T = collections.defaultdict(list)
    for n, b, d in IM:
        for i in range(0, len(d) - 3, 4):
            w = word(d, i)
            if w >> 25 & 7 == 5 and w >> 28 != 15:
                o = w & 0xffffff; o -= (o & 0x800000) << 1; t = b + i + 8 + 4 * o
                if t in L: T[t].append((n, b + i, args(d, b, b + i)))
    with open('work/picuse.txt', 'w') as f:
        for t, v in sorted(T.items()):
            print(hex(t), len(v), 'calls'); f.write(f'## {t:08x} {len(v)}\n')
            for n, a, r in v: f.write(f'{n} {a:08x} ' + ' '.join(r) + '\n')
