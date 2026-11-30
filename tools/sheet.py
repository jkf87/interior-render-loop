#!/usr/bin/env python3
"""Contact sheet for review: python3 sheet.py out.jpg img1 img2 ... (3 per row, 620px thumbs)"""
import sys
from PIL import Image
out, paths = sys.argv[1], sys.argv[2:]
ims = []
for p in paths:
    im = Image.open(p).convert('RGB'); im.thumbnail((620, 620)); ims.append(im)
rows = [ims[i:i + 3] for i in range(0, len(ims), 3)]
H = sum(max(i.height for i in r) + 10 for r in rows)
s = Image.new('RGB', (1890, H), 'white'); y = 0
for r in rows:
    x = 0
    for im in r:
        s.paste(im, (x, y)); x += im.width + 10
    y += max(i.height for i in r) + 10
s.save(out, quality=78); print(out)
