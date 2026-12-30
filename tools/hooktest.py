"""Runs the game's own printf, drawer and glyph-text code with our hooks (patch.py, namedict.py) in unicorn and compares every drawn letter with a model.  .venv/bin/python tools/hooktest.py (after any change of patch.py, namedict.py, names)"""
import os, random, struct, sys
from unicorn import *; from unicorn.arm_const import *
import names, namedict, patch, progstr, glyphtext
B = 0x02000000; im = {t: (b, bytearray(d)) for t, (b, d) in progstr.images().items()}; a = im['A9'][1]; ts = glyphtext.survey(im); W, full = patch.fonts(a); pairs = {j.decode('cp932'): e for j, e in names.load().items()}
tail = bytearray(patch.head(full)); tail += bytes(-len(tail) % 4); data, zero = patch.apply(a, im, tail, W, pairs); D = namedict.build(pairs, set(), set(), set(), set(), W); FIRST = patch.letter_number()
START, SP, TEXT, OUT = 0x023f0000, 0x023e8000, 0x023d0000, 0x023f8000; u = Uc(UC_ARCH_ARM, UC_MODE_ARM); u.mem_map(0x01ff8000, 0x8000); u.mem_map(0x02000000, 0x400000); u.mem_write(B, bytes(a)); u.mem_write(patch.EXTRA, data + bytes(zero))
log = []; R = lambda r: u.reg_read(r)
RET = 0xe12fff1e; HALF, FULL, CELL = 0x020222d4, 0x02022230, 0x0208c204
for x in (HALF, FULL): u.mem_write(x, struct.pack('<I', RET))
u.hook_add(UC_HOOK_CODE, lambda *z: log.append((R(UC_ARM_REG_R0) & 0xffff, R(UC_ARM_REG_R1), R(UC_ARM_REG_R2))), None, HALF, HALF); u.hook_add(UC_HOOK_CODE, lambda *z: log.append((R(UC_ARM_REG_R0) & 0xffff | 0x10000, R(UC_ARM_REG_R1), R(UC_ARM_REG_R2))), None, FULL, FULL)
def call(f, *args, stack=(), count=30000000):
    u.mem_write(SP, struct.pack(f'<{len(stack)}I', *stack)); u.reg_write(UC_ARM_REG_SP, SP); u.reg_write(UC_ARM_REG_LR, OUT)
    for i, v in enumerate(args): u.reg_write(UC_ARM_REG_R0 + i, v)
    keep = [UC_ARM_REG_R4 + i for i in range(8)]
    for i, r in enumerate(keep): u.reg_write(r, 1000 + i)
    u.emu_start(f, OUT, count=count); assert R(UC_ARM_REG_PC) == OUT, 'does not end'; assert R(UC_ARM_REG_SP) == SP and [R(r) for r in keep] == [1000 + i for i in range(8)], 'registers'; return R(UC_ARM_REG_R0)
