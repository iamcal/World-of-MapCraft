#!/bin/bash
# Copy the web site (the repo's www/: homepage, retail/ and forever/) to a docroot:
# the argument, else $FOREVER_SITE, else forever/work/site.
# The Forever tiles are written straight into <docroot>/forever/tiles by tile.py (the
# review pages use them; the viewer loads the copies on S3), so they're left alone here.
set -e
cd "$(dirname "$0")/.."
DEST=${1:-${FOREVER_SITE:-forever/work/site}}
mkdir -p "$DEST"
rsync -a --exclude '/forever/tiles/' www/ "$DEST/"
echo "deployed www/ to $DEST"
