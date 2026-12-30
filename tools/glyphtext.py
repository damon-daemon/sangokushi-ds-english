"""Second kind of text: arrays of glyph numbers (u16) of the full-width font in arm9, 0x0208d9c0-0x02093100: headings, scenario introductions, guide line of the map (scrolls), help in battle, gallery (year lists, eight short biographies).
0 = space, FFF3 = line break, FFF2 = end. Drawn by 0x0208cb00 / 0x0208d068 (r0 array, r1 x, r2 y, r3 step, stack: line height, colour).
English (tl/glyphtext/*.txt, "ADDRESS<TAB>text", \\n = line break) is written with numbers of our own letters (patch.py: first() ff., hooks gadv, sadv, gwidth); it goes to the old places or to EXTRA and the pointers are changed. Texts of several lines are broken into lines of 216 px here, as many as the original has.
glyphtext.py show [FROM TO] [--todo] | check | gaps (texts that no pointer reaches: probably unused, see notes/survey.md)"""
import collections, glob, os, re, struct, sys
import progstr
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); LO, HI = 0x0208d9c0, 0x02093100; TABLE, NGLYPH, END, NL = 0x020ffb80, 0x1e40, 0xfff2, 0xfff3; B = 0x02000000
FALSE = {0x020e62c4, 0x02116dc4, 0x02176bc4}      # numbers in data tables that only look like pointers (changing them put bits of letters on the map panel)
ROLL, ROLLMAX = range(0x023123ac, 0x02312838), 120      # lines of the officer roll (overlay 02) are copied into a buffer while they fade in (patch.ROLLBUF); tl/glyphtext/roll.txt
T = collections.namedtuple('T', 'a end jp refs')
def chars(a): return [a[p - B:p - B + 2].decode('cp932', 'replace') for p in struct.unpack_from(f'<{NGLYPH}I', a, TABLE - B)]
def run(a, p):
    """glyph numbers from address p and the address behind the end mark, or (None, ...)"""
    s = []
    while len(s) < 400:
        x, = struct.unpack_from('<H', a, p - B); p += 2
        if x == END: return s, p
        if x >= NGLYPH and x != NL: break
        s.append(x)
    return None, p
def survey(im):
    """-> [T] in address order"""
    a = im['A9'][1]; ch = chars(a); refs = collections.defaultdict(list)
    for t, (b, d) in im.items():
        for i, (w,) in enumerate(struct.iter_unpack('<I', bytes(d[:len(d) & ~3]))):
            if LO <= w < HI and w % 2 == 0 and b + 4 * i not in FALSE: refs[w].append((t, b + 4 * i))
    out = []
    for p in sorted(refs):
        s, e = run(a, p)
        if s: out.append(T(p, e, ''.join('\n' if x == NL else '\u3000' if x == 0 else ch[x] for x in s), refs[p]))
    return out
def english(ts):
    d, errs = {}, []; W = progstr.widths(); by = {t.a: t.jp for t in ts}; roll = {t.a for t in ts if any(i == '02' and r in ROLL for i, r in t.refs)}
    for p in sorted(glob.glob(R + '/tl/glyphtext/*.txt')):
        for n, l in enumerate(open(p, encoding='utf8').read().split('\n'), 1):
            if not l.strip() or l[0] == '#': continue
            k, _, e = l.partition('\t'); w = f'{os.path.basename(p)}:{n} {k}'
            if not re.fullmatch('[0-9a-f]{8}', k) or int(k, 16) not in by: errs.append(w + ': no such text'); continue
            if int(k, 16) in d: errs.append(w + ': twice'); continue
            e = e.replace('\\n', '\n'); j = by[int(k, 16)]
            if '\n' in j and all(' ' <= c <= '~' or c == '\n' for c in e):
                q = progstr.wrap(e, 216, W); e = '\n'.join(q)
                if len(q) > j.count('\n') + 1: errs.append(f'{w}: {len(q)} lines, only {j.count(chr(10)) + 1} fit')
            d[int(k, 16)] = e
            if int(k, 16) in roll and len(e) > ROLLMAX: errs.append(f'{w}: {len(e)} characters, only {ROLLMAX} fit')
            if any(not (' ' <= c <= '~' or c == '\n') for c in e): errs.append(w + ': characters')
    return d, errs
def put(im, ts, d, extra, at, first):
    """like progstr.put; first = glyph number of the space"""
    free = []; todo = collections.defaultdict(list); a = im['A9'][1]
    for t in ts:
        if t.a not in d: continue
        todo[struct.pack(f'<{len(d[t.a]) + 1}H', *(NL if c == '\n' else first + ord(c) - 32 for c in d[t.a]), END)].append(t)
        if any(t.a < q.a < t.end or q.a < t.a < q.end for q in ts): continue
        if free and free[-1][0] + free[-1][1] == t.a: free[-1][1] += t.end - t.a
        else: free.append([t.a, t.end - t.a])
    for e, l in sorted(todo.items(), key=lambda q: -len(q[0])):
        f = min((f for f in free if f[1] >= len(e)), key=lambda f: f[1], default=None)
        if f: p = f[0]; f[0] += len(e); f[1] -= len(e); a[p - B:p - B + len(e)] = e
        else: p = at + len(extra); extra += e
        for t in l:
            for i, r in t.refs: b, x = im[i]; assert struct.unpack_from('<I', x, r - b)[0] == t.a; struct.pack_into('<I', x, r - b, p)
if __name__ == '__main__':
    im = progstr.images(); ts = survey(im); d, errs = english(ts); c = sys.argv[1] if len(sys.argv) > 1 else 'check'
    if c == 'show':
        a = [int(x, 16) for x in sys.argv[2:] if x[0] != '-']; lo, hi = a if len(a) == 2 else (0, 1 << 32)
        for t in ts:
            if lo <= t.a < hi and not ('--todo' in sys.argv and t.a in d): print(f'{t.a:08x}', len(t.refs), progstr.plain(t.jp), *(['=>', progstr.plain(d[t.a])] if t.a in d else []), sep='\t')
    elif c == 'gaps':
        cover = {x for t in ts for x in range(t.a, t.end)}; q = ts[0].a; ch = chars(im['A9'][1])
        while q < ts[-1].end:
            if q in cover: q += 2; continue
            s, e = run(im['A9'][1], q)
            if s: print(f'{q:08x}', ''.join('\\n' if x == NL else '\u3000' if x == 0 else ch[x] for x in s), sep='\t'); q = e
            else: q += 2
    else: print('\n'.join(errs) or 'ok', '-', len(d), 'of', len(ts), 'glyph texts,', sum(len(t.jp) for t in ts), 'characters'); sys.exit(bool(errs))
