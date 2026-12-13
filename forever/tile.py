#!/usr/bin/env python3
"""
Step 3: turn maps into slippy-map tile pyramids, and write the viewer's maps.json.

    python3 tile.py                        # every map, plus composites from config.json
    python3 tile.py Azeroth 36 world       # just these (Directory, ID or composite key)

A map's source is either:
  - terrain: its minimap tiles, work/pngs/<Directory>/map_XX_YY.png, stitched on a
    grid (placeholder tiles culled, gaps transparent);
  - flat: work/flats/<Directory>.png from compose.py (WMOs over terrain), used when it
    exists unless config.json says source: terrain;
  - composite (config.json "composites"): several maps' terrain grids joined, with
    gaps filled with a background colour.

Each is cut into a {z}/{y}/{x}.webp pyramid of 256px tiles with libvips, in
<out>/tiles/<key>/. Settings (hide, names, culls) come from config.json.
"""

import argparse
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

from PIL import Image, ImageChops, ImageDraw, ImageFilter

Image.MAX_IMAGE_PIXELS = None   # we only open images we made, and continents are big

HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.join(HERE, 'work')
# The web docroot: $FOREVER_SITE, or work/site when that's unset.
SITE_ROOT = os.environ.get('FOREVER_SITE') or os.path.join(os.path.dirname(os.path.abspath(__file__)), 'work', 'site')
DEFAULT_OUT = os.path.join(SITE_ROOT, 'forever')
# maps.json (the viewer's page list) and tilesets.json (what's been built) live in git,
# beside the viewer; the tiles themselves are served from S3 (see upload.py).
INDEX_DIR = os.path.join(HERE, '..', 'www', 'forever')
TERRAIN_PX = 512

INSTANCE_TYPES = {0: 'world', 1: 'dungeon', 2: 'raid', 3: 'battleground', 4: 'arena', 5: 'scenario'}


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(f"{' '.join(cmd[:3])}...: {r.stderr.strip()[:500]}")
    return r.stdout


FLAT_SHARE = 0.97  # cull a tile when this share of its pixels...
FLAT_NEAR = 8      # ...are within this many levels of its most common colour


def is_flat(path):
    """Near-uniform tiles are placeholders (grey for empty terrain, black void or
    open ocean), often with a sliver of a neighbouring texture along one edge. The
    old pipeline culled them by hand with cull_tiles()."""
    with Image.open(path) as im:
        im = im.convert('RGB')
        colors = im.getcolors(im.width * im.height)
    mode = max(colors)[1]
    near = sum(n for n, c in colors if max(abs(a - b) for a, b in zip(c, mode)) <= FLAT_NEAR)
    return near >= FLAT_SHARE * sum(n for n, _ in colors)


def terrain_tiles(directory, cull=()):
    """{(x, y): path} for a map's minimap tiles, placeholders and culls removed."""
    tiles = {}
    for f in glob.glob(os.path.join(WORK, 'pngs', directory, 'map_*.png')):
        mm = re.search(r'map_(\d+)_(\d+)\.png$', f)
        key = (int(mm.group(1)), int(mm.group(2)))
        if f'{key[0]:02d}_{key[1]:02d}' in cull:
            continue
        tiles[key] = f
    culled = [k for k, f in tiles.items() if is_flat(f)]
    for k in culled:
        del tiles[k]
    return tiles, len(culled)


def stitch(tiles, tmpdir, tmpname, background=None):
    """Join {(x, y): path} into one vips image. Gaps are transparent, or the
    background colour [r, g, b] if given. Returns (path, info)."""
    xs = [x for x, _ in tiles]
    ys = [y for _, y in tiles]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    w, h = x1 - x0 + 1, y1 - y0 + 1
    size = TERRAIN_PX

    blank = os.path.join(tmpdir, f'{tmpname}_blank.v')
    if background:
        r, g, b = background
        run(['vips', 'black', os.path.join(tmpdir, f'{tmpname}_b0.v'), str(size), str(size), '--bands', '4'])
        run(['vips', 'linear', os.path.join(tmpdir, f'{tmpname}_b0.v'), blank, '1 1 1 1', f'{r} {g} {b} 255',
             '--uchar'])
    else:
        run(['vips', 'black', blank, str(size), str(size), '--bands', '4'])

    # Convert each tile to RGBA so gaps and tiles join cleanly; join each row,
    # then the rows (one big arrayjoin overflows the command line on continents).
    rows = []
    for y in range(y0, y1 + 1):
        names = []
        for x in range(x0, x1 + 1):
            f = tiles.get((x, y))
            if f:
                v = os.path.join(tmpdir, f'{tmpname}_{x}_{y}.v')
                run(['vips', 'bandjoin_const', f, v, '255'])
                names.append(v)
            else:
                names.append(blank)
        row = os.path.join(tmpdir, f'{tmpname}_row{y}.v')
        run(['vips', 'arrayjoin', ' '.join(names), row, '--across', str(w)])
        rows.append(row)

    joined = os.path.join(tmpdir, f'{tmpname}.v')
    run(['vips', 'arrayjoin', ' '.join(rows), joined, '--across', '1'])
    return joined, {'width': w * size, 'height': h * size, 'grid': [x0, y0, x1, y1],
                    'tile_count': len(tiles)}


