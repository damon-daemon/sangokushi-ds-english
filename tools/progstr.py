"""Strings of the program (arm9 and the three overlays): menus, prompts, dialogue, help, war hints.
tl/progstr/*.txt: "KEY<TAB>English", KEY = <A9 | overlay>:<address>; \\n = line break, \\e = the escape byte (\\eC4 = colour 4), "-" = keep the Japanese, "~" = empty, # = comment. The % fields must be the same, in the same order (%w = number in full-width digits); %s at the END may be left out (verb endings).
Help pages: "KEY+N<TAB>paragraph" = this string and the N - 1 behind it are the lines of one paragraph (228 px; "KEY+N@206" = 206 px): it is broken into lines here, lines left over are empty.
\u2605 (star) is the only character besides ASCII. A string without a line takes the English of another string with the same Japanese.
Every string here is reached by pointers only: the build writes the English into the old places where it fits, the rest goes to EXTRA (patch.py), and the pointers are changed.
progstr.py show [IMAGE] [FROM TO] [--todo] | check | stats | loose (Japanese in the areas that no pointer reaches) | apply FILE NAME (worker's file -> tl/progstr/NAME.txt)"""
import collections, glob, os, re, struct, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); TL = R + '/tl/progstr'
AREAS = {'A9': [(0x020f7bc0, 0x020f8150), (0x02114000, 0x02118000), (0x0211a000, 0x0211e000), (0x0211e800, 0x02124000), (0x02127000, 0x02127954), (0x0216f000, 0x0217a0a0)],      # behind 020f8070: the characters of the font, 02127954: the font
         '00': [(0x02318800, 0x02319100)], '01': [(0x0231b000, 0x02323d40)], '02': [(0x02310000, 0x02312c20)]}
JP = re.compile('[\u3041-\u30fe\u4e00-\u9fff\ue000-\ue0ff\uff66-\uff9d]')
CHARS = re.compile('[\r\n\x1b -~\u3000-\u3020\u3041-\u30fe\u4e00-\u9fff\uff01-\uff9f\u2010-\u2026\u203b\u2160-\u217f\u2190-\u2193\u25a0-\u25ef\u2605\u2606\u2460-\u2473\u00d7\u00f7\ue000-\ue0ff]+')
FIELD = re.compile(r'%[-+0 ]*\d*l?[sducxw%]', re.I); ESC = re.compile('\x1b(?:=..|[CREBV](?:%d|.)|.)', re.S)
DATA = {0x02170000, 0x0211fd14}                          # numbers that look like text and stand in the middle of something
def images():
    im = {'A9': (0x02000000, open(R + '/work/arm9.bin', 'rb').read())}
    for p in sorted(glob.glob(R + '/work/ov/*.bin')): im[os.path.basename(p)[:2]] = (int(p[-12:-4], 16), open(p, 'rb').read())
    return im
def text(d, i):
    e = d.find(b'\0', i)
    try: return d[i:e].decode('cp932') if 0 <= i < e else None
    except UnicodeDecodeError: return None
S = collections.namedtuple('S', 'key img a jp refs slot')
def survey(im):
    """-> [S] in address order; refs = [(image, address of the pointer)], slot = bytes up to the next text or data (with the zeros behind it, which are padding)"""
    ptr = collections.defaultdict(list)
    for t, (b, d) in im.items():
        for i, (w,) in enumerate(struct.iter_unpack('<I', d[:len(d) & ~3])):
            for u in dict.fromkeys(('A9', t)):
                if any(lo <= w < hi for lo, hi in AREAS[u]): ptr[u, w].append((t, b + 4 * i))
    out = []
    for (t, a), refs in sorted(ptr.items()):
        b, d = im[t]; s = text(d, a - b)
        if not s or not JP.search(s) or not CHARS.fullmatch(s) or a in DATA or a % 4 and (len(s) < 4 or d[a - b - 1]): continue
        if len(s) < 3 and not re.search('[\u3041-\u30fe\u4e00-\u9fff\ue000-\ue0ff]', s) and s not in ('\uff98\uff72', '\uff7c\uff77'): continue      # numbers that look like half-width kana
        if t in ('00', '02') and len(s) == 1 and not '\u4e00' <= s: continue      # kana pages of the name entry
        n = len(s.encode('cp932')) + 1; out.append(S(f'{t}:{a:08x}', t, a, s, refs, n + 3 & ~3))
    return out
