"""Log of every text the drawer gets (test ROMs only).
  textlog.py build OUT.nds         test ROM: the current tl/ and patch with the log in added memory
  textlog.py sites STATE...        one line per caller and x: widest text, smallest field
  textlog.py read STATE.mlN [N]    the last N (default 150) texts of a savestate: caller, screen layer, x, y, width in English (n = narrow width), text; "!" = the next text on the same line starts before this one ends"""
import os, struct, sys
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); os.chdir(R); sys.path.insert(0, 'tools')
import patch, namedict, names
N = 512; REC = 48; MAGIC = b'TXTLOG!!'
CODE = '''
    push {{r0, r1, r2, r3, r4, r5}}
    ldr r1, buf
    ldr r2, [r1, #8]
    add r3, r2, #1
    str r3, [r1, #8]
    mov r3, r2, lsl #23
    mov r3, r3, lsr #23
    add r3, r3, r3, lsl #1
    add r1, r1, #16
    add r1, r1, r3, lsl #4
    ldr r2, inner
    cmp lr, r2
    movne r2, lr
    ldreq r2, [sp, #0x104]
    str r2, [r1], #4
    ldr r2, pen
    ldrh r3, [r2]
    strh r3, [r1], #2
    ldrh r3, [r2, #2]
    strh r3, [r1], #2
    ldr r2, edge
    ldrh r3, [r2]
    strh r3, [r1], #2
    ldr r2, layer
    ldrh r3, [r2]
    strh r3, [r1], #2
    mov r4, #35
copy:
    ldrb r3, [r0], #1
    strb r3, [r1], #1
    cmp r3, #0
    beq fin
    subs r4, r4, #1
    bne copy
    mov r3, #0
    strb r3, [r1]
fin:
    pop {{r0, r1, r2, r3, r4, r5}}
    b {go}
buf: .word {buf}
inner: .word 0x02029f94
pen: .word {pen}
edge: .word {edge}
layer: .word 0x021dd9a0
'''
def build(out):
    import build as b
    apply = patch.apply
    def logged(a, ovs, tail, w, pairs):
        data, zero = apply(a, ovs, tail, w, pairs); end = patch.EXTRA + len(data) + zero + 15 & ~15; old, = struct.unpack_from('<I', a, namedict.DRAWER - patch.B); o = old & 0xffffff; go = namedict.DRAWER + 8 + 4 * (o - ((o >> 23) << 24)); assert old >> 24 == 0xea
        c = patch.asm(CODE.format(go=go, buf=end + 256, pen=patch.PEN, edge=patch.EDGE), end); assert len(c) <= 256
        data = data + bytes(end - patch.EXTRA - len(data)) + c.ljust(256, b'\0') + MAGIC + bytes(8 + N * REC)
        patch.w32(a, namedict.DRAWER, old, patch.word(f'b {end}', namedict.DRAWER)); patch.w32(a, patch.ARENA, end_arena(a), patch.EXTRA + len(data)); return data, 0
    end_arena = lambda a: struct.unpack_from('<I', a, patch.ARENA - patch.B)[0]
    patch.apply = logged; b.OUT = os.path.splitext(os.path.abspath(out))[0]; sys.argv = ['build.py', '--rom']; b.main()
def read(state, n=150):
    d = open(state, 'rb').read(); i = d.find(MAGIC); assert i > 0, 'no log in this savestate'; cnt, = struct.unpack_from('<I', d, i + 8)
    a = bytearray(open('work/arm9.bin', 'rb').read()); w, _ = patch.fonts(a); nw = patch.narrow_widths(a, w); D = namedict.build({j.decode('cp932'): e for j, e in names.load().items()}, set(), set(), set(), set(), w); rows = []
    for k in range(max(0, cnt - min(n, N)), cnt):
        r = d[i + 16 + REC * (k % N):][:REC]; lr, x, y, edge, lay = struct.unpack_from('<I4H', r); s = r[12:].split(b'\0')[0]; e = D.expand(s); rows.append((lr, x, y, edge, lay, width(e, w), width(e, nw), show(e)))
    return rows
def width(e, w):
    x = m = i = 0
    while i < len(e):
        c = e[i]
        if c == 27: i += 2 + namedict.PARAMS.get(e[i + 1] if i + 1 < len(e) else 0, 0); continue
        if c == namedict.TAB: x += e[i + 1] - 32; i += 2; continue
        if c == 10: m = max(m, x); x = 0
        elif c >= 128 and namedict.lead(c): x += 12; i += 1
        else: x += w[c] if c < 128 else 6
        i += 1
    return max(m, x)
def show(e): return repr(e.decode('cp932', 'replace')).replace('\\x1f', '>')
def sites(states):
    """one line per caller and x: how often, widest text, smallest field"""
    o = {}
    for st in states:
        rows = read(st, N)
        for k, (lr, x, y, edge, lay, wi, nw, t) in enumerate(rows):
            nx = [q[1] for q in rows[k + 1:k + 12] if q[2] == y and q[4] == lay and q[1] > x]; f = min(nx) - x if nx else 999; q = o.setdefault((lr - 4, lay, x), [0, 0, 0, 999, '', set()]); q[0] += 1; q[3] = min(q[3], f); q[5].add(y)
            if wi >= q[1]: q[1], q[2], q[4] = wi, nw, t
    for (lr, lay, x), (n, wi, nw, f, t, ys) in sorted(o.items()): print(f'{lr:08x} L{lay} x{x:3} y{min(ys)}-{max(ys)} {n:3}x w{wi:3} n{nw:3} field {f:3}{" !" if wi > f else "  "} {t[:44]}')
if __name__ == '__main__':
    if sys.argv[1] == 'build': build(sys.argv[2])
    elif sys.argv[1] == 'sites': sites(sys.argv[2:])
    else:
        rows = read(sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 150)
        for k, (lr, x, y, edge, lay, wi, nw, t) in enumerate(rows):
            nx = [q[1] for q in rows[k + 1:k + 12] if q[2] == y and q[4] == lay and q[1] > x]; f = min(nx) - x if nx else (256 if edge >= 255 else edge) - x
            print(f'{lr - 4:08x} L{lay} {x:3} {y:3} w{wi:3} n{nw:3} field {f:3}{" !" if wi > f else "  "} {t}')
