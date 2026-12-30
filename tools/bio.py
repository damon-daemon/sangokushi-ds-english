"""Biographies of the officers: files/romfile.bin, entry 1999 (number 1998 in the code). English: tl/bio.txt, "INDEX<TAB>text", one line without breaks: the game breaks it (the original has 0D at the line ends, but on the ruler choice they do nothing).
romfile.bin: u32 offsets x 2079; entry = u32 length + data. Entry 1999: u32 3124 (size of the table), u32 x 781 = offsets of the texts counted from the start of romfile.bin, then 780 texts without an end mark (the length is the distance to the next), line break = 0D.
0x020d50b0 copies one text into 256 zeroed bytes at 0x02215dec: at most 255 bytes.   bio.py show [FROM TO] [--todo] | check"""
import os, struct, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); COUNT, ENTRY, N = 2079, 1999, 780; LINES, WIDTH = 4, 216; MAX = 255     # boxes: x 16-244 (gallery and ruler choice, 0x0207d264) and 21-237 (overlay 02, 0x022ff898)
def entry(r, i): o, = struct.unpack_from('<I', r, 4 * i); return o + 4, struct.unpack_from('<I', r, o)[0]
def read(r):
    o, l = entry(r, ENTRY); p = struct.unpack_from(f'<{N + 1}I', r, o + 4); assert struct.unpack_from('<I', r, o)[0] == 4 * (N + 1) and p[0] == o + 4 * (N + 2) and p[N] == o + l, 'biographies'
    return [bytes(r[p[i]:p[i + 1]]) for i in range(N)]
def write(r, ts):
    """romfile with other biographies: the entry stays where it is if it fits, otherwise it goes to the end of the file"""
    assert len(ts) == N; r = bytearray(r); o, l = entry(r, ENTRY); body = b''.join(ts); size = 4 * (N + 2) + len(body)
    if size > l: r += bytes(-len(r) % 4); struct.pack_into('<I', r, 4 * ENTRY, len(r)); o = len(r) + 4; r += bytes(4 + size)
    p = o + 4 * (N + 2); ps = []; r[p:p + len(body)] = body
    for t in ts: ps.append(p); p += len(t)
    struct.pack_into(f'<{N + 3}I', r, o - 4, size, 4 * (N + 1), *ps, p); return bytes(r)
def lines(t, w):
    """number of lines in the narrower of the two boxes, as patch.CODE breaks them"""
    n, x = 1, 0
    for i, k in enumerate(t.split(' ')):
        z = sum(w[ord(c)] for c in k); x += (w[32] if i else 0) + z
        if i and x > WIDTH: n += 1; x = z
    return n
def english():
    """{index: bytes}, errors"""
    import patch; W = patch.fonts(bytearray(open(R + '/work/arm9.bin', 'rb').read()))[0]; d, errs = {}, []; p = R + '/tl/bio.txt'
    for n, l in enumerate(open(p, encoding='utf8').read().split('\n') if os.path.exists(p) else [], 1):
        if not l.strip() or l[0] == '#': continue
        k, tab, t = l.partition('\t')
        if not tab or not k.isdigit() or not 0 <= int(k) < N: errs.append(f'bio.txt:{n}: no such biography'); continue
        if int(k) in d: errs.append(f'bio.txt:{n}: {k} twice'); continue
        n2, b = 0, ' '.join(t.split())
        if not all(' ' <= c <= '~' for c in t): errs.append(f'bio.txt:{n}: characters'); continue
        n2 = lines(b, W)
        if n2 > LINES or len(b) > MAX: errs.append(f'bio.txt:{n}: {n2} lines, {len(b)} bytes')
        d[int(k)] = b.encode()
    return d, errs
def jp(b): return b.decode('cp932').replace('\r', '')
if __name__ == '__main__':
    r = open(R + '/work/fs/files/romfile.bin', 'rb').read(); ts = read(r); d, errs = english(); c = sys.argv[1] if len(sys.argv) > 1 else 'check'
    if c == 'show':
        import names; o = names.table('officers'); a = [int(x) for x in sys.argv[2:] if x[0] != '-']; lo, hi = a if len(a) == 2 else (0, N - 1)
        for i in range(lo, hi + 1):
            if not ('--todo' in sys.argv and i in d): print(i, (o[i][1] if i < len(o) else '?'), jp(ts[i]), *(['=>', d[i].decode()] if i in d else []), sep='\t')
    else: print('\n'.join(errs) or 'ok', '-', len(d), 'of', N, 'biographies'); sys.exit(bool(errs))
