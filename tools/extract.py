"""ROM -> work/arm9.bin, work/ov/NN_ADDRESS.bin (overlays), work/fs/PATH (files as they are; *_LZ.bin are LZ10, see lz10.py). extract.py"""
import hashlib, os
import ndspy.rom
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); SHA1 = '4773da504c27da58d821461efffa5663f98694a9'
raw = open(R + '/sangokushi_ds.nds', 'rb').read(); assert hashlib.sha1(raw).hexdigest() == SHA1, 'unexpected ROM'
r = ndspy.rom.NintendoDSRom(raw)
os.makedirs(f'{R}/work/ov', exist_ok=True)
open(R + '/work/arm9.bin', 'wb').write(bytes(r.arm9))
for i, o in r.loadArm9Overlays().items(): open(f'{R}/work/ov/{i:02d}_{o.ramAddress:08x}.bin', 'wb').write(bytes(o.data))
for i, f in enumerate(r.files):
    k = r.filenames.filenameOf(i)
    if k:
        p = f'{R}/work/fs/{k}'; os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'wb').write(bytes(f))
