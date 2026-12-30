"""Fonts for the pictures, found by file name (distributions put them in different folders). fonts/ in the project folder is searched first."""
import functools, os
DIRS = [os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'fonts'), '/usr/share/fonts', '/usr/local/share/fonts',
        os.path.expanduser('~/.local/share/fonts'), os.path.expanduser('~/.fonts'), '/Library/Fonts', os.path.expanduser('~/Library/Fonts'), 'C:/Windows/Fonts']
@functools.cache
def find(name):
    for d in DIRS:
        for p, sub, fs in os.walk(d):
            sub.sort()
            if name in fs: return os.path.join(p, name)
    raise SystemExit(f'font {name} not found: install it or put it into fonts/ (see README.md, "Building from source")')