def h16(x, v): u.mem_write(x, struct.pack('<H', v))
def setup(x, left, right): h16(patch.PEN, x); h16(0x021e26d0, 20); h16(patch.LEFT, left); h16(patch.EDGE, right); u.mem_write(0x021e26d8, bytes(4)); log.clear()
lst = bytes(a[patch.HALF_LIST - B:][:288]); PT = struct.unpack_from(f'<{glyphtext.NGLYPH}I', a, glyphtext.TABLE - B); num = {}
for i, p in enumerate(PT): num.setdefault(bytes(a[p - B:p - B + 2]), i)
lead = lambda c: 0x80 <= c <= 0x9f or 0xe0 <= c <= 0xfc
def model(s, x, left, right):
    """[(glyph, x, y)] of the string as the drawer should set it"""
    s = D.expand(s); s0 = s + b'\0\0'; out = []; y = 20; i = 0; broke = False
    while i < len(s):
        c = s[i]; nl = False
        if c == 32 and not broke and i and s[i - 1] > 32:                       # would the next word end past the edge?
            j = i + 1; e = x + W[32]
            while j < len(s) and (s[j] > 32 or s[j:j + 2] in (b'\x1bC', b'\x1bB')):
                if s[j] == 27: j += 3; continue
                n = 2 if lead(s[j]) else 1; e += 12 if n == 2 else W[s[j]] if s[j] < 128 else 6; j += n
            if e > (right if right < 255 else 256): c = 10
        elif c == 32 and broke: c = 10
        if c == 10:
            if broke: broke = False; i += 1; continue
            nl = True
        elif c == namedict.TAB: x += s[i + 1] - 32; i += 1
        elif c == 27:
            if s[i + 1:i + 2] == b'=': y, x = s[i + 2] - 32, s[i + 3] - 32
            i += 2 + namedict.PARAMS.get(s[i + 1], 0); continue
        elif lead(c): out.append((num.get(s[i:i + 2], 0) | 0x10000, x, y)); i += 1; x += 12
        elif 32 <= c < 128 or 0xa0 <= c <= 0xdf:
            g = 0xbc if c == 32 else lst.find(c)
            if s0[i + 1] in (0xde, 0xdf): g += s0[i + 1] - 0xdd; out.append((g, x, y)); x += 6; i += 1
            else: out.append((g, x, y)); x += (6 if 32 in (s0[i - 1] if i else 0, s0[i + 1]) or 48 <= s0[i + 1] <= 57 else W[32]) if c == 32 else W[c] if c < 128 else 6
        broke = x > right
        if broke or nl or x == right and lead(s0[i + 1]): x = left; y += 14
        i += 1
    return out
bad = 0; n = 0
def check(what, got, want):
    global bad, n
    n += 1
    if got != want:
        bad += 1
        if bad < 6: print('WRONG', what, '\n ', [g for g, w in zip(got, want) if g != w][:4], '\n ', [w for g, w in zip(got, want) if g != w][:4], len(got), len(want))
def draw(s, x, left, right): u.mem_write(TEXT, b'\0' + s + b'\0'); setup(x, left, right); call(namedict.DRAWER, TEXT + 1); check((s, x, left, right), list(log), model(s, x, left, right))
rnd = random.Random(1); keys = [j.encode('cp932') for j in pairs]
if len(sys.argv) > 1: rnd.seed(int(sys.argv[1]))
bits = [b' ', b' ', b' ', b'  ', b'     ', b'\n', b'soldiers', b'illicit', b'Lord ', b'12', b' 345', b'\x1bC7', b'\x1bC4Gold\x1bC0', b' \x1bC4Commander\x1bC0', b'\x1b=!!', b'\x8f\xe9', b'\xb1', b'.', b'!', b'a:b', b'The quick brown fox', b'\x1f\x2a']
for k in keys: u.mem_write(TEXT, k + b'\0'); p = call(int(patch.EXTRA + data.index(patch.asm('push {r4, r5, r6, r7, r8, sb, sl, lr}\nmov r4, r0', 0))), TEXT); check(k, bytes(u.mem_read(p, 64)).split(b'\0')[0], pairs[k.decode('cp932')].encode())
for _ in range(1500): draw(b''.join(rnd.choice(keys) if rnd.random() < .15 else rnd.choice(bits) for _ in range(rnd.randrange(1, 40))), *rnd.choice([(16, 16, 244), (21, 21, 237), (0, 0, 320), (24, 24, 256), (100, 8, 200), (3, 3, 90)]))
# texts in a field: narrow letters when wider than the field
NW = patch.narrow.glyphs(patch.glyphs(a), W)[0]
def fitmodel(t, lim, x):
    e = D.expand(t); i = 0; w = end = 0; o = []
    while i < len(e):
        if e[i] == namedict.TAB: w += e[i + 1] - 32; i += 2; continue
        w += W[e[i]]; end = w if e[i] != 32 else end; i += 1
    if end <= lim: return model(t, x, 8, 255), 0
    i = 0
    while i < len(e):
        c = e[i]
        if c == namedict.TAB: x += e[i + 1] - 32; i += 2; continue
        o.append((0xbc if c == 32 else patch.NUM + c - 32, x, 20)); x += NW[c]; i += 1
    return o, 1
