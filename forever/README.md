# World of MapCraft: World of Warcraft Forever

Tools to build slippy maps from a World of Warcraft Forever client. Forever stores
its data in Blizzard's CASC format, not the MPQ archives the original (`../retail`)
tools read. So these tools pull files out with [CascLib](https://github.com/ladislav-zezula/CascLib)
and convert them with Python and libvips.


## Requirements

Tested on Ubuntu 26.04.

    sudo apt-get install -y build-essential cmake zlib1g-dev libvips-tools python3-pip python3-venv

You also need Python 3 with Pillow (`python3-pil`, already on Ubuntu). Pillow reads BLP
textures directly, so BLPConverter isn't needed any more.

Leave room for the game data (the client is tens of GB) plus the extracted and built
tiles.


## Building CascLib

CascLib is built inside this folder, under `deps/` (gitignored):

    cd forever
    mkdir -p deps && cd deps
    git clone https://github.com/ladislav-zezula/CascLib.git
    cd CascLib
    cmake -B build -DCMAKE_BUILD_TYPE=Release \
        -DCASC_BUILD_SHARED_LIB=ON -DCASC_BUILD_STATIC_LIB=ON \
        -DCMAKE_POLICY_VERSION_MINIMUM=3.5
    cmake --build build -j$(nproc)

`-DCMAKE_POLICY_VERSION_MINIMUM=3.5` is needed with CMake 4, which refuses CascLib's old
`cmake_minimum_required`. The result is `deps/CascLib/build/libcasc.so`, which
`casc.py` loads by default. Set `$CASCLIB_PATH` to use a library somewhere else.

Last built from CascLib commit `52f2edc` (2026-12-11).


## Listfile and encryption keys

Modern clients mostly identify files by numeric FileDataID, not by name. The community
listfile maps IDs to names, and the TACT key list decrypts encrypted files:

    cd forever/deps
    curl -sSLo listfile.csv https://github.com/wowdev/wow-listfile/releases/latest/download/community-listfile.csv
    curl -sSLo tactkeys.txt https://raw.githubusercontent.com/wowdev/TACTKeys/master/WoW.txt

The listfile may not cover files that are new in Forever. The pipeline finds minimap
tiles through each map's WDT file and the map list (`Map.db2`), so it doesn't depend
on names.


## Game data

You don't need a copy of the client. `extract.py` reads straight from Blizzard's
public CDN, the same way the launcher does, using product `wowf` (region `us`).
CascLib caches what it downloads in `work/cdn/`. It fetches whole CDN archives, so
the first run downloads several GB; later runs use the cache.

The CDN only serves the current build. This was first built from:

    wowf 1.60.1.71346   build config c92e92629e8cc3b3e5c28db0b6429cc4

To check what's live: `curl http://us.patch.battle.net:1119/wowf/versions`

To read a local install instead, pass `--local /path/to/install` (the folder holding
`.build.info` and `Data/`).


## Building the maps

    cd forever
    python3 extract.py          # map list + terrain minimap tiles -> work/maps.json, work/pngs/
    python3 compose.py --auto   # dungeons: WMO minimaps over terrain -> work/flats/
    python3 tile.py             # tile pyramids -> $FOREVER_SITE/forever/tiles/;
                                #   maps.json + tilesets.json -> ../www/forever/
    python3 upload.py           # new tile sets -> S3 (cdn.iamcal.com/mapcraft/forever/)
    ./deploy.sh                 # copy the site (../www/) to the docroot, beside the tiles

The docroot is `$FOREVER_SITE` (the web server's document root, with the Forever
viewer at `forever/` and the review pages at `review/`); unset, everything goes to
`work/site/`. `deploy.sh` also takes the docroot as its argument.

The viewer loads its tiles from S3, through `cdn.iamcal.com` (config's `tile_url` and
`s3`), not from the docroot: the local tiles are for the review and preview pages, and
for `upload.py` to copy. Each tile set's URL includes its version `v` (its build time,
from `tilesets.json`), so a rebuilt map gets fresh URLs and the CDN never serves stale
tiles. `upload.py` uploads every set whose version isn't on S3 yet (or the sets named),
as public-read `image/webp` with a year-long immutable cache header (the bucket grants
reads per object, by ACL), using boto3 and the AWS profile `mapcraft`, whose policy
needs `s3:PutObject`, `s3:PutObjectAcl` and `s3:ListBucket` on the prefix. Old versions stay put: the live site uses them until it pulls the new
`maps.json`. `maps.json` (the viewer's page list) and `tilesets.json` (what's been
built) are committed, so publishing a map is: build, upload, commit, pull.

