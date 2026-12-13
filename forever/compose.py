#!/usr/bin/env python3
"""
Composite a map's WMOs (buildings, dungeon interiors) onto its terrain minimap,
for maps that mix the two, like the Deadmines: the mine interior is a WMO, while
Ironclad Cove is terrain.

    python3 compose.py DeadminesInstance [--margin 80] [--only-wmo az_deadmines]
                                          [--out NAME] [--angle "yaw-90"]

Output is rendered at WMO minimap resolution (about 2 px per yard; terrain is
scaled up to match), cropped to the placed WMOs plus a margin, and written to
work/flats/<NAME>.png for tile.py.
"""

import argparse
import glob
import math
import os
import re
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFilter

Image.MAX_IMAGE_PIXELS = None   # we only open images we made, and continents are big

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import db2          # noqa: E402
import wmo          # noqa: E402
from extract import open_storage, MAP_DB2, WORK   # noqa: E402
from placements import placements, TILE_YARDS     # noqa: E402

TERRAIN_PX = 512                       # minimap tile size in this build
S = wmo.PX_PER_YARD                    # output pixels per yard


def terrain_region(mapdir, x0, z0, x1, z1):
    """Terrain minimap for placement-space rectangle (yards), scaled to S px/yard."""
    tp = TERRAIN_PX / TILE_YARDS                       # terrain px per yard
    W, H = int((x1 - x0) * S), int((z1 - z0) * S)
    out = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    src = os.path.join(WORK, 'pngs', mapdir)
    for f in glob.glob(os.path.join(src, 'map_*.png')):
        m = re.search(r'map_(\d+)_(\d+)\.png$', f)
        col, row = int(m.group(1)), int(m.group(2))
        tx0, tz0 = col * TILE_YARDS, row * TILE_YARDS
        if tx0 > x1 or tz0 > z1 or tx0 + TILE_YARDS < x0 or tz0 + TILE_YARDS < z0:
            continue
        im = Image.open(f).convert('RGBA')
        size = int(math.ceil(TILE_YARDS * S))
        im = im.resize((size, size), Image.LANCZOS)
        out.paste(im, (int((tx0 - x0) * S), int((tz0 - z0) * S)), im)
    return out


def place(canvas, flat, origin, px, py, angle):
    """Paste flat onto canvas so that origin lands at (px, py), rotated angle
    degrees anticlockwise about the origin."""
    ox, oy = origin
    w, h = flat.size
    r = int(math.ceil(max(math.hypot(ox - cx, oy - cy) for cx in (0, w) for cy in (0, h)))) + 2
    pad = Image.new('RGBA', (2 * r, 2 * r), (0, 0, 0, 0))
    pad.paste(flat, (int(round(r - ox)), int(round(r - oy))))
    pad = pad.rotate(angle, resample=Image.BICUBIC, center=(r, r))
    tmp = Image.new('RGBA', canvas.size, (0, 0, 0, 0))
    tmp.paste(pad, (int(round(px - r)), int(round(py - r))), pad)
    canvas.alpha_composite(tmp)


def render_pieces(items, angle_expr):
    """Each placed WMO rendered on its own and trimmed: [(placement, image, origin_px)],
    where origin_px is where the WMO's own origin landed in the image."""
    out = []
    for p, name, flat, origin in items:
        angle = eval(angle_expr, {'yaw': p['rot'][1]})   # noqa: S307
        r = int(math.hypot(*flat.size)) + 4
        canvas = Image.new('RGBA', (2 * r, 2 * r), (0, 0, 0, 0))
        place(canvas, flat, origin, r, r, angle)
        box = canvas.getbbox()
        out.append((p, canvas.crop(box), (r - box[0], r - box[1])))
    return out


