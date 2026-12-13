#!/usr/bin/env python3
"""
Build a before/after review page for every listed map: the raw source (composed
image or terrain tiles) with the configured crop and erase boxes drawn on it,
next to the finished map as the viewer shows it, on its background colour.

    python3 review.py [slug ...] [--out $FOREVER_SITE/review]

Run it after tile.py. Without slugs it does every page in maps.json.
"""

import argparse
import glob
import html
import json
import math
import os
import re
import subprocess
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import preview   # noqa: E402
import tile      # noqa: E402

Image.MAX_IMAGE_PIXELS = None
HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.join(HERE, 'work')
# The web docroot: $FOREVER_SITE, or work/site when that's unset.
SITE_ROOT = os.environ.get('FOREVER_SITE') or os.path.join(os.path.dirname(os.path.abspath(__file__)), 'work', 'site')
SITE = os.path.join(SITE_ROOT, 'forever')
SIZE = 640


def checker(size):
    im = Image.new('RGB', size)
    d = ImageDraw.Draw(im)
    for y in range(0, size[1], 12):
        for x in range(0, size[0], 12):
            d.rectangle((x, y, x + 11, y + 11), fill=preview.CHECKER[(x // 12 + y // 12) % 2])
    return im


def before_flat(path):
    """Thumbnail of a big PNG via vips (Hyjal's source is 43599px square)."""
    w = int(subprocess.check_output(['vipsheader', '-f', 'width', path]))
    h = int(subprocess.check_output(['vipsheader', '-f', 'height', path]))
    tmp = os.path.join(WORK, 'review_thumb.png')
    subprocess.check_call(['vipsthumbnail', path, '--size', f'{SIZE}x{SIZE}', '-o', tmp])
    return Image.open(tmp).convert('RGBA'), (w, h)


def before_terrain(directory, cull):
    """All of a map's minimap tiles (placeholders included) over the area tile.py
    stitches, so source pixel coordinates match the config's."""
    kept, _ = tile.terrain_tiles(directory, cull)
    if not kept:
        return None, None
    xs = [x for x, _ in kept]
    ys = [y for _, y in kept]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    n = max(x1 - x0 + 1, y1 - y0 + 1)
    t = max(8, SIZE // n)
    im = Image.new('RGBA', ((x1 - x0 + 1) * t, (y1 - y0 + 1) * t))
    for f in glob.glob(os.path.join(WORK, 'pngs', directory, 'map_*.png')):
        m = re.search(r'map_(\d+)_(\d+)\.png$', f)
        x, y = int(m.group(1)), int(m.group(2))
        if x0 <= x <= x1 and y0 <= y <= y1:
            im.paste(Image.open(f).convert('RGBA').resize((t, t), Image.BOX), ((x - x0) * t, (y - y0) * t))
    full = ((x1 - x0 + 1) * tile.TERRAIN_PX, (y1 - y0 + 1) * tile.TERRAIN_PX)
    im.thumbnail((SIZE, SIZE))
    return im, full


def boxes(im, full, conf):
    """Draw the crop (yellow) and erase boxes (red) on a before image."""
    s = im.width / full[0]
    bg = checker(im.size)
    bg.paste(im, (0, 0), im)
    d = ImageDraw.Draw(bg)
    if 'crop' in conf:
        x0, y0, x1, y1 = conf['crop']
        d.rectangle((x0 * s, y0 * s, x1 * s, y1 * s), outline=(255, 220, 0), width=3)
    off = conf.get('crop', [0, 0])[:2]
    for e in conf.get('erase', []):
        # erase shapes are in source pixels when there's no crop, else after the crop
        if isinstance(e[0], (list, tuple)):      # polygon
            d.polygon([((x + off[0]) * s, (y + off[1]) * s) for x, y in e], outline=(255, 40, 40), width=3)
            continue
        x0, y0, x1, y1 = e
        x0, x1 = (x0 + off[0]) * s, (x1 + off[0]) * s
        y0, y1 = (y0 + off[1]) * s, (y1 + off[1]) * s
        d.rectangle((x0, y0, x1, y1), outline=(255, 40, 40), width=3)
    return bg


def after(page):
    img, _ = preview.render(page, SIZE * 2)
    bg = tuple(page.get('background') or (0, 0, 0))
    out = Image.new('RGB', img.size, bg)
    # preview.render puts a checkerboard under the tiles; redo it on the real colour
    raw = Image.new('RGBA', img.size)
    base = os.path.join(SITE, 'tiles', page['tiles'])
    z = page['max_zoom']
    while z > 0 and max(page['width'], page['height']) / 2 ** (page['max_zoom'] - z) > SIZE * 2:
        z -= 1
    for ty in range(math.ceil(img.height / 256)):
        for tx in range(math.ceil(img.width / 256)):
            f = os.path.join(base, str(z), str(ty), f'{tx}.webp')
            if os.path.exists(f):
                raw.alpha_composite(Image.open(f).convert('RGBA'), (tx * 256, ty * 256))
    out.paste(raw, (0, 0), raw)
    out.thumbnail((SIZE, SIZE))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('slugs', nargs='*')
    ap.add_argument('--out', default=os.path.join(SITE_ROOT, 'review'))
    a = ap.parse_args()

    config = json.load(open(os.path.join(HERE, 'config.json')))
    tile.DEFAULTS.update(config.get('defaults', {}))
    maps_by_id = {m['ID']: m for m in json.load(open(os.path.join(WORK, 'maps.json')))}
    index = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'www', 'forever')
    pages = json.load(open(os.path.join(index, 'maps.json')))['pages']
    tilesets = json.load(open(os.path.join(index, 'tilesets.json')))
    os.makedirs(os.path.join(a.out, 'img'), exist_ok=True)

    cards = []
    for n, p in enumerate(pages, 1):
        slug = p['slug']
        conf = config['maps'].get(str(p.get('map')), {})
        ts = tilesets.get(p['tiles'], {})
        do = not a.slugs or slug in a.slugs
        if do:
            if p.get('map') is None:            # a composite: no single source
                b = None
            else:
                m = maps_by_id[p['map']]
                flat = os.path.join(WORK, 'flats', m['Directory'] + '.png')
                if ts.get('source') == 'flat' and os.path.exists(flat):
                    im, full = before_flat(flat)
                else:
                    im, full = before_terrain(m['Directory'], set(conf.get('cull', [])))
                b = boxes(im, full, conf) if im else None
            if b:
                b.save(os.path.join(a.out, 'img', f'{slug}_before.webp'), quality=82)
            after(p).save(os.path.join(a.out, 'img', f'{slug}_after.webp'), quality=82)
            print(slug)

        bg = p.get('background') or [0, 0, 0]
        notes = [conf['note']] if conf.get('note') else []
        if 'compose' in conf:
            notes.append('compose: ' + json.dumps(conf['compose']))
        src = ts.get('source', '?')
        size = f"{ts.get('width')}×{ts.get('height')}"
        when = ts.get('built', 'before timestamps were recorded')
        has_before = os.path.exists(os.path.join(a.out, 'img', f'{slug}_before.webp'))
        cards.append(f'''
<section id="{slug}">
  <h2><span class="n">{n}</span> {html.escape(p['label'])} <a href="/forever/{slug}">open map</a></h2>
  <p class="meta when">Updated {html.escape(when)}</p>
  <p class="meta">{html.escape(p['group'])} · map {p.get('map', p['tiles'])} · {src} · final {size} px ·
     background <span class="sw" style="background:rgb({','.join(map(str, bg))})"></span> rgb({', '.join(map(str, bg))})</p>
  {''.join(f'<p class="note">{html.escape(t)}</p>' for t in notes)}
  <div class="pair">
    <figure><figcaption>Before{' (yellow: crop, red: erased)' if has_before else ''}</figcaption>
      {f'<img src="img/{slug}_before.webp" loading="lazy">' if has_before else '<div class="none">composite of several maps</div>'}</figure>
    <figure><figcaption>After</figcaption><img src="img/{slug}_after.webp" loading="lazy"></figure>
  </div>
</section>''')

    page = f'''<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Map review · World of MapCraft Forever</title>
<meta name="robots" content="noindex">
<style>
  body {{ margin: 0; background: #0d0f12; color: #e6e1d6; font: 14px/1.5 system-ui, sans-serif; }}
  header {{ padding: 20px 28px 4px; }}
  h1 {{ margin: 0; font: 600 26px Georgia, serif; }}
  header p {{ color: #8d8a83; margin: 4px 0 0; }}
  nav {{ padding: 8px 28px 16px; columns: 4 220px; font-size: 13px; }}
  nav a {{ color: #d9b45a; text-decoration: none; display: block; }}
  section {{ padding: 18px 28px 26px; border-top: 1px solid #262a31; }}
  h2 {{ margin: 0; font: 600 19px Georgia, serif; }}
  h2 .n {{ color: #8d8a83; font: 13px system-ui; margin-right: 4px; }}
  h2 a {{ font: 13px system-ui; color: #d9b45a; margin-left: 10px; }}
  .meta {{ color: #8d8a83; margin: 2px 0; }}
  .when {{ color: #d9b45a; }}
  .note {{ margin: 2px 0; color: #cfc8b8; }}
  .sw {{ display: inline-block; width: 12px; height: 12px; border: 1px solid #555; vertical-align: -2px; }}
  .pair {{ display: flex; gap: 20px; flex-wrap: wrap; margin-top: 10px; align-items: flex-start; }}
  figure {{ margin: 0; }}
  figcaption {{ color: #8d8a83; font-size: 12px; margin-bottom: 4px; }}
  img {{ display: block; max-width: min(640px, 92vw); border: 1px solid #262a31; }}
  .none {{ width: 300px; padding: 40px 0; text-align: center; color: #8d8a83; border: 1px dashed #333; }}
</style></head><body>
<header><h1>Map review</h1>
<p>Each map's raw source next to the finished map. Purple checks mark transparency in the source.
Reply with the map number and what to change.</p></header>
<nav>{''.join(f'<a href="#{p["slug"]}">{i}. {html.escape(p["label"])}</a>' for i, p in enumerate(pages, 1))}</nav>
{''.join(cards)}
</body></html>'''
    open(os.path.join(a.out, 'index.html'), 'w').write(page)
    print(os.path.join(a.out, 'index.html'))


if __name__ == '__main__':
    main()