nar = 0
for k in keys:
    t = k + rnd.choice([b'', b'', b' ', b'   ', b'!'])
    if max(D.expand(t)) > 127: print('not in English:', k.decode('cp932')); continue
    for lim in (sorted({v for v, f in (q for q in patch.STUBS if type(q) is tuple)})[::4]):
        want, q = fitmodel(t, lim, 60); nar += q; u.mem_write(TEXT, b'\0' + t + b'\0'); setup(60, 8, 255); call(patch.STUBS[lim, namedict.DRAWER], TEXT + 1); check(('fit', lim, t), list(log), want)
        setup(60, 8, 255); call(namedict.DRAWER, TEXT + 1); check(('after fit', t), list(log), model(t, 60, 8, 255))
print(nar, 'narrow texts')
# printf: fields, long text
S = TEXT + 0x1000
for _ in range(300):
    s = b' '.join(rnd.choice([b'gold', b'Supplies', b'of', b'a']) for _ in range(rnd.randrange(1, 90))); k = rnd.choice(keys); v = rnd.randrange(100000); f = b'%s: ' + s + b' %5d'; want = k + b': ' + s + b' %5d' % v
    u.mem_write(TEXT, f + b'\0'); u.mem_write(S, k + b'\0'); setup(8, 8, 248); call(0x02029fa4, TEXT, S, v); check(want[:60], list(log), model(want, 8, 8, 248))
# glyph texts: both drawers (cells asked for: glyph and x in r6, y in sl), the scrolling line's length
cells = []; u.hook_add(UC_HOOK_CODE, lambda *z: cells.append((R(UC_ARM_REG_R0) & 0xffff, R(UC_ARM_REG_R6), R(UC_ARM_REG_R10))), None, CELL, CELL); u.mem_write(0x0208c6ec, struct.pack('<2I', 0xe3a00000, RET)); u.mem_write(0x021fc254, bytes(4)); u.mem_write(0x021fc230, b'\1\0\0\0'); u.mem_write(0x021fc244, b'\1\0\0\0')
def gmodel(g, x, y, step, lh):
    o = []; x0 = x
    for v in g:
        if v == 0: x += step
        elif v == 0xfff3: x = x0; y += lh
        else: o.append((v, x, y)); x += W[v - FIRST + 32] if FIRST <= v < FIRST + 95 else step
    return o, x
enc = lambda t: [0xfff3 if c == '\n' else FIRST + ord(c) - 32 for c in t]
def rtext(): return enc(rnd.choice(['Move officers to a city.', 'Costs 50 morale!\nA (long) fight...', 'x']))+ rnd.choice([[], [0, 5, 77, 0], [0xfff3, 9]]) + enc('End ~')
for _ in range(60):
    g = rtext(); u.mem_write(TEXT, struct.pack(f'<{len(g) + 1}H', *g, 0xfff2))
    for f in (0x0208cb00, 0x0208d068): cells.clear(); call(f, TEXT, 9, 30, 12, stack=(14, 1)); check(('glyphs', hex(f)), list(cells), gmodel(g, 9, 30, 12, 14)[0])
    u.mem_write(patch.GUIDE + 4 * 7, struct.pack('<I', TEXT)); g2 = [v for v in g if v != 0xfff3]; u.mem_write(TEXT, struct.pack(f'<{len(g2) + 1}H', *g2, 0xfff2)); check('length', call(0x0201a6b0, 7), 36 + gmodel(g2, 0, 0, 12, 14)[1])
    spr = []; q = u.hook_add(UC_HOOK_CODE, lambda *z: spr.append((R(UC_ARM_REG_R1), R(UC_ARM_REG_R5))), None, 0x02018e98, 0x02018e98); old = bytes(u.mem_read(0x02018e98, 4)); u.mem_write(0x02018e98, struct.pack('<I', RET)); u.ctl_remove_cache(0x02018e98, 0x02018e9c)
    call(0x02018fbc, TEXT, 0, 0, 8, stack=(2, 12, 0)); u.hook_del(q); u.mem_write(0x02018e98, old); u.ctl_remove_cache(0x02018e98, 0x02018e9c); check('scroll', spr, [(v, x) for v, x, _ in gmodel(g2, 8, 0, 12, 14)[0] if x < 256])
