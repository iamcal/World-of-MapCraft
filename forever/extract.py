#!/usr/bin/env python3
"""
Step 1: pull the map list and every map's minimap tiles out of CASC.

    python3 extract.py                    # all maps
    python3 extract.py Azeroth Kalimdor   # just these (by Directory or ID)

Writes:
    work/maps.json                         map list from Map.db2, plus tile counts
    work/pngs/<Directory>/map_XX_YY.png    minimap tiles, XX = column, YY = row

Reads from Blizzard's CDN by default (cached in work/cdn), or a local install
with --local /path/to/install.
"""

import argparse
import io
import json
import os
import struct
import sys
import time
from concurrent.futures import ProcessPoolExecutor

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import casc  # noqa: E402
import db2   # noqa: E402

WORK = os.path.join(HERE, 'work')
MAP_DB2 = 1349477            # dbfilesclient/map.db2
PRODUCT = 'wowf'
REGION = 'us'
KEYS = os.path.join(HERE, 'deps', 'tactkeys.txt')

_storage = None
_storage_args = None


def open_storage(args):
    if args['local']:
        c = casc.Casc(args['local'], locale=casc.CASC_LOCALE_ENUS)
    else:
        c = casc.Casc(f"{os.path.join(WORK, 'cdn')}*{PRODUCT}*{REGION}", online=True,
                      locale=casc.CASC_LOCALE_ENUS)
    if os.path.exists(KEYS):
        c.import_keys(KEYS)
    return c


def chunks(data):
    """Iterate (id, payload) over an IFF-style WoW chunked file. IDs are stored reversed."""
    o = 0
    while o + 8 <= len(data):
        cid = data[o:o + 4][::-1].decode('latin-1')
        size, = struct.unpack_from('<I', data, o + 4)
        yield cid, data[o + 8:o + 8 + size]
        o += 8 + size


def minimap_ids(wdt):
    """Return {(x, y): FileDataID} for minimap textures listed in a WDT's MAID chunk."""
    out = {}
    for cid, payload in chunks(wdt):
        if cid == 'MAID':
            # 64x64 entries, row-major (y then x), each 8 uint32 FileDataIDs:
            # root ADT, obj0, obj1, tex0, lod, map texture, map normal, minimap texture
            for i in range(min(4096, len(payload) // 32)):
                fid = struct.unpack_from('<I', payload, i * 32 + 28)[0]
                if fid:
                    out[(i % 64, i // 64)] = fid
    return out


def _init_worker(args):
    global _storage, _storage_args
    _storage_args = args
    _storage = open_storage(args)


def _read_retry(c, fid, tries=4):
    # Parallel workers share CascLib's CDN cache; a worker can catch a file another
    # is still downloading and get ERROR_FILE_CORRUPT (1004). A retry clears it.
    for t in range(tries):
        try:
            return c.read(fid)
        except casc.CascError:
            if t == tries - 1:
                raise
            time.sleep(0.5 * (t + 1))


def _convert(job):
    fid, path = job
    try:
        data = _read_retry(_storage, fid)
        img = Image.open(io.BytesIO(data))
        img.load()
        img = img.convert('RGB')
        tmp = path + '.tmp.png'
        img.save(tmp, optimize=False)
        os.replace(tmp, path)
        return fid, path, None, img.size
    except Exception as e:  # noqa: BLE001 - report and carry on
        return fid, path, str(e), None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('maps', nargs='*', help='Directory names or IDs (default: all)')
    ap.add_argument('--local', help='path to a local install instead of the CDN')
    ap.add_argument('-j', '--jobs', type=int, default=16)
    ap.add_argument('--force', action='store_true', help='re-extract existing PNGs')
    a = ap.parse_args()
    args = {'local': a.local}

    os.makedirs(WORK, exist_ok=True)
    c = open_storage(args)
    maps = db2.table(c.read(MAP_DB2), 'Map')
    want = set(a.maps)

    jobs = []
    summary = []
    for m in maps:
        if want and m['Directory'] not in want and str(m['ID']) not in want:
            continue
        entry = {k: m[k] for k in ('ID', 'Directory', 'MapName', 'InstanceType', 'ExpansionID',
                                   'MaxPlayers', 'WdtFileDataID', 'ParentMapID')}
        entry['tiles'] = 0
        summary.append(entry)
        if not m['WdtFileDataID']:
            continue
        wdt = c.try_read(m['WdtFileDataID'])
        if wdt is None:
            entry['error'] = 'WDT not readable'
            continue
        tiles = minimap_ids(wdt)
        entry['tiles'] = len(tiles)
        if tiles:
            xs = [x for x, _ in tiles]
            ys = [y for _, y in tiles]
            entry['bounds'] = [min(xs), min(ys), max(xs), max(ys)]
        outdir = os.path.join(WORK, 'pngs', m['Directory'])
        os.makedirs(outdir, exist_ok=True)
        for (x, y), fid in tiles.items():
            path = os.path.join(outdir, f'map_{x:02d}_{y:02d}.png')
            if a.force or not os.path.exists(path):
                jobs.append((fid, path))
        print(f"{m['ID']:>5} {m['Directory']:<24} {m['MapName']:<40} {len(tiles):>5} tiles")
    c.close()

    # merge into any existing maps.json, so partial runs don't lose other maps
    mj = os.path.join(WORK, 'maps.json')
    existing = {}
    if os.path.exists(mj):
        existing = {e['ID']: e for e in json.load(open(mj))}
    for e in summary:
        existing[e['ID']] = e
    json.dump(sorted(existing.values(), key=lambda e: e['ID']), open(mj, 'w'), indent=1)

    print(f'{len(jobs)} tiles to extract')
    t0 = time.time()
    failed = []
    sizes = {}
    with ProcessPoolExecutor(a.jobs, initializer=_init_worker, initargs=(args,)) as pool:
        for n, (fid, path, err, size) in enumerate(pool.map(_convert, jobs, chunksize=8), 1):
            if err:
                failed.append((fid, path))
            else:
                sizes[size] = sizes.get(size, 0) + 1
            if n % 1000 == 0:
                print(f'  {n}/{len(jobs)} ({time.time() - t0:.0f}s)')

    # whatever still failed, try once more in this process, one at a time
    errors = 0
    if failed:
        print(f'retrying {len(failed)} tiles serially')
        _init_worker(args)
        for job in failed:
            fid, path, err, size = _convert(job)
            if err:
                errors += 1
                print(f'  {fid} -> {path}: {err}', file=sys.stderr)
            else:
                sizes[size] = sizes.get(size, 0) + 1
    print(f'done in {time.time() - t0:.0f}s, {errors} errors, tile sizes {sizes}')


if __name__ == '__main__':
    main()
