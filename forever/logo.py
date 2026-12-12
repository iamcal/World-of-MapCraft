#!/usr/bin/env python3
"""Build the World of MapCraft logo by editing the World of Warcraft logo:
WARCRAFT becomes MAPCRAFT. The M is the W turned upside down (re-lit so it's
still bright at the top), the A stays, and the R loses its leg to become a P.
The registered-trademark mark goes, since this isn't Blizzard's logo.

    python3 logo.py deps/WoWlogo.png work/logo.png --width 600
    vips copy work/logo.png '../www/forever/img/logo.webp[Q=90,alpha_q=100,smart_subsample]'

deps/WoWlogo.png is the 1200x473 transparent logo from the Warcraft wiki
(https://warcraft.wiki.gg/wiki/File:WoWlogo.png); it isn't in the repo. Writes the
full-size result next to the output as <name>-master.png. Coordinates below are for
that 1200px image.

Each edit removes a letter (or part of one) together with the shadow it casts on the
blue field, rebuilds the field there (smooth colour from around the hole plus mottling
borrowed from a clean stretch of field), then casts a fresh shadow from the new shape.
"""
import argparse
import os
import random

from PIL import Image, ImageChops, ImageDraw, ImageFilter

W_BOX = (140, 165, 380, 392)       # work area around the big W of WARCRAFT
# the W itself: clear of the A's left leg (leaning in from the right) and of the
# plaque border's scrollwork under its bottom-left corner
W_SHAPE = [(152, 172), (368, 172), (368, 212), (334, 381), (196, 381), (196, 374), (152, 374)]
R_BOX = (425, 195, 565, 392)       # work area around the R
R_LEG = [(482, 316), (543, 316), (543, 392), (482, 392)]   # the R's leg, below its bowl
TM_BOX = (1026, 200, 1054, 228)    # the (R) mark
FIELD_SAMPLE = (1034, 228, 1096, 344)   # clean field right of the T, for texture
SHADOW = (3, 9, 24)                # the colour letters' shadows fall to on the field


def poly_mask(size, pts, origin):
    m = Image.new('L', size, 0)
    ImageDraw.Draw(m).polygon([(x - origin[0], y - origin[1]) for x, y in pts], fill=255)
    return m


def letter_mask(im):
    """Letter pixels (gold, orange, brown extrusion): red clearly above blue."""
    r, g, b, a = im.split()
    m = ImageChops.subtract(r, b).point(lambda v: 255 if v > 18 else 0)
    m = m.filter(ImageFilter.MedianFilter(5))          # drop specks in the field
    return ImageChops.multiply(m, a)


def dark_mask(im, level=60):
    """Shadowed field: dark pixels."""
    return im.convert('L').point(lambda v: 255 if v < level else 0)


