"""ctx.py ADDR... : code around every use of a string: other strings near by (original + English), in address order"""
import sys,re,struct,glob
o=open('work/arm9.bin','rb').read(); B=0x2000000
en={}
for f in glob.glob('tl/progstr/*.txt'):
    for l in open(f,encoding='utf8'):
        m=re.match(r'A9:([0-9a-f]{8})(?:\+\S+)?\t(.*)',l)
        if m: en[int(m[1],16)]=m[2]
def st(a):
    if not 0x20f7000<=a<0x2180000: return None
    e=o.find(b'\0',a-B)
    try: s=o[a-B:e].decode('cp932')
    except UnicodeDecodeError: return None
    return s if 0<len(s)<90 else None
for a in sys.argv[1:]:
    a=int(a,16); k=struct.pack('<I',a); i=-1
    while (i:=o.find(k,i+1))>=0:
        if i%4: continue
        # who loads it
        use=[p for p in range(max(0,i-0x1000),i,4) if struct.unpack_from('<I',o,p)[0]&0x0fff0000==0x059f0000 and p+8+(struct.unpack_from('<I',o,p)[0]&0xfff)==i]
        for u in use:
            print(f'=== {a:08x} used at {B+u:08x}')
            for p in range(u-0x70,u+0x74,4):
                w=struct.unpack_from('<I',o,p)[0]
                if w&0x0fff0000==0x059f0000:
                    q=p+8+(w&0xfff); v=struct.unpack_from('<I',o,q)[0]; s=st(v)
                    print(f'  {B+p:08x} {">>" if p==u else "  "} {v:08x}',repr(s) if s else '', '->',en.get(v,'')if s else '')
                elif w>>24==0xeb: print(f'  {B+p:08x}    bl {B+p+8+(((w&0xffffff)^0x800000)-0x800000)*4:07x}')
                elif w>>24 in (0x0a,0x1a,0xea): print(f'  {B+p:08x}    b{ {0x0a:"eq",0x1a:"ne",0xea:""}[w>>24]} {B+p+8+(((w&0xffffff)^0x800000)-0x800000)*4:07x}')
