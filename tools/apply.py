"""apply.py FILE NAME : checks a translator's file and adds it to tl/ (NAME = name of the chunk: bio.. -> tl/bio.txt, g.. -> tl/glyphtext/NAME.txt, others -> tl/progstr/NAME.txt). Nothing is written while an error remains."""
import os, subprocess, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); src, name = sys.argv[1:3]
if name[:3] == 'bio': q, tool = R + '/tl/bio.txt', 'bio.py'
elif name[0] == 'g': q, tool = f'{R}/tl/glyphtext/{name}.txt', 'glyphtext.py'
else: q, tool = f'{R}/tl/progstr/{name}.txt', 'progstr.py'
import fcntl
with open(R + '/work/apply.lock', 'w') as lock:                     # two translators at a time
    fcntl.flock(lock, fcntl.LOCK_EX); os.makedirs(os.path.dirname(q), exist_ok=True); old = open(q, encoding='utf8').read() if os.path.exists(q) else ''
    new = [l for l in open(src, encoding='utf8').read().split('\n') if l.strip()]; bad = [l[:40] for l in new if '\t' not in l]
    if bad: print('no TAB in:', bad); sys.exit(1)
    ks = {l.split('\t')[0] for l in new}; open(q, 'w', encoding='utf8').write('\n'.join([l for l in old.split('\n') if l and l.split('\t')[0] not in ks] + new) + '\n')
    p = subprocess.run([sys.executable, R + '/tools/' + tool, 'check'], capture_output=True, text=True); print((p.stdout + p.stderr)[-4000:].strip())
    if p.returncode: open(q, 'w', encoding='utf8').write(old); print('NOTHING WRITTEN: fix and apply again'); sys.exit(1)
    if os.path.exists(f'{R}/notes/chunks/{name}.txt'):
        have = {l.split('\t')[0] for l in open(q, encoding='utf8')}; todo = [l.split('\t')[0] for l in open(f'{R}/notes/chunks/{name}.txt', encoding='utf8') if '\t' in l and l[0] != 'N']; left = [k for k in todo if k not in have]
        print(f'{name}: {len(todo) - len(left)} of {len(todo)} records done', ('next: ' + left[0]) if left else '= complete')
