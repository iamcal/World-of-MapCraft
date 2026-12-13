#!/bin/bash
# Copy the web site (the repo's www/: homepage, retail/ and forever/) to a docroot:
# the argument, else $FOREVER_SITE, else forever/work/site.
# The Forever tiles, maps.json and tilesets.json are written straight into
# <docroot>/forever by tile.py, so they're left alone here.
set -e
cd "$(dirname "$0")/.."
DEST=${1:-${FOREVER_SITE:-forever/work/site}}
mkdir -p "$DEST"
rsync -a --exclude '/forever/tiles/' --exclude '/forever/maps.json' --exclude '/forever/tilesets.json' \
	www/ "$DEST/"
echo "deployed www/ to $DEST"