def pyramid(src, out, key, quality, background=None):
    dest = os.path.join(out, 'tiles', key)
    if os.path.exists(dest):
        shutil.rmtree(dest)
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    bg = ' '.join(str(v) for v in background) + ' 255' if background else '0 0 0 0'
    # google layout: dest/{z}/{y}/{x}.webp, padded to a power-of-two square
    run(['vips', 'dzsave', src, dest, '--layout', 'google', '--tile-size', '256',
         '--overlap', '0', '--suffix', f'.webp[Q={quality}]', '--background', bg,
         '--skip-blanks', '0'])
    # dzsave drops a vips-properties.xml beside the output folder; we don't need it
    props = os.path.join(out, 'tiles', 'vips-properties.xml')
    if os.path.exists(props):
        os.remove(props)
    return max(int(d) for d in os.listdir(dest) if d.isdigit())


def cleanup(tmpdir, tmpname):
    for f in glob.glob(os.path.join(tmpdir, f'{tmpname}[._]*')):
        os.remove(f)


DEFAULT_BG = [0, 0, 0]
# applied to every map unless its config says otherwise (set in main from config.json "defaults")
DEFAULTS = {}
MAPS_BY_ID = {}   # set in main


def key_out(im, color, tolerance=6, radius=12):
    """Make large areas of (nearly) one colour transparent: placeholder fills.
    A pixel goes only if it's near the colour AND close to a big solid patch of
    it, so the odd matching pixel inside real artwork survives."""
    rgb = im.convert('RGB')
    diff = ImageChops.difference(rgb, Image.new('RGB', rgb.size, tuple(color)))
    r, g, b = diff.split()
    near = ImageChops.lighter(ImageChops.lighter(r, g), b).point(lambda v: 255 if v <= tolerance else 0)
    core = near.filter(ImageFilter.BoxBlur(radius)).point(lambda v: 255 if v >= 240 else 0)
    grown = core.filter(ImageFilter.BoxBlur(radius)).point(lambda v: 255 if v > 0 else 0)
    gone = ImageChops.multiply(near, grown)
    alpha = ImageChops.subtract(im.getchannel('A'), gone)
    im.putalpha(alpha)
    return im


