"""sheet.py OUT.png IN.png... : crop both DS screens of 800x900 shots and tile them, 6 per row"""
import sys
from PIL import Image
a = [Image.open(f).convert('RGB').crop((106, 18, 694, 900)).resize((256, 384), Image.BOX) for f in sys.argv[2:]]
s = Image.new('RGB', (min(6, len(a)) * 260, (len(a) + 5) // 6 * 388))
for i, x in enumerate(a): s.paste(x, (i % 6 * 260, i // 6 * 388))
s.save(sys.argv[1])
