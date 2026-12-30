"""usage: xdrive.py list | click X Y | key NAME | shot OUT.png [X Y W H] (physical px)"""
import os, sys, subprocess, time
from Xlib import display, X, XK
from Xlib.ext import xtest
d = display.Display(os.environ.get("XD", ":0"))   # XD=:1 etc.: gamescope's nested Xwayland
def walk(w, ox=0, oy=0, out=None):
    out = [] if out is None else out
    try:
        g = w.get_geometry(); a = w.get_attributes(); n = w.get_wm_name()
    except Exception: return out
    x, y = ox + g.x, oy + g.y
    if a.map_state == X.IsViewable and (n or g.width > 300): out.append((x, y, g.width, g.height, n, w.id))
    for c in w.query_tree().children: walk(c, x, y, out)
    return out
cmd = sys.argv[1]
if cmd == 'list':
    for r in walk(d.screen().root): print(*r)
elif cmd == 'click':
    x, y = int(sys.argv[2]), int(sys.argv[3])
    xtest.fake_input(d, X.MotionNotify, x=x, y=y); d.sync(); time.sleep(0.15)
    xtest.fake_input(d, X.ButtonPress, 1); d.sync(); time.sleep(0.08)
    xtest.fake_input(d, X.ButtonRelease, 1); d.sync()
elif cmd == 'drag':
    x, y, u, v = map(int, sys.argv[2:6])
    xtest.fake_input(d, X.MotionNotify, x=x, y=y); d.sync(); time.sleep(0.15)
    xtest.fake_input(d, X.ButtonPress, 1); d.sync(); time.sleep(0.25)
    for i in range(1, 21): xtest.fake_input(d, X.MotionNotify, x=x + (u - x) * i // 20, y=y + (v - y) * i // 20); d.sync(); time.sleep(0.03)
    time.sleep(0.25); xtest.fake_input(d, X.ButtonRelease, 1); d.sync()
elif cmd == 'rclick':
    x, y = int(sys.argv[2]), int(sys.argv[3])
    xtest.fake_input(d, X.MotionNotify, x=x, y=y); d.sync(); time.sleep(0.15)
    xtest.fake_input(d, X.ButtonPress, 3); d.sync(); time.sleep(0.08)
    xtest.fake_input(d, X.ButtonRelease, 3); d.sync()
elif cmd == 'key':                       # NAME or Shift+NAME
    ks = [d.keysym_to_keycode(XK.string_to_keysym({'Shift': 'Shift_L'}.get(n, n))) for n in sys.argv[2].split('+')]
    for k in ks: xtest.fake_input(d, X.KeyPress, k); d.sync(); time.sleep(0.05)
    time.sleep(0.12)
    for k in ks[::-1]: xtest.fake_input(d, X.KeyRelease, k); d.sync()
elif cmd == 'shot':
    out = sys.argv[2]
    subprocess.run(['grim', out + '.full.png'], check=True)
    if len(sys.argv) > 3:
        x, y, w, h = map(int, sys.argv[3:7])
        from PIL import Image
        Image.open(out + '.full.png').crop((x, y, x + w, y + h)).save(out)
    else:
        import shutil; shutil.move(out + '.full.png', out)
