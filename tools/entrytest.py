"""Test of tools/nameentry.py in unicorn: OK on the letter page -> name in the record -> letters while drawing, against the model.  .venv/bin/python tools/entrytest.py"""
import os, random, struct, types
import nameentry as n, patch
h = types.SimpleNamespace(); g = {'__file__': __file__}; exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'hooktest.py')).read().split('\ndef h16(')[0], g); h.__dict__.update(g); h.EXPAND = patch.STUBS['expand']      # only the preparations of hooktest
u, call = h.u, h.call; b, d = h.im['00']; u.mem_write(b, bytes(d)); u.mem_write(0x023056b8, struct.pack('<I', h.RET)); rnd = random.Random(5); seen = {}
C = ''.join(n.ROWS)[:75] + '0123456789'
def okname(s):
    u.mem_write(n.READING, s.encode().ljust(15, b'\0')); u.mem_write(n.NAME, b'\xff' * 8); call(patch.STUBS['okname']); r = bytes(u.mem_read(n.READING, 15)).split(b'\0')[0].decode(); v = struct.unpack('<4H', u.mem_read(n.NAME, 8)); assert v[3] == 0
    assert r == (s.rstrip(' ') or '?'), (s, r); t = b''.join(struct.pack('>H', x) for x in v[:3]); assert t == n.token(r), (s, t); return r, t
recs = [(a, k) for a, c in n.TABLES for k in range(c)]
for i in range(1500):
    s = ''.join(rnd.choice(C) for _ in range(rnd.randint(1, n.MAX))); r, t = okname(s); assert seen.setdefault(t, r) == r, 'two names, one checksum'
    a, k = rnd.choice(recs); p = a + 36 * k; old = bytes(u.mem_read(p, 36)); u.mem_write(p + 13, t + b'\0' + r.encode().ljust(15, b'\0'))
    x = rnd.choice([(b'', b''), (b'Lord ', b'!'), (b"\x1bC2", b"\x1bC0 's\nnext")]); u.mem_write(h.TEXT, x[0] + t + x[1] + b'\0'); got = bytes(u.mem_read(call(h.EXPAND, h.TEXT), 300)).split(b'\0')[0]; assert got == x[0] + r.encode() + x[1], (got, r)
    u.mem_write(p, old); got = bytes(u.mem_read(call(h.EXPAND, h.TEXT), 300)).split(b'\0')[0]; assert got == x[0] + b'???' + x[1], got
for i in range(200):                    # page: state 1 -> 3, pen behind the name (the page builder itself is not run)
    s = ''.join(rnd.choice(C) for _ in range(rnd.randint(0, 14))); u.mem_write(n.READING, s.encode().ljust(15, b'\0')); st = rnd.choice([1, 3, 10]); u.mem_write(n.STATE + 4, struct.pack('<I', st)); u.mem_write(n.STATE + 0x54, struct.pack('<I', 77))
    u.mem_write(0x022fc18c, struct.pack('<I', 0xe8bd81f8)); call(patch.STUBS['page']); now, pen = struct.unpack('<I', u.mem_read(n.STATE + 4, 4))[0], struct.unpack('<I', u.mem_read(n.STATE + 0x54, 4))[0]; assert (now, pen) == ((10, 77) if st == 10 else (3, min(len(s), n.MAX))), (st, now, pen, s)
print(f'ok: 1500 names, {len(seen)} different checksums, 200 pages')
