"""English lettering in the pictures of romfile.bin (same size, same palette). Picture numbers as in the code (notes/pictures.md).
draw.py [N...]  draw, write work/gfx/N.png (before above after, x 3);  put(romfile) is called by build.py.
Fonts: 'pix' (tools/pixfont.py, capitals 9 px; pix1-3 = 1-3 px narrower), 'mid' and 'small' (tools/tinyfont.py, 7 / 5 px capitals)."""
import collections, functools, os, sys
from PIL import Image
import pics, pixfont, tinyfont
R = pics.R

# ---------------------------------------------------------------- letters: (width, {(x, y)}), y 0 = top of the capitals
@functools.cache
def ink(t, font):
    if font[-1].isdigit():  # 'pix2' = 2 px narrower: letters moved together where their rows leave most room
        n = int(font[-1]); font = font[:-1]; w, k = ink(t, font); cut = []
        for i in range(1, len(t)):
            a, b = ink(t[:i], font), ink(t[:i + 1], font); r = b[1] - a[1]; gap = min((x - u for x, y in r for u, v in a[1] if abs(y - v) <= 1), default=9)
            if gap > 1 and r: cut.append((-gap, i, min(x for x, _ in r)))
        if len(cut) < n: return 999, k
        for _, i, x0 in sorted(sorted(cut)[:n], key=lambda c: -c[1]): k = {(x - (x >= x0), y) for x, y in k}
        return w - n, k
    if font == 'pix':
        g = pixfont.glyphs(); s = set(); x = 0
        for c in t: s |= {(x + i, y - 3) for y, b in enumerate(g[c][0]) for i in range(8) if b & 0x80 >> i}; x += g[c][1]
        return x - 1, s
    w, _, s = tinyfont.render(t, tinyfont.MID if font == 'mid' else tinyfont.SMALL); return w, s
CAP = {'pix': 9, 'mid': 7, 'small': 5}; FONTS = ('pix', 'pix1', 'pix2', 'pix3', 'mid', 'mid1', 'mid2')
def lum(c): return (c[0] * 3 + c[1] * 6 + c[2]) / 10

