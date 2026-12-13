#!/usr/bin/env python3
"""
Render a built map (from its tile pyramid) as one PNG, with a labelled grid in
full-resolution pixel coordinates, for choosing crops and spotting dead zones.

    python3 preview.py the-deadmines [--size 1000] [--grid 500] [--out FILE]
    python3 preview.py --sheet slug1 slug2 ... --out sheet.png   # several, small

Reads ../www/forever/maps.json and <out>/tiles/ (default $FOREVER_SITE/forever).
"""

import argparse
import json
import math
import os

from PIL import Image, ImageDraw

Image.MAX_IMAGE_PIXELS = None
# The web docroot: $FOREVER_SITE, or work/site when that's unset.
SITE_ROOT = os.environ.get('FOREVER_SITE') or os.path.join(os.path.dirname(os.path.abspath(__file__)), 'work', 'site')
OUT = os.path.join(SITE_ROOT, 'forever')
CHECKER = ((60, 20, 60), (40, 10, 40))   # transparent areas show as dark purple check


def render(page, size, out=OUT):
    """Return (image, scale): the map at the largest zoom that fits in size px."""
    w, h, mz = page['width'], page['height'], page['max_zoom']
    z = mz
    while z > 0 and max(w, h) / 2 ** (mz - z) > size:
        z -= 1
    s = 2 ** (mz - z)
    W, H = math.ceil(w / s), math.ceil(h / s)
    img = Image.new('RGBA', (W, H))
    # checkerboard so transparency is visible
    d = ImageDraw.Draw(img)
    for y in range(0, H, 16):
        for x in range(0, W, 16):
            d.rectangle((x, y, x + 15, y + 15), fill=CHECKER[(x // 16 + y // 16) % 2])
    base = os.path.join(out, 'tiles', page['tiles'], str(z))
    for ty in range(math.ceil(H / 256)):
        for tx in range(math.ceil(W / 256)):
            f = os.path.join(base, str(ty), f'{tx}.webp')
            if os.path.exists(f):
                t = Image.open(f).convert('RGBA')
                img.alpha_composite(t, (tx * 256, ty * 256))
    return img, s


def grid(img, s, step):
    d = ImageDraw.Draw(img)
    for gx in range(0, int(img.width * s) + 1, step):
        x = gx / s
        d.line((x, 0, x, img.height), fill=(255, 255, 0, 90))
        d.text((x + 2, 2), str(gx), fill=(255, 255, 0, 255))
    for gy in range(0, int(img.height * s) + 1, step):
        y = gy / s
        d.line((0, y, img.width, y), fill=(255, 255, 0, 90))
        d.text((2, y + 2), str(gy), fill=(255, 255, 0, 255))
    return img


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('slugs', nargs='+')
    ap.add_argument('--size', type=int, default=1000)
    ap.add_argument('--grid', type=int, default=0, help='grid step in full-res px (0: auto)')
    ap.add_argument('--sheet', action='store_true')
    ap.add_argument('--source', help='render work/flats/<this>.png instead (source pixel coords, before crop)')
    ap.add_argument('--out')
    a = ap.parse_args()

    pages = {p['slug']: p for p in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'www', 'forever', 'maps.json')))['pages']}
    if a.source:
        src = Image.open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'work', 'flats',
                                      a.source + '.png')).convert('RGBA')
        W, H = src.size
        s = max(1, math.ceil(max(W, H) / a.size))
        img = Image.new('RGBA', (math.ceil(W / s), math.ceil(H / s)))
        d = ImageDraw.Draw(img)
        for y in range(0, img.height, 16):
            for x in range(0, img.width, 16):
                d.rectangle((x, y, x + 15, y + 15), fill=CHECKER[(x // 16 + y // 16) % 2])
        img.alpha_composite(src.resize(img.size, Image.LANCZOS))
        grid(img, s, a.grid or max(100, int(round(max(W, H) / 10, -2))))
        out = a.out or f'/tmp/claude-1000/s/483254314789/scratchpad/shots/src_{a.source}.png'
        img.convert('RGB').save(out)
        print(out, W, 'x', H, 'scale 1/%d' % s)
        return
    if not a.sheet:
        p = pages[a.slugs[0]]
        img, s = render(p, a.size)
        step = a.grid or max(100, int(round(max(p['width'], p['height']) / 10, -2)))
        grid(img, s, step)
        out = a.out or f'/tmp/claude-1000/s/483254314789/scratchpad/shots/pv_{p["slug"]}.png'
        img.convert('RGB').save(out)
        print(out, p['width'], 'x', p['height'], 'scale 1/%d' % s)
        return

    cell = a.size
    cols = 4
    rows = math.ceil(len(a.slugs) / cols)
    sheet = Image.new('RGB', (cols * (cell + 10), rows * (cell + 30)), (255, 255, 255))
    d = ImageDraw.Draw(sheet)
    for i, slug in enumerate(a.slugs):
        p = pages[slug]
        img, s = render(p, cell * 2)
        if a.grid:
            grid(img, s, max(100, int(round(max(p['width'], p['height']) / 8, -2))))
        img.thumbnail((cell, cell))
        x, y = (i % cols) * (cell + 10), (i // cols) * (cell + 30)
        sheet.paste(img.convert('RGB'), (x, y + 20))
        d.text((x + 2, y + 4), f"{slug} {p['width']}x{p['height']}", fill=(0, 0, 0))
    out = a.out or '/tmp/claude-1000/s/483254314789/scratchpad/shots/sheet.png'
    sheet.save(out)
    print(out)


if __name__ == '__main__':
    main()
