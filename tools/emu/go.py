"""go.py OUTPREFIX STEP... : drive the headless session quickly. STEP = X,Y (tap), X,Y,MAX (tap, wait at most MAX s; 0 = quick tap for typing), =NAME (screenshot OUTPREFIX_NAME.png), wN (wait N s), kKEY (DS button, e.g. kStart = skip a scene), SAVEn / LOADn (savestate slot 1-8, file t.mln beside the ROM; same build only), X1,Y1>X2,Y2 (drag)
After each tap: wait until two shots 0.25 s apart are equal (at least 0.5 s, at most MAX, default 1.2: many backgrounds never stand still)."""
import os, subprocess, sys, time
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); H = R + '/tools/emu/'
env = dict(x.split('=', 1) for x in open(R + '/work/emu' + os.environ.get('EMU', '') + '/env').read().split()); T = f'{sys.argv[1]}_tmp.png'
def grab(o): subprocess.run(['grim', o], env={**os.environ, 'WAYLAND_DISPLAY': env['W']}, check=True, timeout=10); return open(o, 'rb').read()
def settle(m):
    t = time.time(); time.sleep(0.4); a = grab(T)
    while time.time() - t < m:
        time.sleep(0.25); b = grab(T)
        if a == b: return
        a = b
for s in sys.argv[2:]:
    if s[0] == '=': grab(f'{sys.argv[1]}_{s[1:]}.png')
    elif s[0] == 'w': time.sleep(float(s[1:]))
    elif s[0] == 'k': subprocess.run([sys.executable, H + 'xdrive.py', 'key', {'Start': 'Return', 'Select': 'BackSpace', 'A': 'x', 'B': 'z', 'X': 's', 'Y': 'a', 'L': 'q', 'R': 'w'}.get(s[1:], s[1:])], env={**os.environ, 'XD': env['D']}, check=True)
    elif s[:4] in ('SAVE', 'LOAD'): subprocess.run([sys.executable, H + 'xdrive.py', 'key', ('Shift+F' if s[0] == 'S' else 'F') + s[4:]], env={**os.environ, 'XD': env['D']}, check=True); time.sleep(0.5)
    elif '>' in s: subprocess.run([H + 'drag.sh', *s.replace('>', ',').split(','), '0.3'], check=True)
    else:
        x, y, *m = s.split(','); subprocess.run([H + 'tap.sh', x, y, '0'], check=True)
        if m and float(m[0]) == 0: time.sleep(0.15)      # quick tap (typing)
        else: settle(float(m[0]) if m else 1.2)
if os.path.exists(T): os.remove(T)