def despeckle(im, min_area, k=8):
    """Drop isolated bits of content smaller than min_area pixels (stray placeholder
    specks around a map). Works on a 1/k-scale mask, so it's quick on big maps."""
    a = im.getchannel('A').point(lambda v: 255 if v > 16 else 0)
    w, h = max(1, a.width // k), max(1, a.height // k)
    small = a.resize((w, h), Image.BOX)
    px = small.load()
    seen = bytearray(w * h)
    kill = Image.new('L', (w, h), 0)
    kp = kill.load()
    limit = min_area / (k * k)
    for y0 in range(h):
        for x0 in range(w):
            if seen[y0 * w + x0] or not px[x0, y0]:
                continue
            comp, stack = [], [(x0, y0)]
            seen[y0 * w + x0] = 1
            while stack:
                x, y = stack.pop()
                comp.append((x, y))
                for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                    if 0 <= nx < w and 0 <= ny < h and not seen[ny * w + nx] and px[nx, ny]:
                        seen[ny * w + nx] = 1
                        stack.append((nx, ny))
            if len(comp) < limit:
                for x, y in comp:
                    kp[x, y] = 255
    if kill.getbbox():
        mask = kill.resize(im.size, Image.NEAREST)
        im.putalpha(ImageChops.subtract(im.getchannel('A'), mask))
    return im


def process(src, conf, tmpdir, tmpname):
    """Clean up a map image before tiling, using its config:
      crop:  [x0, y0, x1, y1] in source pixels, done first (with vips, so huge
             sources are fine)
      key:   [{"color": [r,g,b], "tolerance": 6, "radius": 12}, ...] make big
             patches of these colours transparent (placeholder fills)
      erase: [[x0, y0, x1, y1], ...] after the crop: dead zones to blank out; an
             entry can also be a polygon [[x, y], [x, y], ...]
      despeckle: drop isolated bits smaller than this many pixels (after erase)
      trim:  padding in px to leave around the content after all that; false to
             keep the full size
    Returns (path to tile, offset of the result's corner in source pixels)."""
    if 'crop' in conf:
        x0, y0, x1, y1 = conf['crop']
        cropped = os.path.join(tmpdir, f'{tmpname}_crop.v')
        run(['vips', 'extract_area', src, cropped, str(x0), str(y0), str(x1 - x0), str(y1 - y0)])
        src, off = cropped, [x0, y0]
    else:
        off = [0, 0]
    keys = conf.get('key', [])
    erase = conf.get('erase', [])
    trim = conf.get('trim', False)
    if not keys and not erase and trim is False and not conf.get('despeckle'):
        return src, off
    im = Image.open(src) if not src.endswith('.v') else None
    if im is None:
        png = os.path.join(tmpdir, f'{tmpname}_src.png')
        run(['vips', 'copy', src, png])
        im = Image.open(png)
    im = im.convert('RGBA')
    for k in keys:
        key_out(im, k['color'], k.get('tolerance', 6), k.get('radius', 12))
    for e in erase:
        if isinstance(e[0], (list, tuple)):      # a polygon [[x, y], ...]
            mask = Image.new('L', im.size, 0)
            ImageDraw.Draw(mask).polygon([tuple(pt) for pt in e], fill=255)
            im.paste((0, 0, 0, 0), (0, 0), mask)
        else:
            x0, y0, x1, y1 = e
            im.paste((0, 0, 0, 0), (x0, y0, x1, y1))
    if conf.get('despeckle'):
        despeckle(im, conf['despeckle'])
    if trim is not False:
        box = im.getchannel('A').point(lambda v: 255 if v > 16 else 0).getbbox()
        if box:
            box = (max(0, box[0] - trim), max(0, box[1] - trim),
                   min(im.width, box[2] + trim), min(im.height, box[3] + trim))
            im = im.crop(box)
            off = [off[0] + box[0], off[1] + box[1]]
    out = os.path.join(tmpdir, f'{tmpname}_proc.png')
    im.save(out)
    return out, off


def build_map(m, conf, out, quality, tmpdir, key=None, flat_name=None):
    key = key or str(m['ID'])
    tmpname = f"map_{key}"      # vips file lists are space-separated; Directory can contain spaces
    bg = conf.get('background', DEFAULT_BG)
    flat = os.path.join(WORK, 'flats', (flat_name or m['Directory']) + '.png')
    if 'terrain_from' in conf:
        # another map's terrain tiles in a range: The Drowned City's island is
        # fuller in the Eastern Kingdoms than on the dungeon's own map
        tf = conf['terrain_from']
        tiles, culled = terrain_tiles(MAPS_BY_ID[tf['map']]['Directory'], set(conf.get('cull', [])))
        tiles = {k: f for k, f in tiles.items()
                 if tf['x'][0] <= k[0] <= tf['x'][1] and tf['y'][0] <= k[1] <= tf['y'][1]}
        src, info = stitch(tiles, tmpdir, tmpname)
        info.update(source='terrain', culled=culled)
    elif os.path.exists(flat) and conf.get('source', 'flat') == 'flat':
        src, info = flat, {'source': 'flat'}
    else:
        tiles, culled = terrain_tiles(m['Directory'], set(conf.get('cull', [])))
        if not tiles:
            return None
        src, info = stitch(tiles, tmpdir, tmpname)
        info.update(source='terrain', culled=culled)
    conf = {**DEFAULTS, **conf, 'key': DEFAULTS.get('key', []) + conf.get('key', [])}
    src, offset = process(src, conf, tmpdir, tmpname)
    w, h = (int(v) for v in (run(['vipsheader', '-f', 'width', src]).strip(),
                             run(['vipsheader', '-f', 'height', src]).strip()))
    info.update(width=w, height=h, background=bg)
    if offset != [0, 0]:
        info['offset'] = offset
    info['max_zoom'] = pyramid(src, out, key, quality)
    cleanup(tmpdir, tmpname)
    return info


def build_composite(key, comp, maps_by_id, config, out, quality, tmpdir):
    tiles = {}
    for part in comp['parts']:
        m = maps_by_id[part['map']]
        conf = config['maps'].get(str(m['ID']), {})
        dx, dy = part.get('offset', [0, 0])
        t, _ = terrain_tiles(m['Directory'], set(conf.get('cull', [])) | set(part.get('cull', [])))
        for (x, y), f in t.items():
            tiles[(x + dx, y + dy)] = f
    tmpname = f'comp_{key}'
    joined, info = stitch(tiles, tmpdir, tmpname, comp.get('background'))
    info['max_zoom'] = pyramid(joined, out, key, quality, comp.get('background'))
    info['source'] = 'composite'
    cleanup(tmpdir, tmpname)
    return info


def stamp():
    return time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime())


