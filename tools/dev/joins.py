"""joins.py : runs the parts of the program that join sentences (built ROM, unicorn) and prints what comes out; checks the length against the buffer"""
import struct,sys
import ndspy.rom
from unicorn import *; from unicorn.arm_const import *
rom=ndspy.rom.NintendoDSRom.fromFile('build/sangokushi_ds_en.nds'); A=rom.loadArm9()
sys.path.insert(0,'tools')
from progstr import widths,width
W=widths(); BAD=[]
STR={0x2015d70,0x2015e38,0x202dac0}; NAME=0x021dd7ec; N1='曹操'; N2='張飛'
def run(start,stop,regs={},mem={},ret={},buf=0x021dd814,sp0=None,name=N1,item='赤兎馬',city='洛陽'):
    u=Uc(UC_ARCH_ARM,UC_MODE_ARM); u.mem_map(0x2000000,0x800000); u.mem_map(0x3000000,0x10000)
    for s in A.sections:
        if 0x2000000<=s.ramAddress<0x2800000: u.mem_write(s.ramAddress,bytes(s.data))
    P={'name':0x3001000,'item':0x3001100,'city':0x3001200}
    for k,v in (('name',name),('item',item),('city',city)): u.mem_write(P[k],v.encode('cp932')+b'\0')
    u.mem_write(NAME,name.encode('cp932')+b'\0')
    for a,v in mem.items(): u.mem_write(a,v)
    R={0x2028640:P['name'],0x2027a94:P['item'],0x202e084:P['city'],**ret}
    sp=0x3008000; u.reg_write(UC_ARM_REG_SP,sp)
    for r,v in regs.items(): u.reg_write(getattr(sys.modules[__name__],'UC_ARM_REG_'+r.upper()),v)
    out=[]
    def hook(u,a,size,_):
        if a==stop: u.emu_stop(); return
        w,=struct.unpack('<I',u.mem_read(a,4))
        if w>>24==0xeb:
            t=a+8+(((w&0xffffff)^0x800000)-0x800000)*4
            if t in STR or t==0x202bca4: return
            v=R.get(t,0); u.reg_write(UC_ARM_REG_R0,v.pop(0) if isinstance(v,list) else v); u.reg_write(UC_ARM_REG_PC,a+4)
    u.hook_add(UC_HOOK_CODE,hook); u.emu_start(start,0,count=20000)
    b=sp+sp0 if sp0 is not None else struct.unpack('<I',u.mem_read(buf,4))[0]
    s=bytes(u.mem_read(b,300)); return s[:s.index(b'\0')]
def show(title,room,*a,**k):
    s=run(*a,**k)
    if room==256 and 0x204f850<=a[0]<0x2050718:      # sages: box beside the portrait, 152 px x 3 (right edge 233, left by the question before), with the widest names
        t=s.decode('cp932').replace(N1,'Zhang Mancheng').replace('赤兎馬','Shadow Runner' if 'steed' in title or 'type 2' in title else 'Nine Bestowments').replace('洛陽','Shangyong').split('\n'); m=max(width(l,W) for l in t)
        if m>152 or len(t)>3: print('WIDE',m,len(t),'lines',' / '.join(t)); BAD.append(title)
    print(('ok  ' if len(s)<room else 'LONG'),f'{len(s):3}/{room}',title+':',s.decode('cp932').replace('\n',' / ').replace(N1,'Cao Cao').replace('赤兎馬','Red Hare').replace('洛陽','Luoyang')); return len(s)<room
