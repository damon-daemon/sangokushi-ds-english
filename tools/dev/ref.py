"""ref.py ADDRESS... : words that hold an address (clean arm9 + overlays), the function around them and who calls it"""
import sys,struct,bisect
import ndspy.rom
r=ndspy.rom.NintendoDSRom.fromFile('sangokushi_ds.nds'); a9=r.loadArm9(); ov=r.loadArm9Overlays()
S=[('A9',a9.sections[0].ramAddress,bytes(a9.sections[0].data))]+[('ov%d'%k,o.ramAddress,bytes(o.data)) for k,o in ov.items()]
F={n:[b+i for i in range(0,len(d)&~3,4) if struct.unpack_from('<I',d,i)[0]&0xffff4000==0xe92d4000] for n,b,d in S}
def fn(n,a): i=bisect.bisect_right(F[n],a)-1; return F[n][i] if i>=0 else 0
def callers(t):
    for n,b,d in S:
        for i in range(0,len(d)&~3,4):
            v,=struct.unpack_from('<I',d,i)
            if v>>24&15 in(10,11) and v>>28!=15 and b+i+8+(((v&0xffffff)^0x800000)-0x800000)*4==t: yield n,b+i
for x in sys.argv[1:]:
    x=int(x,16)
    for n,b,d in S:
        for i in range(0,len(d)&~3,4):
            if struct.unpack_from('<I',d,i)[0]==x: print(f'{x:08x} word {n} {b+i:08x} in {fn(n,b+i):08x}')
    for n,a in callers(x): print(f'{x:08x} call {n} {a:08x} in {fn(n,a):08x}')