def put(im, ss, d, extra, at):
    """Writes the English into im {image: (base, bytearray)}; what does not fit into the old places goes to extra (bytearray that will stand at `at`). -> pointers changed"""
    pool = collections.defaultdict(list); todo = collections.defaultdict(dict); starts = {s.a for s in ss}
    for s in ss:
        if d.get(s.key) is None: continue
        b, x = im[s.img]; lo, hi = s.a + 3 & ~3, s.a + s.slot & ~3; j = len(s.jp.encode('cp932'))
        if not any(s.a < q < s.a + s.slot for q in DATA | INSIDE): pool[s.img].append((lo, hi - lo)); x[s.a - b:s.a - b + j] = bytes(j)
        todo[s.img].setdefault(d[s.key].encode('cp932') + b'\0', []).append(s)
    n = 0
    for t in sorted(todo):                               # overlays first, arm9 last
        free = []
        for a, z in sorted(pool[t]):
            if free and free[-1][0] + free[-1][1] == a: free[-1][1] += z
            elif z > 0: free.append([a, z])
        for e, l in sorted(todo[t].items(), key=lambda q: -len(q[0])):
            z = len(e) + 3 & ~3; f = min((f for f in free if f[1] >= z), key=lambda f: f[1], default=None)
            if f: a = f[0]; f[0] += z; f[1] -= z; b, x = im[t]; x[a - b:a - b + len(e)] = e
            else: a = at + len(extra); extra += e.ljust(z, b'\0')
            for s in l:
                for i, p in s.refs: b, x = im[i]; assert struct.unpack_from('<I', x, p - b)[0] == s.a; struct.pack_into('<I', x, p - b, a); n += 1
    return n
INSIDE = set()                                           # filled by build.py: pointers into the middle of a string
def inside(im, ss):
    """addresses in the middle of a string that some word points to"""
    w = {v for b, d in im.values() for v, in struct.iter_unpack('<I', bytes(d[:len(d) & ~3]))}; starts = {s.a for s in ss}
    return {q for s in ss for q in range(s.a + 1, s.a + len(s.jp.encode('cp932'))) if q in w and q not in starts}
def fields(s): return FIELD.findall(re.sub('\x1b=..', '', s, flags=re.S))
def widths():
    import patch; return patch.fonts(bytearray(open(R + '/work/arm9.bin', 'rb').read()))[0]
def width(l, w):
    """pixels of one line; a name (%s) counts as 60, a number as 24"""
    l = ESC.sub('', l); l = re.sub('%[-0 ]*\\d*l?[duwx]', '0000', l); n = l.count('%s'); l = re.sub('%\\d*s', '', l); return 60 * n + sum(12 if c == '\u2605' else w[ord(c)] for c in l)
def wrap(t, px, w):
    out = []
    for q in t.split('\n'):
        out.append('')
        for k in q.split(' '):
            z = out[-1] + ' ' + k if out[-1] else k
            if out[-1] and width(z, w) > px: out.append(k)
            else: out[-1] = z
    return out
def box(s):
    """(px, sure?) of the window a string is shown in, see notes/survey.md "Boxes" """
    if s.img == '01': return (168, 3) if s.a < 0x0231c088 else (228, 3)
    if s.img == '02': return (228, 3) if '\n' not in s.jp else (156, 3)
    if s.img == '00': return 228, 3
    if 0x0216ff00 <= s.a < 0x02171200: return 168, 3
    return (216, 3) if '\n' in s.jp else (228, 3)