# officer roll: its longest lines go whole into the two buffers, nothing behind them is touched, and their width is right
b2, d2 = im['02']; u.mem_write(b2, bytes(d2)); u.mem_write(0x021fc254, b'\1\0\0\0'); u.mem_write(0x020198d4, struct.pack('<2I', 0xe3a00000, RET)); ROLLBUFS = patch.EXTRA + len(data) + patch.PRINTBUF + namedict.CAP
for t in sorted((e for x, e in glyphtext.english(ts)[0].items() if x >= 0x020903c8 and x < 0x020913c0), key=len)[-40:] + ['x' * glyphtext.ROLLMAX]:
    g = enc(t); u.mem_write(TEXT, struct.pack(f'<{len(g) + 1}H', *g, 0xfff2)); check(('roll width', t), call(0x0230e960, TEXT), -(-sum(W[ord(c)] for c in t) // 12))
    for i, f in enumerate((0x0208cb00, 0x0208d068)):
        u.mem_write(ROLLBUFS, b'\x77' * 512); u.mem_write(ROLLBUFS + 512, b'\x55' * 16); call(f, TEXT, 9, 30, 12, stack=(14, 1)); z = ROLLBUFS + 256 * i
        check(('roll', hex(f), t), bytes(u.mem_read(z, 256)), struct.pack('<128H', *(g + [0xfff2] * (128 - len(g))))); check('behind', bytes(u.mem_read(ROLLBUFS + 512, 16)) + bytes(u.mem_read(ROLLBUFS + 256 * (1 - i), 256)), b'\x55' * 16 + b'\x77' * 256)
# ... and the tasks that fade a line in / out draw just the columns of its letters (12 for each: the frame gets too long and the game leaves lines out)
u.mem_write(0x0208c6ec, struct.pack('<2I', 0xe3a00000, RET)); u.ctl_remove_cache(0x0208c6ec, 0x0208c6f4); u.mem_write(0x021fc244, b'\1\0\0\0'); u.mem_write(0x021fc230, b'\1\0\0\0')
for t in ('Yuan Shao  Cao Bao  Chen Zhen  Liu Du', '227-243', 'x' * glyphtext.ROLLMAX):
    g = enc(t); u.mem_write(TEXT, struct.pack(f'<{len(g) + 1}H', *g, 0xfff2)); want, x = [], 9
    for c in t: want += range(x, x + W[ord(c)]); x += W[ord(c)]
    for f, k in ((0x0208cb00, 0x0208c8c0), (0x0208d068, 0x0208ce28)):
        call(f, TEXT, 9, 30, 12, stack=(14, 1)); got = []; q = u.hook_add(UC_HOOK_CODE, lambda *z: got.append(R(UC_ARM_REG_R0)), None, 0x0208c6ec, 0x0208c6ec); call(k, count=300000); u.hook_del(q); check(('fade', hex(k), t), got, want)
# letters of the glyph texts look like those of the strings
for c, (i, px) in patch.glyphs(a).items(): g = full[36 * (c - 32):][:36]; check(chr(c), [[g[y * 3 + x // 4] >> 6 - 2 * (x & 3) & 3 for x in range(12)] for y in range(12)], [r + [0] * 6 for r in px])
print(n - bad, 'of', n, 'cases right;', len(data), 'bytes of code, names and letters'); sys.exit(bool(bad))
