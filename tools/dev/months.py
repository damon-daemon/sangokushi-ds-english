"""plays months until the season sign is on the screen, then SAVE4. Tells the state by looking: tabs visible = map -> B; white box with buttons = dialog -> A; else wait / A"""
import os, subprocess, sys, time
from PIL import Image
P='work/s/mo'+os.environ.get('EMU','1'); go=lambda *a: subprocess.run([sys.executable,'tools/emu/go.py',P,*a],check=True)
def shot():
    go('=x'); return Image.open(P+'_x.png').convert('RGB').crop((106,18,694,900)).resize((256,384),Image.BOX)
t=time.time(); last=''; k=0
while time.time()-t<float(sys.argv[1]):
    m=shot(); px=m.getpixel
    tabs=sum(1 for y in range(200,380,4) if px((212,y))[0]>90 and px((212,y))[0]>px((212,y))[2]+30)
    # season sign: many near-white pixels in the middle without the notice box
    white=sum(1 for x in range(116,140) for y in range(276,304) if min(px((x,y)))>215); box=min(px((60,262)))>150
    st='sign' if white>int(sys.argv[2]) and not box else 'map' if tabs>12 else 'other'
    if st!=last: print(round(time.time()-t,1),st,tabs,white,box); last=st
    if st=='sign': k+=1; m.save(f'{P}_c{k%12}.png'); continue
    if st=='map': go('kB','w0.6','kA','w0.5')
    elif box: go('kA')
