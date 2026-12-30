"""ram.py STATE.mlN : heap room left, from a melonDS savestate (main RAM is stored uncompressed). Counts the never-written (zero) stretches of the heap arena."""
import re, sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import patch
d = open(sys.argv[1], 'rb').read(); a = open('work/arm9.bin', 'rb').read()
i = d.find(a[0x1000:0x1100]); assert i > 0, 'main RAM not found'; ram = d[i - 0x1000:i - 0x1000 + 0x400000]
lo = int.from_bytes(ram[patch.ARENA - patch.B:][:4], 'little') - patch.B; h = ram[lo:0x3e0000]
runs = sorted(((len(m[0]), m.start() + lo) for m in re.finditer(rb'\0{4096,}', h)), reverse=True)
print(f'arena {lo:x}-3e0000 = {len(h)} bytes, zero stretches of 4 KB or more: {sum(r[0] for r in runs)}; largest', [(n, hex(x + patch.B)) for n, x in runs[:5]])
