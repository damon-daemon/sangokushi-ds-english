"""Build build/sangokushi_ds_en.nds + .xdelta from tl/.  build.py [--jp | --rom]     --jp: only checks that everything is written back byte-identical; --rom: test build without the .xdelta (faster)."""
import hashlib, os, struct, subprocess, sys
import ndspy.rom
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.chdir(R)
if not os.path.exists('work/fs/files/romfile.bin'): subprocess.run([sys.executable, 'tools/extract.py'], check=True)
import bio, draw, glyphtext, names, patch, progstr
SHA1 = '4773da504c27da58d821461efffa5663f98694a9'; OUT = R + '/build/sangokushi_ds_en'; TITLE = 'Sangokushi DS\nKoei'      # name in the DS menu
def crc16(d):
    c = 0xffff
    for b in d:
        c ^= b
        for _ in range(8): c = c >> 1 ^ (0xa001 if c & 1 else 0)
    return c
def banner(b):
    b = bytearray(b); assert b[:2] == b'\1\0' and struct.unpack_from('<H', b, 2)[0] == crc16(b[0x20:0x840]), 'unexpected banner'
    b[0x240:0x840] = TITLE.encode('utf-16le').ljust(256, b'\0') * 6; struct.pack_into('<H', b, 2, crc16(b[0x20:0x840])); return bytes(b)
def save(rom): d = bytearray(rom.save()); d[0x1000:0x1004] = bytes(4); return bytes(d)      # ndspy leaves four bytes there that the original does not have
def main():
    raw = open(R + '/sangokushi_ds.nds', 'rb').read(); assert hashlib.sha1(raw).hexdigest() == SHA1, 'unexpected ROM'
    rom = ndspy.rom.NintendoDSRom(raw); arm9 = bytearray(rom.arm9); ovs = rom.loadArm9Overlays(); fid = rom.filenames.idOf('files/romfile.bin'); rf = rom.files[fid]; bios = bio.read(rf)
    if '--jp' in sys.argv:
        s = save(rom); assert s == raw[:len(s)] and not raw[len(s):].strip(b'\xff'), 'ROM'
        assert bytes(rom.loadArm9().save()) == bytes(rom.arm9), 'arm9'; assert bio.write(rf, bios) == rf, 'biographies'
        for i, o in ovs.items(): assert not o.compressed and bytes(o.save()) == bytes(rom.files[o.fileID]), f'overlay {i}'
        return print(f'byte-identical: ROM, arm9, {len(ovs)} overlays, {len(bios)} biographies')
    pairs = {j.decode('cp932'): e for j, e in names.load().items()}; im = {'A9': (0x02000000, arm9), **{f'{i:02d}': (o.ramAddress, bytearray(o.data)) for i, o in ovs.items()}}
    ss = progstr.survey({t: (b, bytes(d)) for t, (b, d) in im.items()}); en, errs = progstr.english(ss); be, e2 = bio.english(); gs = glyphtext.survey({t: (b, bytes(d)) for t, (b, d) in im.items()}); ge, e3 = glyphtext.english(gs)
    if errs + e2 + e3: sys.exit('\n'.join(errs + e2 + e3))
    w, full = patch.fonts(arm9); progstr.INSIDE |= progstr.inside(im, ss); tail = bytearray(patch.head(full)); tail += bytes(-len(tail) % 4); mark = len(tail); ptrs = progstr.put(im, ss, en, tail, patch.EXTRA); moved = len(tail) - mark; glyphtext.put(im, gs, ge, tail, patch.EXTRA, patch.letter_number()); extra = patch.apply(arm9, im, tail, w, pairs)
    for i, o in ovs.items(): o.data = im[f'{i:02d}'][1]; rom.files[o.fileID] = o.save()
    rom.files[fid] = bio.write(draw.put(rf), [be.get(i, b) for i, b in enumerate(bios)])      # pictures first: their places are those of the original file
    patch.put(rom, arm9, extra); rom.iconBanner = banner(rom.iconBanner)
    os.makedirs(R + '/build', exist_ok=True); open(OUT + '.nds', 'wb').write(save(rom))
    print(f'{sum(e is not None for e in en.values())} of {len(ss)} strings in English, {ptrs} pointers, {moved} bytes of them in added memory; {len(ge)} of {len(gs)} glyph texts; {len(be)} of {len(bios)} biographies; added memory {len(extra[0])} + {extra[1]} bytes; ROM {os.path.getsize(OUT + ".nds")}')
    if '--rom' in sys.argv: return
    subprocess.run(['xdelta3', '-f', '-e', '-9', '-S', 'djw', '-B', str(1 << 26), '-s', R + '/sangokushi_ds.nds', OUT + '.nds', OUT + '.xdelta'], check=True); print('patch', os.path.getsize(OUT + '.xdelta'))
if __name__ == '__main__': main()
