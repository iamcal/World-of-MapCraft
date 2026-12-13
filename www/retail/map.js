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

		var cfg = this.options.cfg;
		var zoom = this._getZoomForUrl();
		var z = 1 + ((this.options.numLayers - 2) - zoom);
		var bounds = cfg.layers[z];

		if (!bounds) return EMPTY_TILE;
		if (coords.x < 0 || coords.y < 0) return EMPTY_TILE;
		if (bounds[0] < coords.x) return EMPTY_TILE;
		if (bounds[1] < coords.y) return EMPTY_TILE;

		var tx = ""+coords.x;
		var ty = ""+coords.y;
		while (tx.length < 2) tx = "0"+tx;
		while (ty.length < 2) ty = "0"+ty;

		return cfg.stem+'tile_z'+z+'_'+tx+'_'+ty+'.png';
	}
});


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


//
// Every map's settings come with the page (MAPS, from index.php), so switching maps
// swaps the tile layer in place and updates the URL with pushState - no reload, and
// the sidebar stays where it is. /retail/<map>/ still loads directly, through PHP.
//

var map;
var layer = null;
var current = null;
var maxZoom;
var switching = false;	// a map switch moves the view: don't write a hash for that

function url_for(slug){
	return slug == '_' ? '/retail/' : '/retail/' + slug + '/';
}

function slug_from_path(){
	var m = window.location.pathname.match(/^\/retail\/([^\/]+)\//);
	var slug = m ? decodeURIComponent(m[1]) : '_';
	return MAPS[slug] ? slug : '_';
}

function initialize(){
	map = L.map('map', {
		crs: WoWCRS,
		minZoom: 0,
		zoomSnap: 1,
		attributionControl: false
	});
	map.on('moveend', function(){ if (!switching) hash_update(); });

	show(CURRENT);

	// a hash in the URL on load (an old link, or a shared position): go there
	hash_init();

	window.addEventListener('popstate', function(){
		show(slug_from_path());
		if (window.location.hash.split("/").length > 1) hash_goto();
	});
}

function show(slug){
	var cfg = MAPS[slug];
	if (!cfg) return;
	current = slug;

	var num_layers = 0;
	for (var i in cfg.layers) num_layers++;
	maxZoom = num_layers - 1 + map_config.overZoom;

	// ignore view changes for the whole switch, including the end of a pan or zoom
	// still gliding from the last map (which would write its position to the new URL)
	switching = true;
	map.stop();
	if (layer) map.removeLayer(layer);
	document.getElementById('map').style.backgroundColor = cfg.bgcolor;

	map.setMaxZoom(maxZoom);
	map.setView(L.latLng(cfg.center[0], cfg.center[1]), map_config.defaultZoom, { animate: false });

	layer = new WoWTileLayer('', {
		cfg: cfg,
		numLayers: num_layers,
		tileSize: map_config.tileSize,
		minZoom: 0,
		maxZoom: maxZoom,
		maxNativeZoom: num_layers - 1,
		errorTileUrl: EMPTY_TILE,
		noWrap: true
	}).addTo(map);

	// the sidebar, header and title follow
	Array.prototype.forEach.call(document.querySelectorAll('#list a'), function(a){
		a.classList.toggle('active', a.getAttribute('data-slug') == slug);
	});
	var cur = document.getElementById('current');
	cur.innerHTML = '';
	if (cfg.name){
		var b = document.createElement('b');
		b.textContent = cfg.name;
		cur.appendChild(b);
	}
	document.title = (cfg.name ? cfg.name + ' - ' : '') + 'World of MapCraft';
	setTimeout(function(){ switching = false; }, 0);
}

function go(slug){
	if (slug == current) return;
	history.pushState(null, '', url_for(slug));
	show(slug);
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
	history.replaceState(null, '', url_for(current) + "#/" + Math.floor(x) + "/" + Math.floor(y) + "/" + zoom + "/");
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

	each('#list a', function(a){
		a.addEventListener('click', function(e){
			if (e.metaKey || e.ctrlKey || e.shiftKey || e.button) return;	// new tab etc.
			e.preventDefault();
			document.body.classList.remove('open');
			go(a.getAttribute('data-slug'));
		});
	});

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

	// on load, bring the current map into view in the list
	var active = document.querySelector('#list a.active');
	if (active) active.scrollIntoView({ block: 'center' });
}


document.addEventListener('DOMContentLoaded', function(){
	sidebar_init();
	initialize();
});
