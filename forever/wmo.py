#!/usr/bin/env python3
"""
Flatten a WMO (world map object: a building or dungeon interior) into one top-down
image, from its per-group minimap tiles. This is the CASC version of
../retail/build/wmo_build.php.

    python3 wmo.py world/wmo/dungeon/az_deadmines/az_deadmines_a.wmo [--out NAME]
                   [--only 1,2,3] [--exclude 4,5] [--zmin -20] [--zmax 10] [--labels]

Each WMO group has its own minimap tiles, named
    world/minimaps/wmo/<folder>/<wmo>_<GGG>_<XX>_<YY>.blp
These aren't referenced by FileDataID anywhere, so they're found by name through
the community listfile. Each group's tiles are laid out from the bottom-left corner
of the group's bounding box (from the root file's MOGI chunk), at about 2 pixels per
yard. Groups are drawn lowest first, then the image is rotated so north is up.

Writes work/flats/<NAME>.png, which tile.py picks up like any other map.
"""

import argparse
import io
import math
import os
import re
import struct
import sys

from PIL import ImageFilter, Image, ImageChops, ImageDraw

Image.MAX_IMAGE_PIXELS = None   # we only open images we made, and continents are big

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import casc                       # noqa: E402
from extract import chunks, open_storage, WORK   # noqa: E402

LISTFILE = os.path.join(HERE, 'deps', 'listfile.csv')
PX_PER_YARD = 1.993       # from wmo_build.php
STRIDE = 256              # tiles sit on a 256px grid; edge tiles are cropped smaller


_names = None


def listfile():
    """name -> FileDataID for WMO files and WMO minimaps (loaded once)."""
    global _names
    if _names is None:
        _names = {}
        with open(LISTFILE, encoding='utf-8', errors='replace') as f:
            for line in f:
                if ';world/wmo/' in line or ';world/minimaps/wmo/' in line:
                    fid, name = line.rstrip('\n').split(';', 1)
                    _names[name.lower()] = int(fid)
    return _names


def groups(root):
    """Parse a root WMO: [(index, flags, (minx, miny, minz, maxx, maxy, maxz))]."""
    ch = {}
    for cid, payload in chunks(root):
        ch.setdefault(cid, payload)
    n = struct.unpack_from('<I', ch['MOHD'], 4)[0]
    out = []
    for i in range(n):
        flags, *box, _name = struct.unpack_from('<I6fi', ch['MOGI'], i * 32)
        out.append((i, flags, tuple(box)))
    return out


def group_tiles(wmo_name):
    """{group: {(x, y): fid}} from listfile names."""
    base = wmo_name.lower()[len('world/wmo/'):-len('.wmo')]
    prefix = 'world/minimaps/wmo/' + base + '_'
    rx = re.compile(r'(\d{3})_(\d\d)_(\d\d)\.blp$')
    out = {}
    for name, fid in listfile().items():
        if name.startswith(prefix):
            m = rx.fullmatch(name[len(prefix):])
            if m:
                out.setdefault(int(m.group(1)), {})[(int(m.group(2)), int(m.group(3)))] = fid
    return out


class NoTiles(Exception):
    pass


def keep_group(i, box, f, flags=0):
    """Whether group i (bounding box [x0,y0,z0,x1,y1,z1]) passes filter f:
    only / exclude: group indices; base: [lo, hi], keep groups whose floor (z0) is in
    lo <= z0 < hi; indoor: drop outdoor groups (flag 0x8: canopies, courtyards); under: groups to draw
    beneath all the others; under_radius: trim the under groups to this many pixels
    around the rest; also: groups kept whatever the other rules say; clip: false to
    never clip oversized tile sets to their group box; top / above: keep groups whose ceiling (z1) is at most / more than this."""
    if not f:
        return True
    if i in (f.get('also') or ()):
        return True
    if f.get('indoor') and flags & 0x8:
        return False
    if f.get('only') is not None and i not in f['only']:
        return False
    if i in (f.get('exclude') or ()):
        return False
    if 'base' in f:
        lo, hi = f['base']
        if not ((lo is None or box[2] >= lo) and (hi is None or box[2] < hi)):
            return False
    if 'top' in f and box[5] > f['top']:
        return False
    if 'above' in f and box[5] <= f['above']:
        return False
    return True


