#!/usr/bin/env python3
"""
Step 4: upload tile sets to S3, where the viewer loads them from (config's tile_url).

    python3 upload.py [tiles ...] [--dry-run] [--profile mapcraft]

Each tile set goes to <s3>/<tiles>/<v>/, where v is its version from
www/forever/tilesets.json (its build time), so a rebuilt map gets new URLs and never
meets stale cached tiles. Sets whose version is already there are skipped, so with no
arguments this uploads just what's been rebuilt; naming sets uploads them regardless.
Old versions are left in place: the live site keeps using them until it pulls the new
maps.json.

Uses boto3, with credentials from the named AWS profile (default 'mapcraft').
"""

import argparse
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor

import boto3

HERE = os.path.dirname(os.path.abspath(__file__))
SITE_ROOT = os.environ.get('FOREVER_SITE') or os.path.join(HERE, 'work', 'site')
# public-read: the bucket grants reads per object (by ACL), like the retail tiles
HEADERS = {'ContentType': 'image/webp', 'CacheControl': 'public, max-age=31536000, immutable',
           'ACL': 'public-read'}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('tiles', nargs='*', help='tile sets to upload (default: any not yet uploaded)')
    ap.add_argument('--profile', default='mapcraft')
    ap.add_argument('--dry-run', action='store_true')
    ap.add_argument('--src', default=os.path.join(SITE_ROOT, 'forever', 'tiles'))
    ap.add_argument('--threads', type=int, default=32)
    a = ap.parse_args()

    dest = json.load(open(os.path.join(HERE, 'config.json')))['s3']
    bucket, _, root = dest.removeprefix('s3://').partition('/')
    tilesets = json.load(open(os.path.join(HERE, '..', 'www', 'forever', 'tilesets.json')))
    session = boto3.Session(profile_name=a.profile)
    s3 = session.client('s3', config=boto3.session.Config(max_pool_connections=a.threads))

    total = 0
    for key, ts in tilesets.items():
        if a.tiles and key not in a.tiles:
            continue
        src = os.path.join(a.src, ts['tiles'])
        prefix = f"{root.strip('/')}/{ts['tiles']}/{ts['v']}/"
        if not os.path.isdir(src):
            print(f'{key}: no tiles in {src}', file=sys.stderr)
            continue
        if not a.tiles and s3.list_objects_v2(Bucket=bucket, Prefix=prefix, MaxKeys=1).get('KeyCount'):
            continue
        files = [os.path.relpath(os.path.join(d, f), src)
                 for d, _, fs in os.walk(src) for f in fs if f.endswith('.webp')]
        print(f'{key}: {len(files)} tiles -> s3://{bucket}/{prefix}', flush=True)
        total += len(files)
        if a.dry_run:
            continue
        with ThreadPoolExecutor(a.threads) as pool:
            list(pool.map(lambda f: s3.upload_file(os.path.join(src, f), bucket, prefix + f, ExtraArgs=HEADERS),
                          files))
    print(f'{total} tiles {"to upload" if a.dry_run else "uploaded"}')


if __name__ == '__main__':
    main()