def pack_corners(items, angle_expr, gap=40, step=16, scale=8, spread=(0, 0)):
    """Put the WMOs' origins on the corners of a rectangle, as small as it can be
    without any two overlapping. For Scarlet Monastery, whose four wings each
    contain the same entrance lobby at the same spot near their origin: this puts
    the four lobbies in a rectangle, each wing reaching outwards.
    Tries every assignment of pieces to corners; masks are compared at 1/scale."""
    import itertools
    pieces = render_pieces(items, angle_expr)
    if len(pieces) > 4:
        raise ValueError('corner packing takes at most four pieces')
    g = max(1, gap // scale)
    masks = []
    for _, im, (ox, oy) in pieces:
        a = im.getchannel('A').point(lambda v: 255 if v > 16 else 0)
        a = a.resize((max(1, im.width // scale), max(1, im.height // scale)), Image.BOX)
        a = a.point(lambda v: 255 if v else 0).filter(ImageFilter.MaxFilter(2 * (g // 2) + 1))
        masks.append((a, ox / scale, oy / scale))

    def placed(i, cx, cy):
        m, ox, oy = masks[i]
        x, y = int(round(cx - ox)), int(round(cy - oy))
        return m, x, y, x + m.width, y + m.height

    def overlap(A, B):
        ma, ax0, ay0, ax1, ay1 = A
        mb, bx0, by0, bx1, by1 = B
        x0, y0, x1, y1 = max(ax0, bx0), max(ay0, by0), min(ax1, bx1), min(ay1, by1)
        if x0 >= x1 or y0 >= y1:
            return False
        ca = ma.crop((x0 - ax0, y0 - ay0, x1 - ax0, y1 - ay0))
        cb = mb.crop((x0 - bx0, y0 - by0, x1 - bx0, y1 - by0))
        return ImageChops.multiply(ca, cb).getbbox() is not None

    corners = [(-1, -1), (1, -1), (-1, 1), (1, 1)]
    st = max(1, step // scale)
    limit = 2 * max(max(m.width, m.height) for m, _, _ in masks)
    best = None
    for perm in itertools.permutations(range(len(pieces))):
        for a in range(0, limit, st):
            if best and a * 0 + 0 > best[0]:
                break
            for b in range(0, limit, st):
                pl = [placed(i, corners[k][0] * a / 2, corners[k][1] * b / 2) for k, i in enumerate(perm)]
                if any(overlap(pl[i], pl[j]) for i in range(len(pl)) for j in range(i + 1, len(pl))):
                    continue
                w = max(q[3] for q in pl) - min(q[1] for q in pl)
                h = max(q[4] for q in pl) - min(q[2] for q in pl)
                cost = w * h + 4 * (a * a + b * b)   # small canvas first, then a tight lobby square
                if not best or cost < best[0]:
                    best = (cost, perm, a, b)
                break   # larger b for this a only grows things
    _, perm, a, b = best
    # optional extra separation, e.g. to keep neighbouring lobbies from touching;
    # moving pieces apart along an axis can't make them overlap
    a += spread[0] / scale
    b += spread[1] / scale
    pos = [(corners[k][0] * a * scale / 2, corners[k][1] * b * scale / 2, perm[k]) for k in range(len(perm))]
    x0 = min(cx - pieces[i][2][0] for cx, cy, i in pos)
    y0 = min(cy - pieces[i][2][1] for cx, cy, i in pos)
    x1 = max(cx - pieces[i][2][0] + pieces[i][1].width for cx, cy, i in pos)
    y1 = max(cy - pieces[i][2][1] + pieces[i][1].height for cx, cy, i in pos)
    out = Image.new('RGBA', (int(x1 - x0) + 1, int(y1 - y0) + 1), (0, 0, 0, 0))
    for cx, cy, i in pos:
        _, im, (ox, oy) = pieces[i]
        out.alpha_composite(im, (int(round(cx - ox - x0)), int(round(cy - oy - y0))))
    return out


def pack_items(items, angle_expr, gap=60):
    """Render each placed WMO on its own, trimmed, and arrange them in a compact
    grid that keeps their rough relative positions (rows by north-south position,
    then west to east). For dungeons whose wings are far apart in the world."""
    pieces = []
    for p, name, flat, origin in items:
        angle = eval(angle_expr, {'yaw': p['rot'][1]})   # noqa: S307
        r = int(math.hypot(*flat.size)) + 4
        canvas = Image.new('RGBA', (2 * r, 2 * r), (0, 0, 0, 0))
        place(canvas, flat, origin, r, r, angle)
        canvas = canvas.crop(canvas.getbbox())
        pieces.append((p['pos'][2], p['pos'][0], canvas))
    cols = math.ceil(math.sqrt(len(pieces)))
    pieces.sort(key=lambda t: t[0])
    rows = [sorted(pieces[i:i + cols], key=lambda t: t[1]) for i in range(0, len(pieces), cols)]
    widths = [sum(pc[2].width for pc in row) + gap * (len(row) - 1) for row in rows]
    heights = [max(pc[2].height for pc in row) for row in rows]
    out = Image.new('RGBA', (max(widths), sum(heights) + gap * (len(rows) - 1)), (0, 0, 0, 0))
    y = 0
    for row, h, w in zip(rows, heights, widths):
        x = (out.width - w) // 2
        for _, _, im in row:
            out.alpha_composite(im, (x, y + (h - im.height) // 2))
            x += im.width + gap
        y += h + gap
    return out


def compose_map(c, m, names, margin=80, only_wmo=(), angle_expr='yaw-90', no_terrain=False,
                alpha=1.0, log=print, pack=False, spread=(0, 0), groups=None, bounds=None, region=None,
                uncropped=False):
    """Render map m's placed WMOs over its terrain. Returns an RGBA image, or None if
    no placed WMO has minimap tiles."""
    items = []
    built = {}
    for uid, p in placements(c, m['WdtFileDataID']).items():
        name = names.get(p['fid'])
        if not name:
            log(f'  skip {p["fid"]}: not in listfile')
            continue
        if only_wmo and not any(s in name for s in only_wmo):
            continue
        if region and not bounds:
            bounds = region
        if bounds and not (bounds[0] <= p['pos'][0] <= bounds[2] and bounds[1] <= p['pos'][2] <= bounds[3]):
            continue
        filt = next((f for k, f in (groups or {}).items() if k in name), None)
        if name not in built:
            try:
                built[name] = wmo.build(c, name, raw=True, filt=filt)
            except wmo.NoTiles as e:
                log(f'  skip {e}')
                built[name] = None
        if built[name] is None:
            continue
        flat, origin, info = built[name]
        items.append((p, name, flat, origin))
        log(f'  {name} at {[round(v) for v in p["pos"]]} yaw {p["rot"][1]:.1f}: {flat.size}')

    if not items and not region:
        return None
    if pack == 'corners':
        return pack_corners(items, angle_expr, spread=spread)
    if pack:
        return pack_items(items, angle_expr)

    # region: each WMO's extents (placement space: x = pos[0] axis, z = pos[2] axis)
    xs, zs = [], []
    for p, *_ in items:
        e = p['extents']
        xs += [e[0], e[3]]
        zs += [e[2], e[5]]
    if region:                     # a fixed world rectangle instead of the WMOs' extents
        x0, z0, x1, z1 = region
    else:
        x0, x1 = min(xs) - margin, max(xs) + margin
        z0, z1 = min(zs) - margin, max(zs) + margin

    canvas = (Image.new('RGBA', (int((x1 - x0) * S), int((z1 - z0) * S)), (0, 0, 0, 0))
              if no_terrain else terrain_region(m['Directory'], x0, z0, x1, z1))

    for p, name, flat, origin in sorted(items, key=lambda it: it[0]['pos'][1]):
        angle = eval(angle_expr, {'yaw': p['rot'][1]})   # noqa: S307 - local CLI arg
        if alpha < 1:
            flat = flat.copy()
            flat.putalpha(flat.getchannel('A').point(lambda v: int(v * alpha)))
        place(canvas, flat, origin, (p['pos'][0] - x0) * S, (p['pos'][2] - z0) * S, angle)

    if uncropped:
        return canvas
    bbox = canvas.getbbox()
    return canvas.crop(bbox) if bbox else canvas


def side_by_side(images, gap=120):
    """Lay images out left to right, centred vertically."""
    images = [im for im in images if im is not None]
    w = sum(im.width for im in images) + gap * (len(images) - 1)
    h = max(im.height for im in images)
    out = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    x = 0
    for im in images:
        out.alpha_composite(im, (x, (h - im.height) // 2))
        x += im.width + gap
    return out


def render_wmo(c, name, yaw, angle_expr='yaw-90'):
    """One WMO on its own, turned as it would be when placed at this yaw, trimmed."""
    flat, origin, _info = wmo.build(c, name, raw=True)
    r = int(math.hypot(*flat.size)) + 4
    canvas = Image.new('RGBA', (2 * r, 2 * r), (0, 0, 0, 0))
    place(canvas, flat, origin, r, r, eval(angle_expr, {'yaw': yaw}))   # noqa: S307
    return canvas.crop(canvas.getbbox())


def add_wmos(c, im, adds):
    """'add': WMOs the map doesn't place, drawn in anyway: [{"wmo": name, "yaw": deg,
    "at": [x, y]}], at = the WMO's top-left relative to the top-left of the composed
    map's content (as a render of the map without it shows), and may be negative; the
    image grows to fit."""
    bx, by = (im.getbbox() or (0, 0))[:2]
    for a in adds:
        piece = render_wmo(c, a['wmo'], a.get('yaw', 0))
        x, y = a['at'][0] + bx, a['at'][1] + by
        x0, y0 = min(0, x), min(0, y)
        x1, y1 = max(im.width, x + piece.width), max(im.height, y + piece.height)
        out = Image.new('RGBA', (x1 - x0, y1 - y0), (0, 0, 0, 0))
        out.alpha_composite(im, (-x0, -y0))
        out.alpha_composite(piece, (x - x0, y - y0))
        im = out
    return im


def add_insets(c, m, names, im, insets, default_margin):
    """'inset': other views of the map shrunk into a box, beneath what's there:
    [{"opts": {compose options}, "crop": [x0, y0, x1, y1], "box": [x0, y0, x1, y1]}].
    opts are composed uncropped (so crop is in that view's full frame); the result is
    scaled to fit box (aspect kept, centred), box in the same coordinates as add's at."""
    bx, by = (im.getbbox() or (0, 0))[:2]
    for ins in insets:
        view = compose_core(c, m, names, {**ins.get('opts', {}), 'uncropped': True}, default_margin)
        if 'crop' in ins:
            view = view.crop(tuple(ins['crop']))
        x0, y0, x1, y1 = ins['box']
        k = min((x1 - x0) / view.width, (y1 - y0) / view.height)
        view = view.resize((max(1, round(view.width * k)), max(1, round(view.height * k))), Image.LANCZOS)
        under = Image.new('RGBA', im.size, (0, 0, 0, 0))
        under.alpha_composite(view, (bx + x0 + ((x1 - x0) - view.width) // 2,
                                     by + y0 + ((y1 - y0) - view.height) // 2))
        under.alpha_composite(im)
        im = under
    return im


def compose_opts(c, m, names, opts, default_margin=80):
    """Compose a map from its config options (see compose_core), then draw in any
    'inset' views (see add_insets) and 'add' WMOs (see add_wmos), and trim."""
    adds, insets = opts.get('add'), opts.get('inset')
    if not adds and not insets:
        return compose_core(c, m, names, opts, default_margin)
    im = compose_core(c, m, names, {k: v for k, v in opts.items() if k not in ('add', 'inset')}
                      | {'uncropped': True}, default_margin)
    if insets:
        im = add_insets(c, m, names, im, insets, default_margin)
    if adds:
        im = add_wmos(c, im, adds)
    if opts.get('uncropped'):
        return im
    box = im.getbbox()
    return im.crop(box) if box else im


def compose_core(c, m, names, opts, default_margin=80):
    """Compose a map from its config 'compose' options. 'parts' is a list of option
    sets, each composed on its own and laid side by side (floors of a dungeon, or a
    city and the sewers under it); a part may also give 'crop' [x0,y0,x1,y1] to keep
    just that region of its own image, and then 'mask' [[x, y], ...], a polygon to cut
    it to."""
    if 'parts' in opts:
        ims = []
        for part in opts['parts']:
            im = compose_opts(c, m, names, {k: v for k, v in part.items() if k not in ('crop', 'mask')},
                              default_margin)
            if im is not None and 'crop' in part:
                im = im.crop(tuple(part['crop']))
                box = im.getbbox()
                im = im.crop(box) if box else im
            if im is not None and 'mask' in part:
                # keep only what's inside this polygon (part pixels, after its crop)
                mk = Image.new('L', im.size, 0)
                ImageDraw.Draw(mk).polygon([tuple(pt) for pt in part['mask']], fill=255)
                im.putalpha(ImageChops.multiply(im.getchannel('A'), mk))
                box = im.getbbox()
                im = im.crop(box) if box else im
            ims.append(im)
        return side_by_side(ims, opts.get('gap', 120))
    if 'layers' in opts:
        # option sets composed in one frame and stacked, first at the bottom. A layer's
        # 'mask' is a polygon [[x, y], ...] it is cut to, in the coordinates of the
        # whole stack before any masking (trimmed to its content), so it can be traced
        # on a render of the unmasked map.
        base = {k: v for k, v in opts.items() if k != 'layers'}
        ims = [(compose_opts(c, m, names, {**base, **lay, 'uncropped': True}, default_margin), lay.get('mask'))
               for lay in opts['layers']]
        ims = [(im, mask) for im, mask in ims if im is not None]
        if not ims:
            return None
        full = Image.new('RGBA', ims[0][0].size, (0, 0, 0, 0))
        for im, _ in ims:
            full.alpha_composite(im)
        ox, oy = (full.getbbox() or (0, 0))[:2]
        out = Image.new('RGBA', full.size, (0, 0, 0, 0))
        for im, mask in ims:
            if mask:
                mk = Image.new('L', im.size, 0)
                ImageDraw.Draw(mk).polygon([(x + ox, y + oy) for x, y in mask], fill=255)
                im = im.copy()
                im.putalpha(ImageChops.multiply(im.getchannel('A'), mk))
            out.alpha_composite(im)
        if opts.get('uncropped'):
            return out
        bbox = out.getbbox()
        return out.crop(bbox) if bbox else out
    return compose_map(c, m, names, opts.get('margin', default_margin), opts.get('only_wmo', ()),
                       no_terrain=not opts.get('terrain', True), log=lambda *x: None,
                       pack=opts.get('pack', False), spread=opts.get('spread', (0, 0)),
                       groups=opts.get('groups'), alpha=opts.get('wmo_alpha', 1.0),
                       bounds=opts.get('bounds'), region=opts.get('region'),
                       uncropped=opts.get('uncropped', False))


def save(canvas, name):
    os.makedirs(os.path.join(WORK, 'flats'), exist_ok=True)
    path = os.path.join(WORK, 'flats', name + '.png')
    canvas.save(path)
    return path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('map', nargs='?')
    ap.add_argument('--auto', action='store_true',
                    help='compose every dungeon and raid, and every map with no terrain tiles')
    ap.add_argument('--skip-existing', action='store_true', help='with --auto, skip maps already composed')
    ap.add_argument('--margin', type=float, default=80, help='yards around the WMOs')
    ap.add_argument('--only-wmo', action='append', default=[],
                    help='only WMOs whose path contains this (repeatable)')
    ap.add_argument('--out')
    ap.add_argument('--angle', default='yaw-90',
                    help='rotation formula (degrees anticlockwise), in terms of yaw. yaw-90 '
                         'was checked against Stormwind, whose outline is baked into the terrain')
    ap.add_argument('--no-terrain', action='store_true')
    ap.add_argument('--pack', action='store_true', help='arrange the WMOs in a compact grid (no terrain)')
    ap.add_argument('--only', nargs='*', help='with --auto: just these map IDs (uses config compose options)')
    ap.add_argument('--alpha', type=float, default=1.0, help='WMO opacity (for checking alignment)')
    a = ap.parse_args()
    if not a.map and not a.auto:
        ap.error('give a map, or --auto')

    c = open_storage({'local': None})
    maps = db2.table(c.read(MAP_DB2), 'Map')
    names = {v: k for k, v in wmo.listfile().items()}

    if a.auto:
        import json
        tiles = {e['ID']: e.get('tiles', 0) for e in json.load(open(os.path.join(WORK, 'maps.json')))}
        config = json.load(open(os.path.join(HERE, 'config.json')))
        for m in maps:
            if not m['WdtFileDataID']:
                continue
            if m['InstanceType'] not in (1, 2) and tiles.get(m['ID'], 0):
                continue
            if a.only and str(m['ID']) not in a.only:
                continue
            if a.skip_existing and os.path.exists(os.path.join(WORK, 'flats', m['Directory'] + '.png')):
                continue
            print(f"{m['ID']} {m['Directory']} ({m['MapName']})")
            opts = config['maps'].get(str(m['ID']), {}).get('compose', {})
            img = compose_opts(c, m, names, opts, a.margin)
            if img is None:
                print('  no WMO minimaps')
                continue
            print(f"  -> {save(img, m['Directory'])} {img.size}")
        # variants: one map composed several ways, each its own page (Lower and
        # Upper Blackrock Spire are both map 229)
        for key, v in config.get('variants', {}).items():
            if a.only and key not in a.only and str(v['map']) not in a.only:
                continue
            m = next(x for x in maps if x['ID'] == v['map'])
            print(f"{key} ({m['MapName']})")
            img = compose_opts(c, m, names, v.get('compose', {}), a.margin)
            if img is None:
                print('  no WMO minimaps')
                continue
            print(f"  -> {save(img, 'variant_' + key)} {img.size}")
        return

    m = next(x for x in maps if x['Directory'] == a.map or str(x['ID']) == a.map)
    img = compose_map(c, m, names, a.margin, a.only_wmo, a.angle, a.no_terrain, a.alpha, pack=a.pack)
    if img is None:
        raise SystemExit('no WMOs with minimaps placed on this map')
    print(f'{save(img, a.out or m["Directory"])}: {img.size}')


if __name__ == '__main__':
    main()