def grow(m, px):
    for _ in range(px // 6):
        m = m.filter(ImageFilter.MaxFilter(13))
    if px % 6:
        m = m.filter(ImageFilter.MaxFilter(2 * (px % 6) + 1))
    return m


def diffuse(rgb, known, rounds=90):
    """Smooth colour for the unknown pixels, spread in from the known ones."""
    w, h = rgb.size
    px, kp = rgb.load(), known.load()
    s, n = [0, 0, 0], 0
    for y in range(h):
        for x in range(w):
            if kp[x, y] > 128:
                p = px[x, y]
                s[0] += p[0]; s[1] += p[1]; s[2] += p[2]; n += 1
    mean = tuple(int(v / max(1, n)) for v in s)
    cur = Image.composite(rgb, Image.new('RGB', (w, h), mean), known)
    for i in range(rounds):
        cur = Image.composite(rgb, cur.filter(ImageFilter.BoxBlur(5 if i < rounds // 2 else 2)), known)
    return cur


def field_detail(src, size, seed=1):
    """The field's mottling (high-pass, centred on 128), tiled from FIELD_SAMPLE in
    random flips and offsets so it doesn't visibly repeat."""
    rnd = random.Random(seed)
    patch = src.crop(FIELD_SAMPLE).convert('RGB')
    hp = ImageChops.subtract(patch, patch.filter(ImageFilter.GaussianBlur(5)), offset=128)
    out = Image.new('RGB', size, (128, 128, 128))
    tw, th = hp.size
    y = -rnd.randrange(th)
    while y < size[1]:
        x = -rnd.randrange(tw)
        while x < size[0]:
            t = hp
            if rnd.random() < 0.5:
                t = t.transpose(Image.FLIP_LEFT_RIGHT)
            if rnd.random() < 0.5:
                t = t.transpose(Image.FLIP_TOP_BOTTOM)
            out.paste(t, (x, y))
            x += tw - 6
        y += th - 6
    return out.filter(ImageFilter.GaussianBlur(0.6))


def rebuild_field(src, area, hole, avoid, seed=1):
    """New field for the hole: smooth colour from clean field around it, plus mottling."""
    rgb = area.convert('RGB')
    known = ImageChops.subtract(ImageChops.invert(hole), ImageChops.lighter(avoid, dark_mask(area)))
    base = diffuse(rgb, known)
    return ImageChops.add(base, field_detail(src, area.size, seed), scale=1, offset=-128)


def cast_shadow(img, shape, where, strength=0.85, offset=(4, 6), blur=7):
    """Darken img towards SHADOW under a soft, offset copy of shape, only inside where."""
    sh = ImageChops.offset(grow(shape, 3), *offset).filter(ImageFilter.GaussianBlur(blur))
    sh = ImageChops.multiply(sh.point(lambda v: int(v * strength)), where)
    return Image.composite(Image.new('RGB', img.size, SHADOW), img, sh)


def relight_flipped(orig, omask, flipped, fmask):
    """Scale each row of the flipped letter to the original letter's colour at that
    height, so the M is still bright on top and dark at the bottom."""
    def rows(im, m):
        px, mp = im.load(), m.load()
        out = []
        for y in range(im.height):
            s, n = [0, 0, 0], 0
            for x in range(im.width):
                if mp[x, y] > 128:
                    p = px[x, y]
                    s[0] += p[0]; s[1] += p[1]; s[2] += p[2]; n += 1
            out.append([v / n for v in s] if n else None)
        last = next(r for r in out if r)
        for i, r in enumerate(out):
            out[i] = last = r or last
        return [[sum(w[c] for w in out[max(0, i - 3): i + 4]) / len(out[max(0, i - 3): i + 4])
                 for c in range(3)] for i in range(len(out))]
    ro, rf = rows(orig, omask), rows(flipped, fmask)
    res = Image.new('RGB', flipped.size)
    fp, rp = flipped.load(), res.load()
    for y in range(flipped.height):
        k = [min(2.5, max(0.4, (o + 1) / (f + 1))) for o, f in zip(ro[y], rf[y])]
        for x in range(flipped.width):
            p = fp[x, y]
            rp[x, y] = (min(255, int(p[0] * k[0])), min(255, int(p[1] * k[1])), min(255, int(p[2] * k[2])))
    return res


def w_to_m(src, out):
    box = W_BOX
    area = out.crop(box)
    size = area.size
    letters = letter_mask(area)
    shape = poly_mask(size, W_SHAPE, box)
    w = ImageChops.multiply(letters, shape)
    others = ImageChops.subtract(letters, shape)          # A's foot, border scrollwork
    others_g = grow(others, 4)
    # the W and its shadow on the field
    hole = ImageChops.lighter(grow(w, 3), ImageChops.multiply(dark_mask(area), grow(w, 24)))
    hole = ImageChops.subtract(hole, others_g)
    field = rebuild_field(src, area, hole, others_g)
    # the M: the W's own pixels, flipped (flip about the W's vertical extent, so it
    # keeps the same baseline and cap height)
    bb = w.getbbox()
    wcrop, wm = area.crop(bb), w.crop(bb)
    mf, mmask = wcrop.transpose(Image.FLIP_TOP_BOTTOM), wm.transpose(Image.FLIP_TOP_BOTTOM)
    mrgb = relight_flipped(wcrop, wm, mf, mmask)
    m_full = Image.new('L', size, 0)
    m_full.paste(mmask, bb[:2])
    open_field = ImageChops.subtract(hole, m_full)
    field = cast_shadow(field, m_full, hole)
    new = area.convert('RGB')
    new = Image.composite(field, new, hole.filter(ImageFilter.GaussianBlur(1.5)))
    letter = Image.new('RGB', size)
    letter.paste(mrgb, bb[:2])
    new = Image.composite(letter, new, m_full.filter(ImageFilter.GaussianBlur(0.7)))
    # the A's foot and the scrollwork back on top, untouched
    new = Image.composite(area.convert('RGB'), new, grow(others, 1))
    res = new.convert('RGBA')
    res.putalpha(area.getchannel('A'))
    out.paste(res, box[:2])


def r_to_p(src, out):
    box = R_BOX
    area = out.crop(box)
    size = area.size
    letters = letter_mask(area)
    leg_zone = poly_mask(size, R_LEG, box)
    leg = ImageChops.multiply(letters, leg_zone)
    keep = ImageChops.subtract(letters, leg_zone)       # stem, bowl, and the C beside it
    keep_g = grow(keep, 3)
    hole = ImageChops.lighter(grow(leg, 3), ImageChops.multiply(dark_mask(area), grow(leg, 20)))
    hole = ImageChops.subtract(ImageChops.multiply(hole, grow(leg_zone, 8)), keep_g)
    field = rebuild_field(src, area, hole, keep_g, seed=2)
    field = cast_shadow(field, keep, hole)               # the P's own shadow into the gap
    new = Image.composite(field, area.convert('RGB'), hole.filter(ImageFilter.GaussianBlur(1.5)))
    new = Image.composite(area.convert('RGB'), new, keep)
    res = new.convert('RGBA')
    res.putalpha(area.getchannel('A'))
    out.paste(res, box[:2])


def drop_tm(src, out):
    box = TM_BOX
    area = out.crop(box)
    hole = Image.new('L', area.size, 0)
    ImageDraw.Draw(hole).ellipse((3, 3, area.width - 4, area.height - 4), fill=255)
    field = rebuild_field(src, area, hole, Image.new('L', area.size, 0), seed=3)
    new = Image.composite(field, area.convert('RGB'), hole.filter(ImageFilter.GaussianBlur(1)))
    res = new.convert('RGBA')
    res.putalpha(area.getchannel('A'))
    out.paste(res, box[:2])


def build(src_path):
    src = Image.open(src_path).convert('RGBA')
    out = src.copy()
    w_to_m(src, out)
    r_to_p(src, out)
    drop_tm(src, out)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('src')
    ap.add_argument('out')
    ap.add_argument('--width', type=int, default=600)
    a = ap.parse_args()
    master = build(a.src)
    root, ext = os.path.splitext(a.out)
    master.save(root + '-master' + ext, optimize=True)
    h = round(master.height * a.width / master.width)
    master.resize((a.width, h), Image.LANCZOS).save(a.out, optimize=True)
    print(a.out, (a.width, h))


if __name__ == '__main__':
    main()