def tile_group(i, f):
    """Which group's minimap tiles group i uses. Normally its own; f['tile_shift'],
    [[from, add], ...], says group i >= from uses the tiles named for group i + add
    (the last matching rule wins). Forever dropped groups from some retail WMOs, which
    renumbered the groups after them, while the tiles kept their retail numbers."""
    shift = 0
    for start, add in (f or {}).get('tile_shift', ()):
        if i >= start:
            shift = add
    return i + shift


def build(c, wmo_name, only=None, exclude=None, zmin=None, zmax=None, labels=False, rotate=90,
          raw=False, filt=None):
    """Flatten a WMO. With raw=True, skip rotating and cropping and also return the
    pixel position of the WMO's local origin (so callers can place it in a map):
    image x runs along local +x, image up along local +y."""
    names = listfile()
    root_fid = names.get(wmo_name.lower())
    if root_fid is None:
        raise NoTiles(f'{wmo_name}: not in listfile')
    gs = groups(c.read(root_fid))
    tiles = group_tiles(wmo_name)

    # decode every group's tiles (sizes vary: groups' edge tiles are cropped)
    images = {}
    for g, t in tiles.items():
        images[g] = {}
        for (x, y), fid in t.items():
            data = c.try_read(fid)
            if not data:
                continue
            im = Image.open(io.BytesIO(data)).convert('RGBA')
            images[g][(x, y)] = im
    if not any(images.values()):
        raise NoTiles(f'{wmo_name}: no minimap tiles found')
    scale = PX_PER_YARD

    placed = []
    for i, flags, (x0, y0, z0, x1, y1, z1) in gs:
        if only and i not in only:
            continue
        if exclude and i in exclude:
            continue
        if zmin is not None and z1 < zmin:
            continue
        if zmax is not None and z0 > zmax:
            continue
        if not keep_group(i, (x0, y0, z0, x1, y1, z1), filt, flags):
            continue
        ims = images.get(tile_group(i, filt))
        if not ims:
            continue
        # group image: tile (x, y) at column x, rows counted up from the bottom, on a
        # 256px stride; only the top row and right column are cropped short. Measure
        # from the furthest tile: empty tiles aren't shipped, so a column or row can
        # have gaps and summing one would come up short.
        gw = max(x * STRIDE + im.width for (x, y), im in ims.items())
        gh = max(y * STRIDE + im.height for (x, y), im in ims.items())
        # Tiles are padded out to powers of two, so a group's tiles always overrun
        # its box a little. Far more than that means the tiles were baked for a
        # differently shaped group (the listfile names come from retail, and Forever
        # reuses some FileDataIDs for groups it reshaped): clip them to the box so
        # they can't spill over their neighbours.
        bw, bh = (x1 - x0) * scale, (y1 - y0) * scale
        clip = None
        if (filt or {}).get('clip', True) and (gw > bw + 2 * STRIDE // 2 or gh > bh + 2 * STRIDE // 2):
            clip = (int(math.ceil(bw)), int(math.ceil(bh)))
        left = x0 * scale
        top = -y0 * scale - gh        # y flipped: image rows grow downwards
        placed.append((z1, i, left, top, gw, gh, ims, clip))

    if not placed:
        raise NoTiles(f'{wmo_name}: no groups left after filtering')

    minx = min(p[2] for p in placed)
    miny = min(p[3] for p in placed)
    W = int(max(p[2] + p[4] for p in placed) - minx) + 1
    H = int(max(p[3] + p[5] for p in placed) - miny) + 1
    canvas = Image.new('RGBA', (W, H), (0, 0, 0, 0))

    # draw order: groups listed in filt['under'] first (a big valley group that would
    # otherwise cover the rooms below it), then by ceiling height
    under = set((filt or {}).get('under', ()))
    radius = (filt or {}).get('under_radius')
    lower = Image.new('RGBA', canvas.size, (0, 0, 0, 0)) if under else None
    for z1, i, left, top, gw, gh, ims, clip in sorted(placed, key=lambda p: (p[1] not in under, p[0])):
        dest = lower if i in under else canvas
        g = Image.new('RGBA', (gw, gh), (0, 0, 0, 0))
        for (x, y), im in ims.items():
            g.alpha_composite(im, (x * STRIDE, gh - y * STRIDE - im.height))
        if clip:                       # keep the bottom-left box-sized part
            mask = Image.new('L', g.size, 0)
            mask.paste(255, (0, gh - clip[1], clip[0], gh))
            g.putalpha(ImageChops.multiply(g.getchannel('A'), mask))
        dest.alpha_composite(g, (int(left - minx), int(top - miny)))
    if lower is not None:
        if radius:                     # keep the under groups only near everything else
            a = canvas.getchannel('A').point(lambda v: 255 if v > 32 else 0)
            k = 8                      # dilate at 1/8 scale: radius is in output pixels
            small = a.resize((max(1, a.width // k), max(1, a.height // k)), Image.BOX)
            small = small.point(lambda v: 255 if v else 0)
            r = max(1, round(radius / k))
            for _ in range(r):
                small = small.filter(ImageFilter.MaxFilter(3))
            small = small.filter(ImageFilter.GaussianBlur(max(1, r / 3)))
            mask = small.resize(a.size, Image.BILINEAR).point(lambda v: 0 if v < 24 else v)
            lower.putalpha(ImageChops.multiply(lower.getchannel('A'), mask).point(lambda v: 0 if v < 24 else v))
        lower.alpha_composite(canvas)
        canvas = lower

    if labels:
        d = ImageDraw.Draw(canvas)
        for z1, i, left, top, gw, gh, ims, clip in placed:
            r = (left - minx, top - miny, left - minx + gw, top - miny + gh)
            d.rectangle(r, outline=(255, 60, 60, 255))
            d.text((r[0] + 4, r[1] + 4), str(i), fill=(255, 255, 0, 255))

    info = {'groups': len(placed), 'z': [min(p[0] for p in placed), max(p[0] for p in placed)]}
    if raw:
        return canvas, (-minx, -miny), info
    if rotate:
        canvas = canvas.rotate(-rotate, expand=True)   # PIL rotates anticlockwise
    bbox = canvas.getbbox()
    if bbox:
        canvas = canvas.crop(bbox)
    return canvas, info


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('wmo')
    ap.add_argument('--out')
    ap.add_argument('--only')
    ap.add_argument('--exclude')
    ap.add_argument('--zmin', type=float)
    ap.add_argument('--zmax', type=float)
    ap.add_argument('--labels', action='store_true')
    ap.add_argument('--rotate', type=int, default=90)
    ap.add_argument('--groups', action='store_true', help='just list groups and tile counts')
    a = ap.parse_args()

    c = open_storage({'local': None})
    if a.groups:
        gs = groups(c.read(listfile()[a.wmo.lower()]))
        tiles = group_tiles(a.wmo)
        for i, flags, box in gs:
            print(f'{i:3d} flags {flags:#07x} box {[round(v) for v in box]} tiles {len(tiles.get(i, {}))}')
        return

    ints = lambda s: {int(v) for v in s.split(',')} if s else None  # noqa: E731
    img, info = build(c, a.wmo, ints(a.only), ints(a.exclude), a.zmin, a.zmax, a.labels, a.rotate)
    name = a.out or os.path.basename(a.wmo)[:-4]
    os.makedirs(os.path.join(WORK, 'flats'), exist_ok=True)
    path = os.path.join(WORK, 'flats', name + '.png')
    img.save(path)
    print(f'{path}: {img.width}x{img.height}, {info}')


if __name__ == '__main__':
    main()
