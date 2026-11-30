#!/usr/bin/env python3
"""Download Poly Haven CC0 textures (col/nor/rough 1k jpg) and one HDRI into <project>/tex.
usage: python3 fetch_textures.py <project_dir> [asset ...]"""
import json, os, sys, urllib.request
DEFAULT = ['laminate_floor_02', 'coated_pine', 'leather_white', 'plastered_wall_04', 'poly_wool_herringbone', 'oak_veneer_01']
HDRI = 'green_point_park'
UA = {'User-Agent': 'interior-render-loop/1.0'}


def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read()


proj = sys.argv[1] if len(sys.argv) > 1 else '.'
assets = sys.argv[2:] or DEFAULT
out = os.path.join(proj, 'tex'); os.makedirs(out, exist_ok=True)
for a in assets:
    files = json.loads(get(f'https://api.polyhaven.com/files/{a}'))
    for key, suf in [('Diffuse', 'col'), ('nor_gl', 'nor'), ('Rough', 'rough')]:
        dst = f'{out}/{a}_{suf}.jpg'
        if os.path.exists(dst):
            continue
        url = files[key]['1k']['jpg']['url']
        open(dst, 'wb').write(get(url)); print('ok', dst)
hd = f'{out}/{HDRI}_2k.hdr'
if not os.path.exists(hd):
    files = json.loads(get(f'https://api.polyhaven.com/files/{HDRI}'))
    open(hd, 'wb').write(get(files['hdri']['2k']['hdr']['url'])); print('ok', hd)