def version(ts, out):
    """A tile set's version, part of its tile URL so a rebuild never meets a cached copy:
    its build time as YYYYMMDDHHMM, or the tile folder's age for sets built before
    build times were recorded."""
    if ts.get('built'):
        return time.strftime('%Y%m%d%H%M', time.strptime(ts['built'], '%Y-%m-%d %H:%M UTC'))
    return time.strftime('%Y%m%d%H%M', time.gmtime(os.path.getmtime(os.path.join(out, 'tiles', ts['tiles']))))


def slugify(name):
    """'Temple of Atal'Hakkar (Sunken Temple)' -> 'temple-of-atal-hakkar',
    "Shaper's Terrace" -> 'shapers-terrace' (a possessive 's keeps its s)"""
    name = re.sub(r'\([^)]*\)', '', name).lower()
    name = re.sub(r"['’]s\b", 's', name)
    return re.sub(r'[^a-z0-9]+', '-', name).strip('-')


GROUPS = ['world', 'dungeon', 'raid', 'battleground', 'arena', 'scenario', 'other']


def pages(config, tilesets, maps_by_id):
    """The viewer's list: one page per entry, with slug, label and group, in order."""
    out = []
    used = set()

    def add(page, ts):
        slug = page['slug']
        if slug in used:
            slug = page['slug'] = f"{slug}-{page.get('map', len(used))}"
        used.add(slug)
        out.append({**page, **{k: ts[k] for k in ('tiles', 'v', 'width', 'height', 'max_zoom')},
                    'background': ts.get('background')})

    # world: composites first, then the other world maps
    for key, comp in sorted(config.get('composites', {}).items(), key=lambda kv: kv[1].get('order', 0)):
        if key in tilesets:
            add({'slug': slugify(key), 'label': comp['name'], 'name': comp['name'],
                 'group': comp.get('type', 'world')}, tilesets[key])

    curated = {'dungeon': config.get('dungeons', []), 'raid': config.get('raids', []),
               'battleground': config.get('battlegrounds', [])}
    listed = {d['map'] for entries in curated.values() for d in entries}
    rest = []
    for mid, ts in tilesets.items():
        if not str(mid).isdigit():
            continue
        m = maps_by_id[int(mid)]
        conf = config['maps'].get(str(m['ID']), {})
        if conf.get('hide') or m['ID'] in listed:
            continue
        group = conf.get('type', INSTANCE_TYPES.get(m['InstanceType'], 'other'))
        if group in curated:
            group = 'other'          # dungeons/battlegrounds not on the curated lists
        name = conf.get('name', m['MapName'])
        rest.append({'slug': slugify(name), 'label': name, 'name': name, 'group': group,
                     'map': m['ID']})

    # variants with a name and type are pages of their own (a city taken out of a continent)
    for key, v in config.get('variants', {}).items():
        if v.get('name') and v.get('type') and key in tilesets:
            rest.append({'slug': v.get('slug') or slugify(v['name']), 'label': v['name'], 'name': v['name'],
                         'group': v['type'], 'map': v['map'], 'variant': key})

    # in config's world_order, then any others by name
    order = {n: i for i, n in enumerate(config.get('world_order', []))}
    for p in sorted((p for p in rest if p['group'] == 'world'),
                    key=lambda p: (order.get(p['name'], len(order)), p['name'])):
        add(p, tilesets[p.get('variant') or str(p['map'])])

    def add_curated(group):
        for d in curated[group]:
            ts = tilesets.get(d.get('variant') or str(d['map']))
            if not ts:
                print(f"  {group} {d['name']}: map {d['map']} has no tiles yet", file=sys.stderr)
                continue
            bits = []
            if 'levels' in d:
                bits.append('%d-%d' % tuple(d['levels']))
            if 'size' in d:
                bits.append(f"{d['size']}m")
            tag = ', '.join(bits)
            add({'slug': d.get('slug') or slugify(d['name']),
                 'label': f"{d['name']} ({tag})" if tag else d['name'],
                 'name': d['name'], 'group': group, 'map': d['map'], 'tag': tag,
                 'levels': d.get('levels'), 'size': d.get('size'), 'kind': d.get('kind')}, ts)

    for g in ('dungeon', 'raid', 'battleground'):
        add_curated(g)

    for g in GROUPS:
        if g == 'world' or g in curated:
            continue
        if g == 'other' and config.get('hide_other'):
            continue
        for p in sorted((p for p in rest if p['group'] == g), key=lambda p: p['name']):
            add(p, tilesets[p.get('variant') or str(p['map'])])
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('maps', nargs='*')
    ap.add_argument('-o', '--out', default=DEFAULT_OUT)
    ap.add_argument('-q', '--quality', type=int, default=85)
    ap.add_argument('--index-only', action='store_true', help='just rewrite maps.json from config')
    ap.add_argument('--skip-built', action='store_true', help='skip maps already in tilesets.json')
    ap.add_argument('--no-review', action='store_true', help="don't refresh the review page afterwards")
    a = ap.parse_args()

    config = json.load(open(os.path.join(HERE, 'config.json')))
    DEFAULTS.update(config.get('defaults', {}))
    maps = json.load(open(os.path.join(WORK, 'maps.json')))
    maps_by_id = {m['ID']: m for m in maps}
    MAPS_BY_ID.update(maps_by_id)
    want = set(a.maps)

    # tilesets.json: what's been built, keyed by tiles folder (map ID or composite key)
    ts_path = os.path.join(INDEX_DIR, 'tilesets.json')
    tilesets = json.load(open(ts_path)) if os.path.exists(ts_path) else {}

    built = set()
    with tempfile.TemporaryDirectory(dir=WORK) as tmp:
        for m in maps if not a.index_only else []:
            if want and m['Directory'] not in want and str(m['ID']) not in want:
                continue
            if a.skip_built and str(m['ID']) in tilesets:
                continue
            conf = config['maps'].get(str(m['ID']), {})
            has_flat = os.path.exists(os.path.join(WORK, 'flats', m['Directory'] + '.png'))
            if not m.get('tiles') and not has_flat:
                continue
            t0 = time.time()
            try:
                info = build_map(m, conf, a.out, a.quality, tmp)
            except RuntimeError as e:
                print(f"{m['Directory']}: FAILED {e}", file=sys.stderr)
                continue
            if not info:
                continue
            tilesets[str(m['ID'])] = {'tiles': str(m['ID']), 'built': stamp(), **info}
            built.add(str(m['ID']))
            print(f"{m['ID']:>5} {m['Directory']:<24} {info['source']:<8} {info['width']}x{info['height']} "
                  f"z0-{info['max_zoom']} {time.time() - t0:.0f}s")
            json.dump(tilesets, open(ts_path, 'w'), indent=1)

        for key, v in (config.get('variants', {}).items() if not a.index_only else []):
            if want and key not in want and str(v['map']) not in want:
                continue
            t0 = time.time()
            info = build_map(maps_by_id[v['map']], v, a.out, a.quality, tmp, key=key, flat_name='variant_' + key)
            tilesets[key] = {'tiles': key, 'built': stamp(), **info}
            built.add(key)
            print(f"{'':>5} {key:<24} {info['source']:<8} {info['width']}x{info['height']} "
                  f"z0-{info['max_zoom']} {time.time() - t0:.0f}s")
            json.dump(tilesets, open(ts_path, 'w'), indent=1)

        for key, comp in (config.get('composites', {}).items() if not a.index_only else []):
            if want and key not in want:
                continue
            t0 = time.time()
            info = build_composite(key, comp, maps_by_id, config, a.out, a.quality, tmp)
            tilesets[key] = {'tiles': key, 'background': comp.get('background'), 'built': stamp(), **info}
            built.add(key)
            print(f"{'':>5} {key:<24} {'comp':<8} {info['width']}x{info['height']} "
                  f"z0-{info['max_zoom']} {time.time() - t0:.0f}s")
            json.dump(tilesets, open(ts_path, 'w'), indent=1)

    for ts in tilesets.values():
        ts['v'] = version(ts, a.out)
    json.dump(tilesets, open(ts_path, 'w'), indent=1)
    index = {'default': slugify(config.get('default', 'azeroth')), 'tile_url': config['tile_url'],
             'pages': pages(config, tilesets, maps_by_id)}
    json.dump(index, open(os.path.join(INDEX_DIR, 'maps.json'), 'w'), indent=1)
    print(f"maps.json: {len(index['pages'])} pages")

    # keep the review page in step: redo the cards of whatever was just built
    if built and not a.no_review:
        slugs = [p['slug'] for p in index['pages'] if p['tiles'] in built]
        if slugs:
            subprocess.run([sys.executable, '-I', os.path.join(HERE, 'review.py'), *slugs], check=False)


if __name__ == '__main__':
    main()