def english(ss):
    """{key: English or None (keep)}, errors"""
    W = widths(); at = {s.key: i for i, s in enumerate(ss)}
    by = {s.key: s for s in ss}; d = {}; errs = []; same = {}
    for p in sorted(glob.glob(TL + '/*.txt')):
        for n, l in enumerate(open(p, encoding='utf8').read().split('\n'), 1):
            if not l.strip() or l[0] == '#': continue
            k, _, e = l.partition('\t'); w = f'{os.path.basename(p)}:{n} {k}'
            if '+' in k:
                k, _, z = k.partition('+'); z, _, px = z.partition('@'); i = at.get(k)
                if i is None or not z.isdigit() or i + int(z) > len(ss): errs.append(w + ': no such paragraph'); continue
                q = wrap(e.replace('\\n', '\n'), int(px or 228), W); g = ss[i:i + int(z)]
                if any(not ' ' <= c <= '~' for l in q for c in l): errs.append(w + ': characters')
                if len(q) > len(g): errs.append(f'{w}: {len(q)} lines, only {len(g)} fit')
                if any(width(l, W) > int(px or 228) for l in q): errs.append(w + ': a line without spaces is too long')
                for g, l in zip(g, q + [''] * len(g)):
                    if g.key in d: errs.append(f'{w}: {g.key} twice')
                    d[g.key] = l.replace('%', '%%') if '%' not in g.jp and '%' in l else l
                continue
            if k not in by: errs.append(w + ': no such string'); continue
            if k in d: errs.append(w + ': twice'); continue
            if e == '-': d[k] = None; continue
            e = '' if e == '~' else e.replace('\\n', '\n').replace('\\e', '\x1b'); j = by[k].jp; a, b = fields(j), fields(e)
            if any(not (' ' <= c <= '~' or c in '\n\x1b\u2605') for c in e): errs.append(w + ': characters')
            if a[:len(b)] != b or any(f != '%s' for f in a[len(b):]): errs.append(f'{w}: fields {a} -> {b}')
            if set(ESC.findall(e)) - set(ESC.findall(j)) - {'\x1bE?'}: errs.append(w + ': escape code that is not in the Japanese')      # ESC E ? = right text edge at 248
            if e.strip('\n').count('\n') > j.strip('\n').count('\n'): errs.append(f'{w}: more lines than the Japanese')
            px = box(by[k])[0]
            for l in e.split('\n'):
                if width(l, W) > max(px, sum(6 if ord(c) < 128 or '\uff61' <= c <= '\uff9f' else 12 for c in max(ESC.sub('', j).split('\n'), key=len))): errs.append(f'{w}: line of {width(l, W)} px, box {px}: {l}')
            d[k] = e; same.setdefault(j, e)
    for s in ss:
        if s.key not in d and s.jp in same: d[s.key] = same[s.jp]
    return d, errs
def plain(s): return s.replace('\r', '\\r').replace('\n', '\\n').replace('\x1b', '\\e')
if __name__ == '__main__':
    im = images(); ss = survey(im); d, errs = english(ss); c = sys.argv[1] if len(sys.argv) > 1 else 'stats'
    if c == 'apply':
        src, name = sys.argv[2:4]; q = f'{TL}/{name}.txt'; old = open(q, encoding='utf8').read() if os.path.exists(q) else ''; os.makedirs(TL, exist_ok=True)
        new = [l for l in open(src, encoding='utf8').read().split('\n') if l.strip()]; ks = {l.split('\t')[0] for l in new}
        open(q, 'w', encoding='utf8').write('\n'.join([l for l in old.split('\n') if l and l.split('\t')[0] not in ks] + new) + '\n'); d, errs = english(ss)
        if errs: open(q, 'w', encoding='utf8').write(old); print('\n'.join(errs), f'\n{len(errs)} errors, nothing written'); sys.exit(1)
        print('ok', len(new), 'strings written')
    elif c == 'show':
        a = [x for x in sys.argv[2:] if x[0] != '-']; lo, hi = (int(a[1], 16), int(a[2], 16)) if len(a) > 2 else (0, 1 << 32)
        for s in ss:
            if (not a or s.img == a[0]) and lo <= s.a < hi and not ('--todo' in sys.argv and s.key in d): print(s.key, len(s.refs), plain(s.jp), *(['=>', plain(d[s.key] or '-')] if s.key in d else []), sep='\t')
    elif c == 'check': print('\n'.join(errs) or 'ok', '-', len(d), 'of', len(ss), 'strings'); sys.exit(bool(errs))
    elif c == 'loose':
        cover = {(s.img, x) for s in ss for x in range(s.a, s.a + s.slot)}
        for t, ar in AREAS.items():
            b, x = im[t]
            for lo, hi in ar:
                for m in re.finditer(rb'(?:[\x81-\x9f\xe0-\xf0][\x40-\x7e\x80-\xfc]|[\n\x1b\x20-\x7e\xa6-\xdf]){2,}\0', x[lo - b:hi - b]):
                    q = lo + m.start(); s = m.group()[:-1].decode('cp932', 'replace')
                    if (t, q) not in cover and JP.search(s): print(t, hex(q), len(m.group()), plain(s))
    else:
        for t in im: l = [s for s in ss if s.img == t]; print(t, len(l), 'strings,', sum(s.key in d for s in l), 'with English')
        u = {s.jp for s in ss}; print(len(ss), 'strings,', len(u), 'different,', sum(map(len, u)), 'characters;', len(inside(im, ss)), 'pointers into the middle')
