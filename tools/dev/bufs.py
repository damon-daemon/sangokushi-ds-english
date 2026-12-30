"""bufs.py : every strcpy / strcat / sprintf of the program and where it writes: stack buffers with the room behind them (to the end of the frame), fixed buffers with the room up to the next address the program uses"""
import struct,glob,os,re,sys,collections
from capstone import *
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
IM={'A9':(0x2000000,open('work/arm9.bin','rb').read())}
for p in sorted(glob.glob('work/ov/*.bin')): IM[os.path.basename(p)[:2]]=(int(p[-12:-4],16),open(p,'rb').read())
FN={0x2015d70:'cpy',0x2015e38:'cat'}
def add(a,n): FN[a]=n
for x in sys.argv[1:]: a,n=x.split('='); FN[int(a,16)]=n
def words():
    for k,(b,d) in IM.items(): yield k,b,d,struct.unpack(f'<{len(d)//4}I',d[:len(d)&~3])
allw=set()
for k,b,d,W in words(): allw|=set(W)
used=sorted(w for w in allw if 0x2179000<=w<0x2320000)
def st(k,a):
    for kk in (k,'A9'):
        b,d=IM[kk]
        if b<=a<b+len(d)-1:
            e=d.find(b'\0',a-b)
            try: return d[a-b:e].decode('cp932')
            except UnicodeDecodeError: return None
R=[]
for k,b,d,W in words():
    for i,w in enumerate(W):
        if w>>24!=0xeb: continue
        t=(b+4*i+8+(((w&0xffffff)^0x800000)-0x800000)*4)&0xffffffff
        if t not in FN: continue
        # function start: last push with lr
        s=i
        while s>0 and not (W[s]&0xffff4000==0xe92d4000): s-=1
        frame=0; val={}
        for j in range(s,i):
            q=W[j]
            for ins in md.disasm(struct.pack('<I',q),b+4*j):
                m,op=ins.mnemonic,[x.strip() for x in ins.op_str.split(',')]
                if m=='sub' and op[0]=='sp' and op[-1][0]=='#': frame+=int(op[-1][1:],0)
                elif m=='add' and op[1:2]==['sp'] and op[2][0]=='#': val[op[0]]=('sp',int(op[2][1:],0))
                elif m=='mov' and op[1] in val: val[op[0]]=val[op[1]]
                elif m=='mov' and op[1]=='sp': val[op[0]]=('sp',0)
                elif m=='ldr' and '[pc' in ins.op_str:
                    n=re.search(r'#(-?0x[0-9a-f]+|-?\d+)',ins.op_str); o=(4*j+8+int(n[1],0))//4 if n else j+2
                    val[op[0]]=('c',W[o]) if o<len(W) else None
                elif m=='bl':
                    for r in ('r0','r1','r2','r3','ip'): val.pop(r,None)
                elif op and op[0] in val and m[:2] not in('st','cm','b') and m not in ('strb','strh','str','cmp','tst'): val.pop(op[0],None)
        R.append((k,b+4*s,frame,b+4*i,FN[t],val.get('r0'),val.get('r1')))
if __name__=='__main__':
    by=collections.OrderedDict()
    for k,s,f,at,n,dst,src in R:
        if dst and dst[0]=='sp': key=(k,s,'sp+%#x'%dst[1],f-dst[1])
        elif dst: 
            nx=next((u for u in used if u>dst[1]),0); key=('fixed','%#x'%dst[1],'',nx-dst[1])
        else: key=(k,s,'?','?')
        by.setdefault(key,[]).append((at,n,(st(k,src[1]) if src and src[0]=='c' else None)))
    for key,v in by.items(): print(key[0],hex(key[1]) if isinstance(key[1],int) else key[1],key[2],'room',key[3],len(v),[(hex(a)[3:],n,s) for a,n,s in v][:9])