`extract.py` and `tile.py` take map names (`Directory` or ID) to work on just those,
e.g. `python3 tile.py 36 azeroth`. `tile.py --index-only` rewrites `maps.json` from
`config.json` without rebuilding tiles. `tile.py -o DIR` writes the tiles somewhere other
than the docroot.

### Terrain

- **Map list.** `Map.db2` (FileDataID 1349477) is read with `db2.py`, a small WDC5
  reader. DB2 files don't name their fields. The `Map` layout in `db2.py` was matched
  against known WDT FileDataIDs, and differs from Classic's.
- **Minimap tiles.** Each map's WDT has a `MAID` chunk listing the FileDataIDs of its
  64x64 grid of terrain files. The eighth ID in each entry is the minimap texture.
  These are 512x512 BLPs in this build, double the 256px of the original site. Pillow
  decodes them. Tiles go to `work/pngs/<Directory>/map_XX_YY.png`, where XX is the
  column and YY the row.
- **Placeholder tiles.** Tiles that are at least 97% one colour are dropped: the grey
  "no terrain" fill, black void, open ocean. The old pipeline culled these by hand.

### Buildings and dungeons (WMOs)

Most dungeons are WMOs (world map objects), wholly or partly. Each WMO group has its
own minimap tiles, `world/minimaps/wmo/<path>/<wmo>_<GGG>_<XX>_<YY>.blp`. They aren't
referenced by FileDataID anywhere, so they're found by name through the community
listfile. WMOs that are new in Forever (Stormwind, Ironforge, Blackrock Depths...)
appear there under `world/wmo/autogen-names/`.

- `wmo.py` flattens one WMO. Each group's tiles sit on a 256px grid from the
  bottom-left corner of the group's bounding box (the root file's `MOGI` chunk), at
  1.993 px per yard (from the old `wmo_build.php`). Edge tiles are cropped, so sizes
  vary. Groups are drawn lowest first. `--labels` outlines and numbers the groups.
  Outdoor groups (flag `0x8`) have no WMO minimap; the terrain shows them.
  The listfile's tile names come from retail, and Forever reshaped some groups, so a
  group's tiles can overrun its box. Tile sets more than one tile larger than the box
  are clipped to it (this fixed Blackfathom Deeps), unless the filter says `clip: false`.
  Forever also dropped groups from some retail WMOs, which renumbered every group after
  them while the tiles kept their retail numbers: Stratholme lost seven around group
  32, so from there each group's tiles are named for the group seven higher (the tile
  sizes give it away: box 33 fits tile set 40, box 44 fits 51, and so on). The filter's
  `tile_shift` fixes that. `WMOMinimapTexture.db2` doesn't help: it carries the same
  retail numbering.
- `placements.py` lists the WMOs a map places: `MODF` chunks in each terrain tile's
  `obj0` file, or in the WDT for maps with no terrain.
- `compose.py` draws a map's placed WMOs over its terrain (scaled up to WMO
  resolution), cropped to the WMOs plus a margin. Each WMO is rotated `yaw - 90`
  degrees anticlockwise about its origin. That was checked against Stormwind, whose
  outline is baked into the Elwynn terrain minimap: the other candidates visibly
  double up. `--auto` composes every dungeon and raid, and every map with no
  terrain.

### Assembly (`tile.py` and `config.json`)

`tile.py` uses a map's composed image if there is one, otherwise its terrain tiles. It
cuts 256px WebP tiles in `{z}/{y}/{x}` layout (`dzsave --layout google`) into
`tiles/<map ID>/`. `config.json` holds the editorial choices:

- `maps`: per map ID. `hide` keeps it out of the list but still reachable by URL;
  also `name`/`type` overrides, terrain `cull` lists and `compose` options (`terrain`,
  `margin`, `only_wmo`, and `pack`, which arranges a dungeon's buildings in a compact
  grid when they're far apart in the world; `"pack": "corners"` instead puts up to four
  buildings' origins on the corners of the smallest rectangle where none overlap, which
  for Scarlet Monastery lines up the four copies of the entrance lobby).
