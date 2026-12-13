var map_config = {
	tileSize	: 256,
	defaultZoom	: 0,
	overZoom	: 1	// extra zoom levels past the most detailed layer (tiles get scaled up)
};

// a 1x1 transparent gif, used for tiles outside a layer's bounds (and for 403s)
var EMPTY_TILE = 'data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7';


//
// Coordinates: a LatLng here is (y, x) in units of tiles of the most zoomed-out
// layer, exactly like the old Google Maps projection (lat = y, lng = x, y grows
// downwards). L.CRS.Simple with the y axis flipped and scaled by the tile size
// makes Leaflet's tile grid line up with the old Google tile grid one-to-one.
//

var WoWCRS = L.extend({}, L.CRS.Simple, {
	transformation: new L.Transformation(map_config.tileSize, 0, map_config.tileSize, 0)
});

// the URL hash holds pixel coords at zoom level 3 (tile units * 256 * 8)
function LatLngToPixels(latLng){
	return [latLng.lng * map_config.tileSize * 8, latLng.lat * map_config.tileSize * 8];
}

function PixelsToLatLng(pxs){
	return L.latLng(pxs[1] / (map_config.tileSize * 8), pxs[0] / (map_config.tileSize * 8));
}


var WoWTileLayer = L.TileLayer.extend({

	getTileUrl: function(coords){

		var zoom = this._getZoomForUrl();
		var z = 1 + ((this.options.numLayers - 2) - zoom);
		var bounds = tiles_config.layers[z];

		if (!bounds) return EMPTY_TILE;
		if (coords.x < 0 || coords.y < 0) return EMPTY_TILE;
		if (bounds[0] < coords.x) return EMPTY_TILE;
		if (bounds[1] < coords.y) return EMPTY_TILE;

		var tx = ""+coords.x;
		var ty = ""+coords.y;
		while (tx.length < 2) tx = "0"+tx;
		while (ty.length < 2) ty = "0"+ty;

		return tiles_config.stem+'tile_z'+z+'_'+tx+'_'+ty+'.png';
	}
});


var map;
var maxZoom;

function initialize(){

	var num_layers = 0;
	for (var i in tiles_config.layers) num_layers++;

	maxZoom = num_layers - 1 + map_config.overZoom;

	var el = document.getElementById('map');
	el.style.backgroundColor = tiles_config.bgcolor;

	// Draw each tile 1px larger so neighbours overlap. At fractional scales (half-step
	// zooms, or display scaling such as 125%) the browser rounds every tile's position
	// on its own, which otherwise leaves hairline seams along tile edges.
	(function () {
		if (L.GridLayer.prototype._seamFix) return;
		L.GridLayer.prototype._seamFix = true;
		var init = L.GridLayer.prototype._initTile;
		L.GridLayer.include({
			_initTile: function (tile) {
				init.call(this, tile);
				var size = this.getTileSize();
				tile.style.width = size.x + 1 + 'px';
				tile.style.height = size.y + 1 + 'px';
			}
		});
	})();

	map = L.map(el, {
		crs: WoWCRS,
		minZoom: 0,
		maxZoom: maxZoom,
		zoomSnap: 1,
		attributionControl: false
	});

	new WoWTileLayer('', {
		numLayers: num_layers,
		tileSize: map_config.tileSize,
		minZoom: 0,
		maxZoom: maxZoom,
		maxNativeZoom: num_layers - 1,
		errorTileUrl: EMPTY_TILE,
		noWrap: true
	}).addTo(map);

	map.setView(L.latLng(tiles_config.center[0], tiles_config.center[1]), map_config.defaultZoom, { animate: false });

	// deal with hash stuff (listener added after the initial view, so a
	// plain page load doesn't write a hash - same as the old version)
	hash_init();
	map.on('moveend', hash_update);
}

function hash_init(){
	if (window.location.hash.split("/").length > 1){
		hash_goto();
		hash_update();
	}
}

function hash_update(){
	var pos = LatLngToPixels(map.getCenter());
	var zoom = map.getZoom();
	hash_set(pos[0], pos[1], zoom);
}

function hash_set(x, y, zoom){
	window.location.replace("#/" + Math.floor(x) + "/" + Math.floor(y) + "/" + zoom + "/");
}

function hash_goto(){

	var coords = window.location.hash.split("/");
	var x = parseInt(coords[1], 10);
	var y = parseInt(coords[2], 10);
	if (isNaN(x) || isNaN(y)) return;

	var zoom = parseInt(coords[3], 10);
	if (isNaN(zoom) || zoom < 0 || zoom > maxZoom){
		zoom = map_config.defaultZoom;
	}

	map.setView(PixelsToLatLng([x, y]), zoom, { reset: true });
}


function sidebar_init(){
	var each = function(sel, fn){ Array.prototype.forEach.call(document.querySelectorAll(sel), fn); };

	document.getElementById('filter').addEventListener('input', function(){
		var q = this.value.trim().toLowerCase();
		each('#list section', function(sec){
			var any = false;
			Array.prototype.forEach.call(sec.querySelectorAll('a'), function(a){
				var hit = !q || a.getAttribute('data-search').indexOf(q) !== -1;
				a.style.display = hit ? '' : 'none';
				any = any || hit;
			});
			sec.style.display = any ? '' : 'none';
		});
	});

	document.getElementById('toggle').addEventListener('click', function(){
		var open = document.body.classList.toggle('open');
		this.setAttribute('aria-expanded', open);
	});

	// every map is its own page: bring the current one into view in the list
	var active = document.querySelector('#list a.active');
	if (active) active.scrollIntoView({ block: 'center' });
}


document.addEventListener('DOMContentLoaded', function(){
	sidebar_init();
	initialize();
});