class Pic:
    def __init__(s, i, w, b, p=None):
        s.i, s.w, s.b = i, w, b; m = pics.pixels(i, w, b); s.p = bytearray(m.tobytes()); s.h = m.height; s.P = pics.pal(p or pics.palof(i)); s.old = bytes(s.p)
    def bytes(s):
        o = bytearray()
        for k in range(s.w * s.h // 64):
            x, y = k % (s.w // 8) * 8, k // (s.w // 8) * 8
            for r in range(8): o += s.p[(y + r) * s.w + x:(y + r) * s.w + x + 8]
        if s.b == 4: o = bytes(o[k] | o[k + 1] << 4 for k in range(0, len(o), 2))
        return bytes(o[:pics.size(s.i)])
    def image(s, p=None): m = Image.frombytes('P', (s.w, s.h), bytes(p or s.p)); m.putpalette([c for q in s.P for c in q]); return m.convert('RGB')
    def clear(s, box, v=0):
        for y in range(box[1], box[3]): s.p[y * s.w + box[0]:y * s.w + box[2]] = bytes([v]) * (box[2] - box[0])
    def near(s, c, skip=0):
        m = s.__dict__.setdefault('memo', {}); k = (*c, skip)      # palette and old picture never change: remember the answers (most of the build time)
        if k not in m: m[k] = s.nearest(c, skip)
        return m[k]
    def nearest(s, c, skip):
        import numpy as np
        if 'used' not in s.__dict__: s.used = list(set(s.old)); s.pal3 = np.array([s.P[j] for j in s.used], float)
        d = s.pal3 - np.array(c, float); q = 2 * d[:, 0] ** 2 + 4 * d[:, 1] ** 2 + 3 * d[:, 2] ** 2
        if skip in s.used: q[s.used.index(skip)] = np.inf
        return s.used[int(q.argmin())]
    def erase(s, box, left=False):
        """take the old lettering out of a textured ground: every row from its left and right neighbours, with the grain of the row"""
        x0, y0, x1, y1 = box; memo = {}
        for y in range(y0, y1):
            def side(xs): c = [s.P[s.old[y * s.w + x]] for x in xs if 0 <= x < s.w]; return c and [sum(q[k] for q in c) / len(c) for k in range(3)]
            l, q = side(range(x0 - 3, x0)), side(range(x1, x1 + 3)); l = l or q; q = l if left and l else q or l
            for x in range(x0, x1):
                t = (x - x0 + .5) / (x1 - x0); c = tuple(round(u + (v - u) * t) for u, v in zip(l, q)); memo.setdefault(c, None)
                if memo[c] is None: memo[c] = s.near(c)
                s.p[y * s.w + x] = memo[c]
    def stamp(s, x, y, t, font, fill, edge):
        """fill = index, or list of indices from the top of the capitals down; edge = index around the letters or None"""
        w, k = ink(t, font); k = {(x + i, y + j) for i, j in k}
        if edge is not None:
            for i, j in {(i + a, j + b) for i, j in k for a in (-1, 0, 1) for b in (-1, 0, 1)} - k:
                if 0 <= i < s.w and 0 <= j < s.h: s.p[j * s.w + i] = edge
        for i, j in k:
            assert 0 <= i < s.w and 0 <= j < s.h, (s.i, t, i, j); s.p[j * s.w + i] = fill if isinstance(fill, int) else fill[max(0, min(j - y, len(fill) - 1))]
        return w
def fit(t, w, fonts=FONTS, what=''):
    for f in fonts:
        if ink(t, f)[0] <= w: return f
    raise SystemExit(f'{what}: {t!r} is {ink(t, fonts[-1])[0]} px, box {w}')
def cap(f): return CAP[f.rstrip('123')]

# ---------------------------------------------------------------- plates: buttons of one kind share one plate; the plate without lettering is put together from all of them
def rgb(s, box): return [[s.P[s.old[y * s.w + x]] for x in range(box[0], box[2])] for y in range(box[1], box[3])]
def dist(a, b): return abs(a[0] - b[0]) + abs(a[1] - b[1]) + abs(a[2] - b[2])
GROUND = {}      # kind -> function(color): can it be the plate? (the lettering is white, gold, grey with a black outline)
def brown(c): return c[0] - c[2] >= 14 and 36 <= lum(c) <= 122
@functools.cache
def plate(kind):
    """palette index of every pixel of the empty plate: the value most buttons agree on (within 40), without the colors of the lettering; holes are filled from the same row"""
    L = [(pic(i), x, y) for i, x, y in KIND[kind][1]]; w, h = KIND[kind][0]; out = []; P = L[0][0].P; x0, y0, x1, y1 = BOX.get(kind[0], (0, 0, w, h)); ok = GROUND.get(kind) or GROUND.get(kind[0], brown)
    for v in range(h):
        row = []
        for u in range(w):
            c = collections.Counter(s.old[(y + v) * s.w + x + u] for s, x, y in L)
            if x0 <= u < x1 and y0 <= v < y1: n = sum(c.values()); c = {a: k for a, k in c.items() if ok(P[a])}; c = c if sum(c.values()) >= max(1, n * .12) else None
            row.append(max(c, key=lambda a: (sum(n for b, n in c.items() if (a == 0) == (b == 0) and dist(P[a], P[b]) <= 40), c[a])) if c else None)
        good = [q for q in range(x0, x1) if row[q] is not None] if y0 <= v < y1 else []
        for u in range(w):
            if row[u] is not None: out.append(row[u])
            elif good: near = sorted(good, key=lambda q: abs(u - q))[:4]; out.append(row[near[(u * 7 + v * 5) % len(near)]])
            else: out.append(out[-w])
    for _ in range(3):      # what still stands out from its surroundings is a rest of the lettering
        new = out[:]
        for v in range(y0, y1):
            for u in range(x0, x1):
                near = [out[b * w + a] for b in range(max(y0, v - 1), min(y1, v + 2)) for a in range(max(x0, u - 4), min(x1, u + 5))]; m = [sorted(P[c][k] for c in near)[len(near) // 2] for k in range(3)]
                if dist(P[out[v * w + u]], m) > SMOOTH: new[v * w + u] = min(near, key=lambda c: dist(P[c], m))
        out = new
    return out
SMOOTH = 40
@functools.cache
def tint(kind):
    """(letters, outline) of all buttons of a kind"""
    p = plate(kind); w, h = KIND[kind][0]; box = BOX.get(kind[0], (0, 0, w, h)); s = pic(KIND[kind][1][0][0]); old = [pic(i).old[(y + v) * pic(i).w + x + u] for i, x, y in KIND[kind][1] for v in range(box[1], box[3]) for u in range(box[0], box[2])]
    q = [p[v * w + u] for v in range(box[1], box[3]) for u in range(box[0], box[2])] * len(KIND[kind][1]); ok = GROUND.get(kind) or GROUND.get(kind[0], brown); f, e = two(s, [c for c, r in zip(old, q) if c and not ok(s.P[c]) and dist(s.P[c], s.P[r]) > 60]); return (e, None) if kind[0] in DARK else (f, e)
def two(s, old, part=5):
    old = sorted(old, key=lambda c: lum(s.P[c])); n = len(old); return collections.Counter(old[-(n // part) - 1:]).most_common(1)[0][0], collections.Counter(old[:n // 5 + 1]).most_common(1)[0][0]
@functools.cache
def pic(i): return Pic(i, pics.width(i), pics.bpp(i))
BOX = {}         # kind -> part of the plate that is wiped; the text stands in its middle
def button(s, kind, x, y, t, m=4):
    (w, h), _ = KIND[kind]; p = plate(kind); x0, y0, x1, y1 = BOX.get(kind[0], (0, 0, w, h))
    for v in range(y0, y1): s.p[(y + v) * s.w + x + x0:(y + v) * s.w + x + x1] = bytes(p[v * w + x0:v * w + x1])
    text(s, t, (x + x0, y + y0, x + x1, y + y1), *tint((kind[0], 0) if kind[0] in ('cmd', 'tab', 'side') else kind), m=m)
def text(s, t, box, fill, edge, m=4, al='c', fonts=FONTS):
    x0, y0, x1, y1 = box; f = fit(t, x1 - x0 - m, fonts, s.i); w = ink(t, f)[0]
    s.stamp((x0 + x1 - w + 1) // 2 if al == 'c' else x0 + m // 2 if al == 'l' else x1 - m // 2 - w, (y0 + y1 - cap(f)) // 2, t, f, fill, edge)
GRID = {459: 'Move|Transport|Prepare War|War|Conscript|Recruit Sold.|Drill|Reorganize|Build Ships', 460: 'Search|Recruit|Reward|Alms|Delegate|Appoint|Dismiss|Confiscate',
    461: 'Alliance|Joint Op.|Truce|Exchange|Aid|Surrender|End Alliance', 462: 'Spy|Officers|Realms|Territories|Battlefields|Specialty|Cities|Realm Map', 463: 'Land Dev.|Farming|Flood Ctrl.|Commerce',
    464: 'Sleeper Agent|Turncoat|Forged Letter|Rival Tigers|Tiger vs. Wolf|Infiltrate|Withdraw', 465: 'Sell Food|Buy Food|Buy Xbows|Buy Hvy XB|Buy Horses', 466: 'Wander|Heal|Special Levy|Tax Rate',
    467: 'Delegate All|Direct All|By City|Military|Production|Adaptive', 468: 'Strategist|General|Military Ofc.|Civil Ofc.|Governor', 469: 'Gold|Food|Crossbows|Heavy XB|Horses|Soldiers|Items|Books', 470: 'Save|Load|Settings|Quit Game|Goals',
    471: 'Battleship|Assault Ship|Fast Boat', 472: 'OK', 458: 'Back', 880: 'Infantry|Cavalry|Crossbows|Heavy XB', 881: 'Persuade|Go', 922: 'Recruit|Set Free|Behead'}      # every command twice: normal, lit
def cells(i): n = 2 if i in (881, 922) else 3; return [(i, k % n * 69, k // n * 21) for k in range(2 * len(GRID[i].split('|')))]
TAB = {457: 'Military|Personnel|Diplomacy|Info|Develop|Schemes|Merchant|Special', 923: 'Move|Officers|Rise Up'}; SIDE = {457: 'System|Rest', 923: 'System|Wait'}
def tabs(i): return [(i, (0, 48, 94, 142)[k % 4], k // 4 * 24) for k in range(2 * len(TAB[i].split('|')))]
def sides(i): return [(i, 190, (0, 21, 43, 64)[k]) for k in range(4)]
KIND = {('cmd', n): ((68, 20), [c for i in GRID for c in cells(i)[n::2]]) for n in (0, 1)}
KIND |= {('tab', n): ((46, 24), [c for i in TAB for c in tabs(i)[n::2]]) for n in (0, 1)} | {('side', n): ((42, 21), [c for i in SIDE for c in sides(i)[n::2]]) for n in (0, 1)}
BOX |= {'cmd': (3, 2, 65, 18), 'tab': (4, 5, 42, 19), 'side': (4, 3, 38, 18)}
GROUND |= {'cmd': lambda c: c[0] - c[2] >= 14 and 50 <= lum(c) <= 122}
def grid(i):
    s = Pic(i, pics.width(i), 8)
    for k, (_, x, y) in enumerate(cells(i)): button(s, ('cmd', k % 2), x, y, GRID[i].split('|')[k // 2], 1)
    return s
def tab(i):
    s = Pic(i, 256, 8)
    for k, (_, x, y) in enumerate(tabs(i)): button(s, ('tab', k % 2), x, y, TAB[i].split('|')[k // 2], -2)
    for k, (_, x, y) in enumerate(sides(i)): button(s, ('side', k % 2), x, y, SIDE[i].split('|')[k // 2], -2)
    return s
# ---------------------------------------------------------------- all other buttons: SHEET[picture] = [(kind, x, y, text)], SIZE / BOX / GROUND per kind
def sat(n, lo=0): return lambda c: max(c) - min(c) >= n and lum(c) >= lo
def grey(lo, hi): return lambda c: lo <= lum(c) <= hi
def blue(n, lo=0): return lambda c: c[2] - c[0] >= n and lum(c) >= lo
def shades(i): return hash(tuple(pics.pal(pics.palof(i))))
SHEET = {}; SIZE = {}; DARK = {'h32', 'h42', 'h52', 'h38', 'h78', 'h122', 'o0', 'o1'}      # DARK: dark letters without outline
def kinds(names, size, box, ground):
    for n, g in zip(names.split(), ground): SIZE[n] = size; BOX[n] = box; GROUND[n] = g
G4 = (sat(70, 45), sat(90, 70), sat(100, 110), grey(62, 92))      # button guide: normal, lit, pressed, not possible
kinds('g0 g1 g2 g3', (56, 23), (22, 5, 52, 18), G4); kinds('e0 e1 e2 e3', (56, 23), (4, 5, 52, 18), G4); kinds('s0 s1 s2 s3', (56, 23), (20, 5, 52, 18), G4); kinds('w0 w1 w2 w3', (123, 23), (21, 5, 118, 18), G4)
SHEET[406] = [(k + str(r % 4), 57 * c, 49 + 23 * r, t) for r in range(8) for c, (k, t) in enumerate([('g', 'Cancel'), ('g', 'Back'), ('g', 'OK'), ('e', 'End')] if r < 4 else [('g', 'Switch'), ('g', 'OK'), ('g', 'Sort'), ('s', 'Items')])]
SHEET[1058] = [(f'g{k}', 57 * k, 0, 'OK') for k in range(4)]; SHEET[1381] = [(f'g{k}', 57 * k, 0, 'End') for k in range(4)]
SHEET[2000] = [(f'w{k}', k % 2 * 124, k // 2 * 23, 'Back to Menu') for k in range(4)] + [(f'g{k}', 57 * k, y, t) for y, t in ((46, 'Prev'), (69, 'Next')) for k in range(4)]
N2 = (sat(24, 30), sat(24, 110)); kinds('n0 n1', (40, 20), (3, 3, 37, 17), N2); kinds('m0 m1', (40, 20), (14, 3, 37, 17), N2)
SHEET[579] = [(k + str(n), x, y, t) for n, y in ((0, 22), (1, 64)) for k, x, t in (('n', 85, 'Clear'), ('m', 128, 'Max'), ('m', 171, 'Min'), ('n', 214, 'OK'))]
kinds('o0 o1', (60, 16), (8, 1, 53, 15), (blue(25, 110), grey(72, 112)))
SHEET[900] = [(f'o{n}', 1 + 62 * n, 17 * k, t) for n in (0, 1) for k, t in enumerate('Beginner|Expert|Historical|Fictional|||On|Off|Normal|Fast'.split('|')) if t]
kinds('d0 d1', (79, 20), (8, 3, 71, 18), (sat(40, 14), sat(60, 50))); kinds('q0 q1', (62, 20), (7, 3, 55, 18), (sat(40, 14), sat(60, 50)))
SHEET[890] = [(f'd{k % 2}', (0, 81, 161)[k % 3], k // 3 * 22, t) for k, t in enumerate(t for t in 'Accept|Refuse|Offer Terms|Strategist|Seize Envoy|Map'.split('|') for _ in (0, 1))]
SHEET[890] += [(f'q{k % 2}', 64 * (k % 4), 88 + k // 4 * 22, t) for k, t in enumerate(t for t in 'Gold|Food|Crossbows|Heavy XB|Horses|Soldiers|Items|Back'.split('|') for _ in (0, 1))]
kinds('y0 y1 z0 z1', (36, 15), (3, 2, 33, 13), (sat(20), lambda c: c[1] - c[0] >= 20, sat(20), lambda c: max(c) - min(c) < 110 and lum(c) >= 90))
SHEET[492] = [('y0', 8, 58, 'Yes'), ('y1', 46, 58, 'Yes'), ('z0', 83, 58, 'No'), ('z1', 120, 58, 'No')]; SHEET[868] = [(k, 216, y, t) for k, y, t in (('y0', 8, 'Yes'), ('y1', 24, 'Yes'), ('z0', 41, 'No'), ('z1', 57, 'No'))]; SHEET[3000] = SHEET[868]
for w in (32, 42, 52, 38, 78, 122): kinds(f'h{w}', (w, 17), (2, 2, w - 2, 16), (blue(18, 140),))
kinds('k0 k1', (139, 16), (4, 2, 135, 14), (sat(40, 48), grey(75, 150))); kinds('l0 l1', (51, 16), (13, 2, 47, 14), (sat(40), grey(75, 150))); kinds('r0 r1', (51, 16), (4, 2, 38, 14), (sat(40), grey(75, 150)))
def row(y, t, w=32, x=0): return [(f'h{w}', x + w * k, y, e) for k, e in enumerate(t.split('|')) if e]
TOP = row(0, 'Food|Delegate|Name|Soldiers', 52) + row(0, 'Governor', 42, 208) + row(17, 'Popul.|Reading', 52) + row(17, 'Strateg.', 42, 208) + [('l0', 104, 17, 'Prev'), ('r0', 157, 17, 'Next')]
LOW = [('k0', 0, 119, 'OK'), ('k1', 0, 153, 'OK')] + row(153, 'Host.', 32, 182) + row(153, 'Owned', 42, 214) + row(170, 'Place|Ruler', 52, 140) + [('l1', 128, 187, 'Prev'), ('r1', 181, 187, 'Next')]
SHEET[572] = TOP + row(34, 'Rank|Loyal|Age|Years|War|Drill|Int|Pol') + row(51, 'Charm|Land|Naval|Item|Unit|Mor.|Hidden|Men') + row(68, 'Tax|Farm|Ofcrs|Supp.|Gold|Com.|Dev.|Flood') + row(85, 'Aslt.|Irrig.|XB|XB Pr|Hs Pr|Buy|Horse|H.XB') + row(102, 'Battl.|Fast|Sell|HX Pr') + LOW + row(187, 'Health|Task|Act|Sex')
SHEET[905] = TOP + row(34, 'Name', 78) + row(34, 'Type', 32, 78) + row(34, 'Item Effect', 122, 110) + row(102, 'Battl.|Fast|Sell|HX Pr') + LOW + row(187, 'Health|Task|Act|No.')
SHEET[1087] = [('l0', 0, 108, 'Prev'), ('r0', 52, 108, 'Next'), ('l1', 104, 108, 'Prev'), ('r1', 52, 125, 'Next')]
kinds('c0 c1 c2', (82, 22), (5, 4, 77, 19), (blue(12, 40), blue(12, 70), blue(12, 110)))
SHEET[1095] = [(f'c{k}', 84 * k, y, t) for y, t in ((0, 'Reroll'), (24, 'OK')) for k in range(3)]
kinds('a0 a1', (40, 19), (1, 2, 39, 18), (blue(30), blue(30, 50))); SHEET[1092] = [(f'a{k % 2}', 40 * (k % 6), k // 6 * 19, t) for k, t in enumerate(t for t in 'War|Int|Pol|Charm|Land|Naval'.split('|') for _ in (0, 1))]
kinds('f0 f1 f2 f3', (37, 21), (3, 3, 34, 19), (blue(20), blue(20, 80), sat(30), sat(30, 80))); SHEET[1090] = [(f'f{k}', 56 + 38 * k, 0, t) for k, t in enumerate(('Male', 'Male', 'Female', 'Female'))]
kinds('v0 v1', (47, 22), (4, 4, 43, 18), (blue(8, 30), blue(8, 90))); SHEET[1089] = [('v0', 0, 47, 'Del'), ('v1', 48, 47, 'Del'), ('v0', 96, 47, 'OK'), ('v1', 144, 47, 'OK')]
kinds('p0 p1 p2 p3', (54, 24), (4, 4, 49, 20), (lambda c: c[2] >= c[0] and 45 <= lum(c) <= 150, blue(0, 70), blue(0, 90), grey(28, 85)))
SHEET[427] = [(f'p{n}', (8, 63, 119, 173)[n], 25 * k, f'{k + 1} Player' + 's' * (k > 0) if k < 8 else 'Watch') for k in range(9) for n in range(4)]
for i, L in SHEET.items():
    for k, x, y, t in L: KIND.setdefault((k, shades(i)), (SIZE[k], []))[1].append((i, x, y))
def sheet(i):
    s = Pic(i, pics.width(i), 8)
    for k, x, y, t in SHEET[i]: button(s, (k, shades(i)), x, y, t, 1)
    if i in EXTRAS: EXTRAS[i](s)
    return s
def settings(s):
    for y, n, L in ((0, 48, 'Level'), (17, 48, 'Mode'), (34, 48, 'New Ofc.'), (84, 60, 'Text Speed'), (114, 48, 'Sound')):
        for k in (0, 1): sprite(s, (128 + n * k, y, 128 + n * k + n, y + 17), L)
    for y in (50, 67): sprite(s, (128, y, 200, y + 17), 'Other Battles'); sprite(s, (200, y, 248, y + 17), 'Reset')
def points(s):
    for y in range(42, 59):
        for x in range(42, 94): s.p[y * 256 + x] = s.old[(60 + y % 2 + (y - 42) % 12 // 2 * 2) * 256 + x]
    sprite(s, (42, 43, 94, 57), 'Points', wipe=False)
EXTRAS = {900: settings, 1092: points}
# ---------------------------------------------------------------- lettering on nothing (color 0): lines of menus, words of the battle menu
def sprite(s, box, t, al='c', wipe=True, m=2, fonts=FONTS):
    x0, y0, x1, y1 = box; old = [c for y in range(y0, y1) for c in s.old[y * s.w + x0:y * s.w + x1] if c]; f, e = two(s, old)
    if wipe: s.clear(box)
    text(s, t, box, f, e, m, al, fonts)
LINE = {404: 'New Game|Load Game|Register New Officers|Connect to Another DS|Gallery|Tutorial|Settings', 2004: 'DS Original Mode|Orthodox Mode|Challenge Scenarios', 1080: 'Create New Ruler|Create New Officer|Edit New Officer|Delete New Officer|Link Founding Officer',
    426: "184  The Yellow Turbans rise|189  Dong Zhuo's tyranny|194  Warlords divide the land|201  Liu Bei bides his time|208  The Sleeping Dragon soars|221  The three kingdoms stand|235  Jiang Wei takes up the cause",
    2005: "1  Quell the Yellow Turbans|2  Strike Down Dong Zhuo|3  The Little Conqueror|4  Battle of Guandu|5  The Three Realms Plan|6  The Nanman King's Advance|7  Jiang Wei Marches North", 1061: 'Link Founding|Link Duel|Send Data|Receive Data|DS Wireless Play|DS Download Play',
    1094: 'Change Name|New Name|Birthday, Age, Face|Abilities|Save', 1103: 'View Officers|Specialty Items|Delete Data', 1999: 'Map Screen Guide|Battle Screen Guide', 1098: 'Officer File|Event Pictures|Basic Items|Specialty Items'}
def lines(i):
    s = Pic(i, 232, 8); L = LINE[i].split('|'); Y = [0, 17, 40, 57, 80, 97] if i == 1061 else [17 * k for k in range(len(L))]; x0 = {426: 1, 2005: 9}.get(i, 12)
    for y, t in zip(Y, L): line(s, y, t, x0)
    return s
def line(s, y, t, x):
    old = [c for c in s.old[y * 232:(y + 17) * 232] if c]; f, e = two(s, old); s.clear((0, y, 232, min(s.h, y + 18))); s.stamp(x + 1, y + 4, t, 'pix', f, e)
WORD = {870: 'Wait|Move|Attack|Scheme|Info|Retreat|Sortie|Delegate|System', 871: 'Normal|All-Out|Surprise|Archery|Fire Arr.|Charge|Duel|Back', 872: 'Fire|Ambush|Persuade|Infight|False Ord.|Douse|Back', 873: 'Allies|Enemies|Back', 874: 'Retreat All|Reserves|Back',
    875: 'Sleepers|Turncoats|Officers|Back', 876: 'Stealth|Normal|Back', 2010: 'Settings|Suspend|Back',
    3001: 'Normal|Archery|Surprise|Charge|Feint|Duel|Parry|Deflect|Lone Rider|Cav. Chg.|Scale Wall|Warn Shot|All-Out|Volley|Gate Shot|Fire Arr.|Snipe|Rapid Fire|Back|Next',
    3002: 'Douse|Fire|Ambush|False Ord.|Infight|Refute|Inferno|Taunt|Persuade|Heal|Inspire|Lure|Prayer|Ram|Survival|Back|Next'}
def words(i):
    s = Pic(i, 256, 8); L = WORD[i].split('|')
    for k, t in enumerate(L): x, y = k % 5 * 51, k // 5 * 18; sprite(s, (x, y, x + 51, y + 18), t)
    return s
def ends(i):
    s = Pic(i, 256, 8)
    for x, y, t in ((149, 3, 'Back'), (213, 3, 'End'), (149, 43, 'OK')): sprite(s, (x - 2, y, x + 32, y + 16), t)
    return s
# ---------------------------------------------------------------- headings in their frame of clouds (4 bit, 256 x 32 each)
HEAD = {423: 'Select Scenario|Select Game|Tutorial', 435: 'Select Ruler', 902: 'Settings', 930: 'Gallery', 1078: 'New Officers', 1099: 'Link Play|Link Duel|Link Founding'}
KIND['head', 0] = ((180, 32), [(i, 0, 32 * k) for i in HEAD if i != 902 for k in range(len(HEAD[i].split('|')))]); BOX['head'] = (48, 5, 124, 22); GROUND['head'] = grey(20, 78)
def head(i):
    s = Pic(i, 256, 4)
    for k, t in enumerate(HEAD[i].split('|')): button(s, ('head', 0), 0, 32 * k, t, 2)
    if i == 1078: sprite(s, (184, 0, 216, 20), 'Ruler'); s.clear((216, 0, 256, 20)); sprite(s, (216, 0, 248, 20), 'Officer', m=0)      # only 32 px are shown
    return s
def press(i):
    s = Pic(i, 256, 4); s.clear((0, 0, 256, 40)); f, e = two(s, [c for c in s.old if c])
    for t, y in (('Press the START button', 4), ('or touch the lower screen', 24)): s.stamp((224 - ink(t, 'pix')[0]) // 2, y, t, 'pix', f, e)
    return s
def missing(i): s = Pic(i, 256, 4); sprite(s, (0, 0, 72, 25), 'Not found'); return s
# ---------------------------------------------------------------- panels: 'x0-x1 yc text [l|r|c] [limit]' = place of the old label (around the line yc), text left / right aligned at most from / to `limit`; '_' alone = only wiped; '~' = space
SMALL6 = 'XB|H.XB|Horse|Battl.|Aslt.|Fast'.split('|'); ROWS = (99, 114, 129, 144, 159, 174)
def city(x):
    L = [f'{x[0]}-{x[0] + 25} {y} {t} l {x[0] + 25} N' for y, t in zip(ROWS, SMALL6)] + [f'{x[1]}-{x[1] + 25} {y} {t} l {x[1] + 25} N' for y, t in zip(ROWS, 'Sell Buy XB H.XB Horse'.split())]
    return '|'.join(L + [f'{x[2]}-{x[2] + 25} {y} {t} l {x[2] + 25} N' for y, t in zip(ROWS, 'Dev. Farm Flood Irrig. Com.'.split())] + [f'{x[3]}-{x[3] + 25} {y} {t} l {x[3] + 25} N' for y, t in zip(ROWS, 'Ofcrs Supp. Tax'.split())])
STAT = 'War Int Pol Chm Lnd Nav'.split()
def stats(x0, x1, ys, lim): return '|'.join(f'{x0}-{x1} {y} {t} r {lim}' for y, t in zip(ys, STAT))
PANEL = {431: stats(142, 153, (54, 64, 74, 84, 94, 104), 137), 479: ('65-97 21 Ruler l 98 B|65-97 45 Strat. l 98 B|65-97 69 Gov. l 98 B|158-190 13 Pop. r 156 B|158-190 32 Gold r 156 B|158-190 52 Food r 156 B|158-190 72 Men r 156 B|' + city((6, 72, 133, 199))),
    924: ('61-119 13 Wanderer l 119 B|68-100 32 Gold c 100 B|68-100 50 Food c 100 B|163-195 32 Men c 196 B|163-196 50 Ofcrs c 196 B|' + city((6, 72, 135, 198))),
    859: '66-79 46 _|66-79 131 _|12-61 64 Soldiers r|12-61 78 War~Funds r|12-61 92 Food r|12-61 149 Soldiers r|12-61 163 War~Funds r|12-61 177 Food r|68-85 110 vs c 85 V|131-155 139 Morale l 163|131-161 154 Soldiers l 163|131-162 169 Mobility l 163',
    906: '170-201 17 Years l 203 B|170-201 38 Loyalty l 203 B|170-203 59 Items l 203 B|78-109 59 Age c 109 B|' + '|'.join(f'17-49 {y} {t} l 50 B' for y, t in zip((88, 107, 126, 145, 164), 'Place War Int. Pol. Charm'.split())) + '|' + '|'.join(f'146-178 {y} {t} l 180 B' for y, t in zip((88, 107, 126, 145, 164), 'Land Naval Men Drill Morale'.split())),
    934: '127-158 11 Kin: r|98-130 32 Born: r|98-130 47 War: r|98-130 62 Land: r|98-130 77 Naval: r|170-202 32 Life: r|170-202 47 Int: r|170-202 62 Pol: r|170-202 77 Charm: r|39-71 97 Affin.: r 36|39-71 112 Luck: r|103-137 97 Duty: r|103-137 112 Calm: r|165-197 97 Ambit.: r 162|165-197 112 Brave: r',
    1106: '63-100 17 Defender l 104|155-192 17 Attacker r 150|99-113 30 _|179-193 30 _|63-88 49 Allies l|168-193 49 Allies r|99-113 63 _|179-193 63 _|117-141 85 vs c 141 V|3-28 82 Cmdr l 30|187-213 82 Cmdr l 216|' + '|'.join(f'{x0 + 12 * (y == 99)}-{x0 + 25} {y} {t} r {x0 - 4}' for x0 in (18, 157) for y, t in zip((99, 114, 129, 144, 159), 'Gold Food Ofcrs Men Reinf.'.split())),
    1081: '88-101 61 / c|124-150 61 born c|172-186 61 yrs l 192|71-95 78 Combat r 64 L|132-156 78 Cmd. r 133 L|71-95 91 Strat. r 64 L|132-156 91 Ctrl. r 132 L|' + stats(204, 217, (26, 39, 52, 65, 78, 91), 200),
    1996: '61-73 48 Age r 58|93-106 48 Yrs r 90|125-138 48 Loy r 122|156-169 48 Itm r 153|66-79 61 Men r 62|115-128 61 Drl r 111|152-164 61 Mor r 148|8-32 78 Combat r 4 L|95-119 78 Cmd. r 95 L|8-32 91 Strat. r 4 L|95-119 91 Ctrl. r 94 L|' + stats(194, 207, (26, 39, 52, 65, 78, 91), 192),
    898: '16-70 44 Scenario l 80 B|14-85 81 Players l 86 B|' + stats(144, 156, (130, 140, 150, 160, 170, 180), 138),
    926: '33-129 49 Officer~File c 129 G|33-129 77 Event~Pictures c 129 G|33-129 105 Basic~Items c 129 G|33-129 133 Specialty~Items c 129 G',
    1062: '|'.join(f'23-55 {y} {t} l 60 F' for y, t in zip((37, 55, 73, 91, 109), 'Vanguard Second Third Vice~Gen. General'.split())) + '|62-75 136 War r 59|95-108 136 Int r 92|127-140 183 War r 124|160-173 183 Int r 157|101-124 158 Won c 124 V|143-167 158 Lost c 167 V',
    1056: '|'.join(f'16-73 {17 + 14 * k} {t} c 73' for k, t in enumerate('Prepare~War|Drill|Search|Land~Dev.|Farming|Flood~Control|Commerce|Battleship|Assault~Ship|Fast~Boat'.split('|'))),
    878: '44-85 57 Soldiers l 86 F|44-85 80 Cavalry l 86 F|44-85 102 Xbows l 86 F|44-85 125 Heavy~XB l 86 F', 2008: '77-110 17 Rating c 110 B'}
HIGH = {'B': 9, 'V': 13, 'G': 13, 'F': 9, 'L': 7, 'N': 7}
def panel(i):
    s = Pic(i, pics.width(i), 8); L = []
    for d in PANEL[i].split('|'):
        d = d.split(); x0, x1 = map(int, d[0].split('-')); big = d[-1] if d[-1] in HIGH else ''; d = d[:-1] if big else d; L.append((x0, x1, int(d[1]), d[2].replace('~', ' '), d[3] if len(d) > 3 else 'l', int(d[4]) if len(d) > 4 else None, big))
    for x0, x1, yc, t, al, lim, big in L: h = HIGH.get(big, 7); s.erase((max(0, x0 - 2), max(0, yc - h), min(s.w, x1 + 1 + (big != 'L')), min(s.h, yc + h + 1)), big == 'L')
    for x0, x1, yc, t, al, lim, big in L:
        if t == '_': continue
        h = HIGH.get(big, 7) - 1; box = [c for y in range(max(0, yc - h), min(s.h, yc + h)) for c in s.old[y * s.w + x0:y * s.w + x1]]; f, e = two(s, box, 14 if big == 'G' else 5)
        lo, hi = (min(x0, lim or x0), x1) if al == 'r' else (x0, max(x1, lim or 0)); n = fit(t, hi - lo - (big == 'N'), what=i); w = ink(t, n)[0]
        s.stamp({'l': lo, 'r': x1 - w, 'c': (lo + hi - w + 1) // 2}[al], yc - cap(n) // 2, t, n, f, e)
    if i in EXTRAS: EXTRAS[i](s)
    return s
def emblems(s):
    for y, t, hue in ((41, 'DEF', 2), (126, 'ATK', 0)):
        at = [(v * 256 + u) for v in range(y - 12, y + 13) for u in range(3, 28) if (u - 15) ** 2 + (v - y) ** 2 <= 146]; old = [s.old[a] for a in at]; f, e = two(s, old)
        g = collections.Counter(c for c in old if s.P[c][hue] - s.P[c][2 - hue] >= 60).most_common(1)[0][0]
        for a in at: s.p[a] = g
        s.stamp(15 - ink(t, 'mid')[0] // 2, y - 3, t, 'mid', f, e)
def sizes(s):
    for x, t in ((67, 'S'), (91, 'M'), (115, 'L')):
        old = [c for y in range(195, 205) for c in s.old[y * 256 + x:y * 256 + x + 9]]; k = min(old, key=lambda c: lum(s.P[c])); s.clear((x, 195, x + 9, 205), collections.Counter(c for c in old if lum(s.P[c]) > 170).most_common(1)[0][0]); s.stamp(x + 2, 196, t, 'mid', k, None)
EXTRAS |= {859: emblems, 479: sizes}
# ---------------------------------------------------------------- big lettering with soft edges
def soft(size, t, h, name='NotoSerif-CondensedBlack.ttf'):
    """mask of the text with soft edges, letters as high as fit into h px and size[0]; -> list of rows 0-255"""
    import fonts
    from PIL import ImageDraw, ImageFont
    k = 4
    for z in range(h * 2 * k, 8, -1):
        f = ImageFont.truetype(fonts.find(name), z); b = f.getbbox(t)
        if b[2] - b[0] <= (size[0] - 4) * k and b[3] - b[1] <= h * k: break
    m = Image.new('L', (size[0] * k, size[1] * k)); ImageDraw.Draw(m).text(((m.width - b[2] - b[0]) / 2, (m.height - b[3] - b[1]) / 2), t, 255, font=f); return m.resize(size, Image.BOX)
def grown(m, r):
    from PIL import ImageChops
    o = m
    for a in range(-r, r + 1):
        for b in range(-r, r + 1):
            if a * a + b * b <= r * r + 1: o = ImageChops.lighter(o, ImageChops.offset(m, a, b))
    return o
def letters(s, box, t, h, top, low, edge, glow=None, r=1):
    """smooth lettering in the middle of box: gradient top -> low, edge (r px), glow around it; transparent ground (0) stays where nothing is drawn"""
    x0, y0, x1, y1 = box; size = x1 - x0, y1 - y0; m = soft(size, t, h); e = grown(m, r); g = grown(m, r + 2) if glow else None; memo = {}
    a, b, c = m.load(), e.load(), g and g.load()
    for y in range(size[1]):
        k = min(1, max(0, (y - (size[1] - h) / 2) / h)); f = [u + (v - u) * k for u, v in zip(top, low)]
        for x in range(size[0]):
            at = (y0 + y) * s.w + x0 + x; old = s.p[at]; col = None if old == 0 else s.P[old]
            for lay, colr in ((c, glow), (b, edge), (a, f)):
                if lay is None or not lay[x, y]: continue
                v = lay[x, y] / 255
                if col is None: col = tuple(colr) if v > .45 else None
                else: col = tuple(p + (q - p) * v for p, q in zip(col, colr))
            if col is not None and (old == 0 or tuple(col) != s.P[old]):
                key = tuple(round(q) for q in col)
                if key not in memo: memo[key] = s.near(key)
                s.p[at] = memo[key]
TACTIC = dict(zip(range(2031, 2063), 'Surprise|Charge|Feint|Duel|Parry|Deflect|Lone Rider|Cavalry Charge|Scale Wall|Warning Shot|All-Out Attack|Volley|Gate Shot|Fire Arrows|Snipe|Rapid Fire|Firefighting|Fire|Ambush|False Order|Infighting|Refute|Pitfall|Inferno|Taunt|Persuade|Heal|Inspire|Lure|Prayer|Ram|Survival'.split('|')))
def tactic(i):
    s = Pic(i, 184, 8); s.clear((0, 0, 184, 48)); c = ((255, 236, 120), (225, 150, 20), (60, 20, 0)) if i < 2056 else ((205, 215, 225), (110, 125, 145), (10, 15, 25)); letters(s, (0, 4, 184, 42), TACTIC[i], 24, *c, None, 2); return s
def victory(i):
    s = Pic(i, 256, 8); s.clear((0, 0, 256, 64)); letters(s, (4, 8, 124, 58), 'Victory', 34, (250, 225, 130), (190, 140, 50), (20, 10, 0), None, 2); letters(s, (128, 8, 252, 58), 'Defeat', 34, (180, 80, 80), (100, 25, 25), (25, 10, 10), (190, 170, 170), 2); return s
def result(i):
    """goal reached / challenge failed, and below the same shapes in white (the flash)"""
    s = Pic(i, 256, 8); s.clear((0, 0, 224, 31)); s.clear((0, 57, 224, 87)); letters(s, (0, 1, 96, 28), 'Achieved!', 17, (255, 240, 130), (230, 150, 40), (30, 10, 0), (255, 255, 255), 1); letters(s, (102, 1, 218, 28), 'Challenge Failed', 17, (235, 200, 130), (170, 110, 50), (30, 15, 0), None, 1)
    w = s.near((255, 255, 255))
    for y in range(28):
        for x in range(224):
            if s.p[y * 256 + x]: s.p[(y + 56) * 256 + x] = w
    return s
def the_end(i): s = Pic(i, 256, 4); s.clear((0, 0, 66, 64)); s.clear((66, 16, 80, 64)); letters(s, (0, 10, 64, 54), 'End', 30, (255, 255, 255), (215, 225, 235), (0, 0, 0), None, 2); return s
def duel(i):
    s = Pic(i, 256, 8); f, e = two(s, [c for y in range(16) for c in s.old[y * 256 + 224:y * 256 + 256] if c]); s.clear((224, 0, 256, 32))
    for (x, y), t in (((224, 0), 'Sw'), ((240, 0), 'Sl'), ((224, 16), 'Th')): s.stamp(x + 8 - ink(t, 'mid')[0] // 2, y + 4, t, 'mid', f, e)
    for y, t in ((133, 'A'), (147, 'G')):
        old = [c for v in range(y + 1, y + 13) for c in s.old[v * 256 + 134:v * 256 + 147]]; g = collections.Counter(c for c in old if max(s.P[c]) - min(s.P[c]) >= 50).most_common(1)[0][0]; s.clear((135, y + 2, 146, y + 12), g); s.stamp(138, y + 3, t, 'pix', two(s, old)[0], None)
    s.clear((96, 171, 144, 199)); letters(s, (96, 171, 144, 199), 'Start!', 18, (255, 255, 255), (225, 225, 225), (0, 0, 0), None, 1); return s
def seasons(i):
    """signs on the map when a season begins, 28 x 32 each (stored as tiles, 14 to a row; index 1 = black, up to 63 = white; the panel above shows the full word)"""
    s = Pic(i, 112, 8); s.P = [(min(255, k * 4),) * 3 for k in range(256)]; s.P[1] = (0, 0, 0); s.clear((0, 0, 112, 32))
    for k, t in enumerate(('Spr', 'Sum', 'Aut', 'Win')): letters(s, (k * 28, 0, k * 28 + 28, 28), t, 14, (252, 252, 252), (225, 225, 225), (0, 0, 0), None, 1)
    return s
JOBS = {484: seasons, **{i: grid for i in GRID}, **{i: tab for i in TAB}, **{i: sheet for i in SHEET}, **{i: lines for i in LINE}, **{i: words for i in WORD}, **{i: head for i in HEAD}, **{i: panel for i in PANEL}, **{i: tactic for i in TACTIC}, 1066: victory, 2006: result, 1116: the_end, 1064: duel, 912: ends, 1960: press, 1101: missing}
def one(i):
    try: return JOBS[i](i).bytes()
    except SystemExit as e: raise RuntimeError(e) from None      # a worker that exits would leave the pool waiting for ever
def put(f):
    """romfile.bin with the English pictures"""
    f = bytearray(f); assert bytes(f) == pics.F, 'romfile.bin is not the one in work/'
    import multiprocessing
    with multiprocessing.get_context('fork').Pool(min(8, max(1, (os.cpu_count() or 2) // 2))) as pool: done = pool.map(one, JOBS, chunksize=2)
    for i, b in zip(JOBS, done): assert len(b) == pics.size(i); f[pics.off(i):pics.off(i) + len(b)] = b
    return bytes(f)
if __name__ == '__main__':
    os.makedirs(R + '/work/gfx', exist_ok=True)
    for i in map(int, sys.argv[1:]) if sys.argv[1:] else JOBS:
        s = JOBS[i](i); a, b = s.image(s.old), s.image(); o = Image.new('RGB', (s.w, s.h * 2 + 2), (255, 0, 255)); o.paste(a, (0, 0)); o.paste(b, (0, s.h + 2)); o.resize((o.width * 3, o.height * 3), 0).save(f'{R}/work/gfx/{i}.png')
