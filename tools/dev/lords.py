"""lords.py : texts printed right behind "Lord X: " (helper 0x02024b00), wrapped at 224 px with long names: lines needed (a box holds 3, a question 2)."""
import sys, struct, re; sys.path.insert(0, 'tools'); import progstr as P
im = P.images(); w = P.widths(); B, o = im['A9']; W = lambda i: struct.unpack_from('<I', o, i - B)[0]
import glob
T = {}
for f in glob.glob('tl/progstr/*.txt'):
    for l in open(f, encoding='utf8'):
        if '\t' in l: k, v = l.rstrip('\n').split('\t', 1); T[k] = v
wd = lambda s: P.width(s, w)
for a in range(B, B + 0xf0000, 4):
    x = W(a)
    if x >> 24 != 0xeb or a + 8 + (((x & 0xffffff) ^ 0x800000) - 0x800000) * 4 != 0x02024b00: continue
    for q in range(a + 4, a + 90, 4):
        y = W(q)
        if y & 0x0f7f0000 == 0x051f0000:
            t = T.get(f'A9:{W(q + 8 + (y & 0xfff)):08x}')
            if t:
                s = re.sub(r'%l?u|%\d*d', '1000', t.replace('%s', 'Gongsun Zan')); n = []; 
                for l in ('Lord Gongsun Zan: ' + s).rstrip().split('\\n'):
                    c = ''
                    for v in l.split(' '):
                        if c and wd(c + ' ' + v) > 224: n.append(c); c = v
                        else: c = c + ' ' + v if c else v
                    n.append(c)
                if len(n) > 2: print(hex(a), len(n), n)
                break
