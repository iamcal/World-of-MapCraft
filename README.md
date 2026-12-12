World-of-MapCraft - World of Warcraft Slippy Maps
=================================================

To see the maps in action: https://worldofmapcraft.com/

For an explanation of how it all works: https://www.iamcal.com/world-of-mapcraft/

* `retail/` - the original tools, which build maps from the MPQ archives of
  Cataclysm and Mists of Pandaria-era clients. See `retail/README.md`.
* `forever/` - tools for World of Warcraft Forever, which uses the CASC data
  format. See `forever/README.md`.
* `www/` - the web site:
  * `www/index.html` - the homepage, linking to both versions
  * `www/retail/` - the original maps, at `/retail/`. Old URLs (`/scarlet-monastery/`)
    redirect there.
  * `www/forever/` - the Forever viewer, at `/forever/`. Its tiles aren't in the repo:
    `forever/tile.py` builds them into the docroot.
