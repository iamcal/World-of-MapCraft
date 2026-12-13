// World of MapCraft: Forever. Leaflet viewer over {z}/{y}/{x}.webp tile pyramids
// built by forever/tile.py. maps.json lists the pages, in sidebar order.
//
// URL: <base>/<slug>#<zoom>/<x>/<y>, x and y in full-resolution map pixels.
// <base> comes from the <base href> in index.html, so the site can live in a
// subfolder; the server sends every unknown path to index.html (see .htaccess).

(function () {
	'use strict';

	var GROUPS = {
		world: 'World',
		dungeon: 'Dungeons',
		raid: 'Raids',
		battleground: 'Battlegrounds',
		arena: 'Arenas',
		scenario: 'Scenarios',
		other: 'Other'
	};
	var BASE = new URL(document.baseURI).pathname;   // e.g. "/" or "/forever/"
	var DEFAULT = 'azeroth';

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

	var map = L.map('map', {
		crs: L.CRS.Simple,
		zoomControl: true,
		attributionControl: false,
		zoomSnap: 0.5,
		wheelPxPerZoomLevel: 90
	});

	var pages = {};
	var tileURL = 'tiles/{tiles}/';   // replaced by maps.json's tile_url
	var current = null;
	var layer = null;
	var links = {};

	// map pixel <-> Leaflet latlng: at zoom max_zoom one unit = one pixel
	function toLatLng(p, x, y) {
		var s = Math.pow(2, p.max_zoom);
		return L.latLng(-y / s, x / s);
	}
	function toPixel(p, ll) {
		var s = Math.pow(2, p.max_zoom);
		return [Math.round(ll.lng * s), Math.round(-ll.lat * s)];
	}

	function show(slug, view) {
		var p = pages[slug];
		if (!p) return false;

		if (current !== p) {
			if (layer) map.removeLayer(layer);
			current = p;
			// Drop the last map's limits before moving: applied while the view is still
			// where that map left it, they make Leaflet pan and clamp mid-switch, and that
			// animation fights the fitBounds below, leaving the new map off-centre.
			map.stop();
			map.setMaxBounds(null);
			map.setMinZoom(0);
			map.setMaxZoom(p.max_zoom + 2);
			var bounds = L.latLngBounds(toLatLng(p, 0, p.height), toLatLng(p, p.width, 0));
			// tile_url is a template like https://cdn.../{tiles}/{v}/: v is the tile set's
			// build, so a rebuilt map never picks up stale cached tiles
			var base = tileURL.replace('{tiles}', p.tiles).replace('{v}', p.v);
			layer = L.tileLayer(base + '{z}/{y}/{x}.webp', {
				minZoom: 0,
				maxNativeZoom: p.max_zoom,
				maxZoom: p.max_zoom + 2,
				tileSize: 256,
				noWrap: true,
				bounds: bounds,
				keepBuffer: 4,
				// libvips leaves fully transparent tiles out, and S3 answers for them with
				// an error, so stand in the shared empty tile
				errorTileUrl: 'empty.webp'
			}).addTo(map);
			document.getElementById('map').style.background =
				p.background ? 'rgb(' + p.background.join(',') + ')' : '';

			for (var k in links) links[k].classList.toggle('active', k === slug);
			var extra = (p.levels ? ' &middot; levels ' + p.levels[0] + '&ndash;' + p.levels[1] : '') +
				(p.size ? ' &middot; ' + p.size + ' players' : '');
			document.getElementById('current').innerHTML = '<b>' + esc(p.name) + '</b>' + extra;
			document.title = p.name + ' · World of MapCraft: Forever';

			if (view) map.setView(toLatLng(p, view.x, view.y), view.z, { animate: false });
			else map.fitBounds(bounds, { animate: false });
			// limits last, once the view is already inside them
			map.setMinZoom(Math.max(0, map.getBoundsZoom(bounds, false) - 1));
			map.setMaxBounds(bounds.pad(0.5));
			return true;
		}
		if (view) map.setView(toLatLng(p, view.x, view.y), view.z, { animate: false });
		return true;
	}

	function esc(s) {
		return String(s).replace(/[&<>"]/g, function (c) {
			return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c];
		});
	}

	// --- URL: path picks the map, hash holds the view ---

	function slugFromPath() {
		var path = location.pathname;
		if (path.indexOf(BASE) === 0) path = path.slice(BASE.length);
		return path.replace(/\/+$/, '').split('/')[0];
	}

	function readLocation() {
		var slug = slugFromPath() || DEFAULT;
		var h = location.hash.replace(/^#/, '').split('/');
		var view = null;
		if (h.length >= 3 && !isNaN(h[0]) && h[0] !== '') {
			view = { z: parseFloat(h[0]), x: parseInt(h[1], 10), y: parseInt(h[2], 10) };
		}
		if (!show(slug, view)) {
			show(DEFAULT);
			writeLocation(true);
		}
	}

	function writeLocation(replacePath) {
		if (!current) return;
		var px = toPixel(current, map.getCenter());
		var path = BASE + (current.slug === DEFAULT ? '' : current.slug);
		var url = path + '#' + map.getZoom() + '/' + px[0] + '/' + px[1];
		if (url !== location.pathname + location.hash) {
			history.replaceState(null, '', url);
		}
	}

	map.on('moveend zoomend', function () { writeLocation(); });
	window.addEventListener('popstate', readLocation);

	function go(slug) {
		var path = BASE + (slug === DEFAULT ? '' : slug);
		history.pushState(null, '', path);
		show(slug);
		writeLocation();
	}

	// --- sidebar ---

	function buildList(list) {
		var el = document.getElementById('list');
		var sections = {};
		list.forEach(function (p) {
			var section = sections[p.group];
			if (!section) {
				section = sections[p.group] = document.createElement('section');
				section.innerHTML = '<h2>' + esc(GROUPS[p.group] || p.group) + '</h2>';
				el.appendChild(section);
			}
			var a = document.createElement('a');
			a.href = BASE + (p.slug === DEFAULT ? '' : p.slug);
			a.dataset.search = p.label.toLowerCase();
			var label = esc(p.tag ? p.name : p.label);
			var levels = p.tag ? '<small>' + esc(p.tag).replace('-', '&ndash;') + '</small>' : '';
			a.innerHTML = '<span>' + label + (p.kind === 'new' ? ' <i class="new">new</i>' : '') + '</span>' + levels;
			a.addEventListener('click', function (e) {
				if (e.metaKey || e.ctrlKey || e.shiftKey || e.button) return;
				e.preventDefault();
				document.body.classList.remove('open');
				go(p.slug);
			});
			links[p.slug] = a;
			section.appendChild(a);
		});
	}

	document.getElementById('filter').addEventListener('input', function () {
		var q = this.value.trim().toLowerCase();
		document.querySelectorAll('#list section').forEach(function (sec) {
			var any = false;
			sec.querySelectorAll('a').forEach(function (a) {
				var hit = !q || a.dataset.search.indexOf(q) !== -1;
				a.style.display = hit ? '' : 'none';
				any = any || hit;
			});
			sec.style.display = any ? '' : 'none';
		});
	});

	document.getElementById('toggle').addEventListener('click', function () {
		var open = document.body.classList.toggle('open');
		this.setAttribute('aria-expanded', open);
	});

	fetch('maps.json').then(function (r) { return r.json(); }).then(function (data) {
		if (data.default) DEFAULT = data.default;
		if (data.tile_url) tileURL = data.tile_url;
		data.pages.forEach(function (p) { pages[p.slug] = p; });
		buildList(data.pages);
		readLocation();
	});
})();
