"""WMO placements (MODF) for a map, from each terrain tile's obj0 file.

    python3 placements.py DeadminesInstance
"""
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from extract import chunks, open_storage, MAP_DB2   # noqa: E402
import db2   # noqa: E402

TILE_YARDS = 1600 / 3          # one terrain tile is 533.33 yards


def placements(c, wdt_fid):
    """Return {uniqueId: dict} of WMOs placed on a map. Positions are in placement
    space: pos[0] runs east (terrain grid column), pos[2] south (grid row), both
    0..64*TILE_YARDS; pos[1] is height. A WMO-only map (no terrain) places its one
    WMO in the WDT itself."""
    wdt = c.try_read(wdt_fid)
    out = {}
    if wdt is None:          # a few test maps list WDTs that aren't in the build
        return out

    def parse_modf(q, names=None):
        for k in range(len(q) // 64):
            nid, uid, px, py, pz, rx, ry, rz = struct.unpack_from('<II3f3f', q, k * 64)
            ext = struct.unpack_from('<6f', q, k * 64 + 32)
            fl, ds, ns, sc = struct.unpack_from('<4H', q, k * 64 + 56)
            fid = nid if fl & 0x8 else (names[nid] if names else None)
            out[uid] = {'fid': fid, 'flags': fl, 'pos': (px, py, pz), 'rot': (rx, ry, rz),
                        'extents': ext, 'doodad_set': ds, 'scale': sc / 1024 if sc else 1.0}

    wch = list(chunks(wdt))
    for cid, p in wch:
        if cid == 'MODF':
            parse_modf(p)
        if cid == 'MAID':
            for i in range(4096):
                obj0 = struct.unpack_from('<I', p, i * 32 + 4)[0]
                if obj0:
                    d = c.try_read(obj0)
                    for cid2, q in chunks(d or b''):
                        if cid2 == 'MODF':
                            parse_modf(q)
    return out


if __name__ == '__main__':
    import wmo
    c = open_storage({'local': None})
    maps = {m['Directory']: m for m in db2.table(c.read(MAP_DB2), 'Map')}
    names = {v: k for k, v in wmo.listfile().items()}
    m = maps[sys.argv[1]] if sys.argv[1] in maps else {str(v['ID']): v for v in maps.values()}[sys.argv[1]]
    by = {}
    for uid, p in placements(c, m['WdtFileDataID']).items():
        by.setdefault(p['fid'], []).append(p)
    for fid, ps in sorted(by.items(), key=lambda kv: -len(kv[1])):
        p = ps[0]
        print(f"{len(ps):3d}x {fid} {names.get(fid, '?')}  e.g. pos {[round(v) for v in p['pos']]} yaw {p['rot'][1]:.1f}")