if __name__=='__main__':
    L=0x204fabc; ok=True          # the literals that hold the address of the moved buffers
    def lit(a):                   # address of the literal used by the instruction at a
        w,=struct.unpack('<I',A.sections[0].data[a-0x2000000:a-0x2000000+4]); return a+8+(w&0xfff)
    B=lit(0x204f9dc); G=lit(0x206e124); T=[]
    T+=[('steed',256,0x204f9dc,0x204fa88),('spy after you',256,0x204f94c,0x204fa88),('has item',256,0x204fa48,0x204fa88),('dipper',256,0x204fb8c,0x204fba0)]
    for t in T: ok&=show(*t,buf=B,regs={'r4':0x3002000})
    for i in (0,1):
        ok&=show(f'doom a{i}',256,0x204fe68,0x204fec0,buf=B,regs={'r5':i}); ok&=show(f'doom b{i}',256,0x204fe80,0x204fec0,buf=B,regs={'r5':i})
        ok&=show(f'trust {i}',256,0x204ff7c,0x204ff98,buf=B,regs={'r5':i,'r4':0x3002000}); ok&=show(f'seal place {i}',256,0x20502f0,0x2050328,buf=B,ret={0x20275cc:i})
        for ty in (0,1,2): ok&=show(f'item type {ty} {i}',256,0x2050548,0x20506d0,buf=B,regs={'r4':i,'r5':0x3002000},ret={0x20279f4:ty})
    for i in (0,1,2): ok&=show(f'throne {i}',256,0x204fd70,0x204fd90,buf=B,ret={0x20275cc:i})
    ok&=show('grudge',256,0x205007c,0x20500bc,buf=B); ok&=show('officer in city',256,0x20501a4,0x20501e0,buf=B); ok&=show('officer in your land',256,0x20501e4,0x2050208,buf=B); ok&=show('has the seal',256,0x2050284,0x2050298,buf=B); ok&=show('affairs',256,0x205043c,0x2050460,buf=B)
    ok&=show('surrender',34,0x20617bc,0x20617ec,sp0=2)
    for p in (1,2,3,4,5): ok&=show(f'appoint {p}',16,0x205cb18,0x205cb58,sp0=0x34,regs={'r4':p})
    for win in (0,1):
        ok&=show(f'battle result {win}',256,0x206e0f4,0x206e228,buf=G,regs={'r4':win,'r6':0x2122bac},mem={struct.unpack('<I',A.sections[0].data[lit(0x206e14c)-0x2000000:][:4])[0]:struct.pack('<I',1)},ret={0x2024b30:12})
    for c in range(10):
        for r4 in (0,1): ok&=show(f'battle end {c} {r4}',76,0x20ad984,0x20adad8,sp0=0,regs={'r4':r4,'r5':0x3002000},mem={0x21dbe97:bytes([c]),0x22124f0:struct.pack('<I',0x3002000)},ret={0x20278f8:0x3001200})
    ok&=show('wandered',76,0x20adc58,0x20adcac,sp0=0)
    ok&=show('dropped',40,0x20bce38,0x20bceb0,sp0=0,mem={0x3008034:b'\1\0\0\0\1\0\0\0\1\0'})
    P=0x3001000; tab=lambda t,i: struct.unpack('<I',A.sections[0].data[t-0x2000000+4*i:][:4])[0]
    ok&=show('hired',256,0x205a6d0,0x205a740,buf=B,regs={'r8':1,'r7':0,'r6':0,'r4':0x3002000}); ok&=show('not hired',256,0x205a6d0,0x205a70c,buf=B,regs={'r8':0,'r4':0x3002000})
    ok&=show('not hired, end',256,0x205a7e8,0x205a7f4,buf=B)
    ok&=show('traitor',256,0x2053be8,0x2053c14,buf=B,regs={'r4':0x3002000}); ok&=show('Sun Ce',256,0x2052c64,0x2052c80,buf=B); ok&=show('old master',256,0x20536e0,0x20536fc,buf=B)
    ok&=show('appoint: nobody',256,0x205c7ec,0x205c80c,buf=B,regs={'r0':tab(next(lit(x) for x in range(0x205c984,0x205c970,-4) if A.sections[0].data[x-0x2000000+2:x-0x2000000+4]==b'\x9f\xe5'),0)})
    ok&=not BAD; print('all fit' if ok else 'TOO LONG'); sys.exit(not ok)
