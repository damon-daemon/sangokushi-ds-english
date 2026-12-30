"""Names: Japanese from the tables of the ROM, English from tl/names/*.txt (index <TAB> English). names.py = check; names.py find TEXT"""
import os, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); B = 0x02000000
TABLES = {'officers': (0x0210c8b3, 40, 769, 9), 'cities': (0x0211715a, 38, 46, 7), 'items': (0x02116c99, 18, 67, 13), 'fields': (0x02122f62, 32, 22, 9)}    # first name, record, count, bytes of the name (with its 0)
def table(t):
    """[(Japanese bytes, English)]"""
    a = open(R + '/work/arm9.bin', 'rb').read(); o, size, n, w = TABLES[t]; en = dict(l.split('\t') for l in open(f'{R}/tl/names/{t}.txt', encoding='utf8').read().split('\n') if l and l[0] != '#'); assert len(en) == n, t
    out = []
    for i in range(n):
        j = a[o - B + size * i:][:w].split(b'\0')[0]; e = en[str(i)]; assert e and all(' ' <= c <= '~' for c in e) and j, (t, i); out.append((j, e))
    return out
SAME = {('officers', 102)}       # the rebel Xu Chang is written like the city Xuchang: the city wins
def load():
    """{Japanese bytes: English} of all tables"""
    out = {}
    for t in TABLES:
        for i, (j, e) in enumerate(table(t)):
            if (t, i) in SAME: continue
            assert out.setdefault(j, e) == e, f'{t} {i}: {j.decode("cp932")} = {e} and {out[j]}'
    return out
if __name__ == '__main__':
    d = load(); print(len(d), 'names')
    if len(sys.argv) > 2: [print(k.decode('cp932'), v) for k, v in d.items() if sys.argv[2] in v or sys.argv[2] in k.decode('cp932')]
