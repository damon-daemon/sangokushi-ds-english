"""Pictures of romfile.bin. Numbers = the ones the code uses (table entry N + 1 of the file).
pics.py sheet OUT.png N [N...|A-B]  contact sheet;  pics.py one N OUT.png [WIDTH [BPP]]"""
import os, re, struct, sys
from PIL import Image, ImageDraw
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F = open(R + '/work/fs/files/romfile.bin', 'rb').read(); COUNT = 2079; T = struct.unpack_from(f'<{COUNT}I', F)
HIDDEN = {3000: (868, 32772), 3001: (871, 10244), 3002: (872, 10244), 3003: (869, 516), 3004: (2077, 27688)}      # stored behind another entry, no table number of their own: loader 0x020839a0(number, distance), DS Original Mode
def place(i): return T[HIDDEN[i][0] + 1] + HIDDEN[i][1] if i in HIDDEN else T[i + 1]
def off(i): return place(i) + 4
def size(i): return struct.unpack_from('<I', F, place(i))[0] if i in HIDDEN or i + 1 < COUNT and T[i + 1] else 0
def data(i): return F[off(i):off(i) + size(i)]
PALOF = {**{i: 474 for i in (*range(457, 465), 880, 881, 922, 923)}, 905: 573, **{i: 405 for i in (426, 1061, 1080, 1094, 1103, 1999, 2004, 2005)}, 902: 424, 1098: 1100, 1089: 1084, 1058: 407, 2010: 877, 1994: 1995, 3000: 3003, 3001: 877, 3002: 877, 3004: 2078, **{i: 474 for i in range(465, 473)}, **{i: 2029 for i in range(2031, 2056)}}
WIDTH = {**{i: 232 for i in (404, 426, 427, 1061, 1080, 1094, 1103, 1999, 2004, 2005)}, **{i: 304 for i in (411, 413, 415, 417, 419, 421, 1962)}, **{i: 184 for i in range(2031, 2063)}, 1098: 232, 1056: 192, 2008: 192, 453: 320, 881: 144, 920: 104, 921: 104}      # what the guess gets wrong
def pal(i):
    d = data(i); d = d[:len(d) & ~1]; v = struct.unpack(f'<{len(d) // 2}H', d); P = [tuple((c >> s & 31) * 255 // 31 for s in (0, 5, 10)) for c in v[:256]]
    return P + [(0, 0, 0)] * (256 - len(P))
def ispal(i): return size(i) in (0x20, 0x40, 0x80, 0xa0, 0x200)
def palof(i): return PALOF.get(i) or next((j for j in [*range(i + 1, min(i + 9, COUNT - 1)), *range(i - 1, i - 9, -1)] if ispal(j)), 1)
def width(i): return WIDTH.get(i, 256)
BIT4 = {423, 435, 857, 861, 902, 930, 1068, 1073, 1078, 1099, 1101, 1116, 1960, 568}
def bpp(i): return 4 if i in BIT4 else 8 # 4 if size(palof(i)) in (0x20, 0x40, 0x80, 0xa0) else 8
def pixels(i, w=None, b=None):
    d = data(i); b = b or bpp(i); w = w or width(i)
    if b == 4: d = bytes(x for c in d for x in (c & 15, c >> 4))
    im = Image.new('P', (w, max(8, -(-len(d) // (w * 8)) * 8)))
    for k in range(len(d) // 64): im.paste(Image.frombytes('P', (8, 8), d[k * 64:k * 64 + 64]), (k % (w // 8) * 8, k // (w // 8) * 8))
    return im
def image(i, w=None, b=None, p=None):
    im = pixels(i, w, b); im.putpalette([c for q in pal(p or palof(i)) for c in q]); return im.convert('RGB')
def sheet(L, out, cols=4):
    ims = [(i, image(i)) for i in L]; rows = []; x = y = h = 0; pos = []
    for i, m in ims:
        if x + m.width > cols * 260: x = 0; y += h + 14; h = 0
        pos.append((x, y)); x += m.width + 4; h = max(h, m.height)
    S = Image.new('RGB', (cols * 260, y + h + 14), (90, 0, 90)); D = ImageDraw.Draw(S)
    for (i, m), (x, y) in zip(ims, pos): D.text((x, y), f'{i} {size(i):x} {bpp(i)}b p{palof(i)}', fill=(255, 255, 0)); S.paste(m, (x, y + 12))
    S.save(out); print(out, S.size)
def nums(a):
    for x in a:
        p, _, q = x.partition('-')
        for i in range(int(p), int(q or p) + 1):
            if size(i) and not ispal(i) and size(i) % 32 == 0: yield i
if __name__ == '__main__':
    if sys.argv[1] == 'sheet': sheet(list(nums(sys.argv[3:])), sys.argv[2])
    else: image(int(sys.argv[2]), *map(int, sys.argv[4:])).save(sys.argv[3])