- More `compose` options:
  - `parts`: a list of option sets, each composed on its own and laid out side by side.
    Used for floors that stack in the world (Shadowfang Keep, Sunken Temple, Blackrock
    Spire), and for outdoor next to indoor (Hyjal, Blackmaw Hold, Dalaran and its sewers).
    A part can also give its own `crop`, then a `mask`: a polygon `[[x, y], ...]` in
    the part's pixels (after its crop) that it is cut to. Hyjal's outdoor part uses one.
    `gap` sets the space between parts (default 120px).
  - `layers`: option sets composed in the same frame and stacked, first at the bottom.
    A layer's `mask` polygon is in the coordinates of the whole unmasked stack, trimmed
    to its content, so it can be traced on a render of the plain map. The Hall of Thanes
    uses this to cut the green valley (group 14) down to the band along its path.
  - `groups`: `{"<path substring>": filter}`, where a filter picks a model's groups by
    `only` / `exclude` (group indices), `base: [lo, hi]` (floor height), `top` / `above`
    (ceiling height) and `indoor` (drop outdoor-flagged groups such as bramble canopies
    and city streets). `also` lists groups to keep whatever the other rules say (Lower
    Blackrock Spire takes group 69, a room that sits just above its floor band).
    `under` lists groups to draw beneath all the others, and `under_radius` trims them
    to that many pixels around the rest. `clip: false` turns off the tile clipping
    described above. `tile_shift: [[from, add], ...]` makes group i >= from use the
    tiles named for group i + add (Stratholme: `[[32, 7]]`). An empty substring applies the filter to every model.
  - `wmo_alpha: 0`: draw the terrain only; the models still decide the area.
  - `bounds` / `region`: world rectangles `[x0, z0, x1, z1]`. `bounds` limits which
    placements count; `region` also fixes the terrain area.
  - `inset`: other views of the same map shrunk into a box beneath the composed map:
    `[{"opts": {...}, "crop": [x0, y0, x1, y1], "box": [x0, y0, x1, y1]}]`. `opts` is
    composed uncropped, so `crop` is in that view's full frame; the result is scaled to
    fit `box`, aspect kept. `box` is relative to the top-left of the map's content.
  - `add`: WMOs the map doesn't place, drawn in anyway:
    `[{"wmo": "<path>", "yaw": deg, "at": [x, y]}]`, turned as a placement at that yaw
    would be, top-left at `at` (relative to the map's content; may be negative, and the
    image grows to fit). The Deadmines uses both: the cove has no minimap texture (its
    outdoor groups have none, and the terrain is a hole there), so the terrain around it
    is an inset between the mine and the far tunnel, and the tunnels outside the instance
    (`az_deadmines_a`, which only the continent places, at the mine's yaw) sit above it.
- `variants`: one map composed several ways, each with its own tiles and page.
  Lower/Upper Blackrock Spire are both map 229, and Undercity and Ironforge come out of
  the Eastern Kingdoms (map 0). A dungeon entry picks one with `"variant"`; a variant
  with `name` and `type` is listed by itself.
- `terrain_from`: build a map from another map's terrain tiles in an x/y range. The
  Drowned City's island is fuller on the Eastern Kingdoms map than on its own.
- Clean-up before tiling, per map, applied in this order:
  - `crop`: `[x0, y0, x1, y1]` in the source image's pixels (done with vips, so even
    Hyjal's 43599px source is fine).
  - `key`: `[{"color": [r,g,b], "tolerance": 6, "radius": 12}]`. Big solid patches of a
    colour become transparent, while scattered matching pixels inside real artwork
    survive. `radius: 0` keys every matching pixel, for placeholder colour that also
    runs in thin seams between rooms (Dalaran's sewers, Alcaz Prison).
  - `erase`: shapes to blank out, in pixels after the crop: rectangles
    `[x0, y0, x1, y1]`, or polygons `[[x, y], [x, y], ...]` (Warsong Gulch's diagonal
    corners).
  - `despeckle`: drop isolated bits of content smaller than this many pixels (stray
    placeholder specks).
  - `trim`: shrink to the content, leaving this many px of padding.
  - `background`: the colour shown behind the map.
  `defaults` applies to every map. It keys out the three greys the game uses for
  unfinished terrain, trims to 64px, and uses a black background. A map's own `key`
  adds to the default list.
  `python3 preview.py <slug>` renders a built map with a pixel grid for choosing crops;
  `--source <name>` renders `work/flats/<name>.png` instead; `--sheet` makes a contact
  sheet of several maps. `python3 review.py` writes a before/after page for every listed
  map to `$FOREVER_SITE/review/`. `tile.py` refreshes the cards of whatever it
  builds, and each card shows when that map was last built.
- `hide_other`: leave maps that aren't on the curated lists out of the sidebar.
- `composites`: maps made by joining several terrain grids. `azeroth` is Kalimdor plus
  the Eastern Kingdoms, offset by (26, -7) tiles, over the minimaps' deep-ocean colour.
- `world_order`: the sidebar order of the World maps after the composites (Azeroth);
  world maps not listed follow by name.
- `dungeons`: the dungeon list in display order, with level ranges, from Wowhead's WoW
  Forever dungeon overview. Scarlet Monastery and Maraudon wings are merged.

Each list entry gets a URL slug: lowercase, parentheticals dropped, a possessive `'s`
keeps its s, and other runs of punctuation and spaces become one dash. So
`Temple of Atal'Hakkar (Sunken Temple)` becomes `temple-of-atal-hakkar` and
`Shaper's Terrace` becomes `shapers-terrace`. A `slug` in the config overrides it.

### Viewer

`../www/forever/` holds a Leaflet viewer with a local copy of Leaflet 1.9.4. Pages are paths
(`/forever/the-hall-of-thanes`), with the view in the hash (`#<zoom>/<x>/<y>`, in
full-resolution pixels). `www/forever/.htaccess` sends those paths to `index.html`. Tiles
libvips skipped (fully transparent) aren't on S3, so the viewer shows the shared
`empty.webp` for any tile that fails to load. It's set up
for `/forever/`; to serve it from somewhere else, change `<base href>` in its
`index.html` and `RewriteBase` in its `.htaccess`.

The header logo, `www/forever/img/logo.webp`, is the World of Warcraft logo edited to
read MAPCRAFT, made by `logo.py`. The W is turned upside down into the M, re-lit row
by row so it's still bright on top, set on the other letters' baseline, and its serif
faces recoloured to match the other letters' (dark orange triangles on the feet, bright
top faces). The R loses its leg to become a P, its bowl closed with a new underside, and
the (R) mark goes. Each change removes the letter and its shadow, rebuilds the blue field behind it
(colour spread in from around the hole, plus mottling from a clean stretch of field)
and casts a fresh shadow from the new shape. The source is the 1200px transparent
`WoWlogo.png` from the Warcraft wiki, saved as `deps/WoWlogo.png` (not in the repo):

    python3 logo.py deps/WoWlogo.png work/logo.png --width 600
    vips copy work/logo.png '../www/forever/img/logo.webp[Q=90,alpha_q=100,smart_subsample]'

Beside it, `www/forever/img/forever.webp` is the word FOREVER, with the flourish under
its R, cut out of the World of Warcraft Forever logo onto transparency. It was a one-off
cut from a 496px thumbnail of that logo (light letter faces kept, the ring and disc
behind them removed, the shape grown out to the letters' outlines), so there's no
script for it; the full-size cut is `work/forever-text.png`.

Two Leaflet fixes live in `app.js` and `style.css` (and the same in retail's `map.js`
and `style.css`):

- Seams. Leaflet 1.9 blends tiles with `mix-blend-mode: plus-lighter`, which adds the
  colours wherever tiles overlap and drew bright lines along tile edges at fractional
  scales (half-step zooms, display scaling, zooming past the last native level). The
  stylesheet sets the blend back to normal, and the viewer draws each tile 1px oversize
  so neighbours overlap instead of leaving hairline gaps.
- Switching maps. The old map's pan and zoom limits are cleared before the view moves,
  and the new ones set after it. Set while the view was still where the old map left
  it, they made Leaflet start an animated pan that fought the re-centring.

Script and stylesheet links carry a `?v=` number; bump it when changing them so
browsers don't keep a stale copy.

