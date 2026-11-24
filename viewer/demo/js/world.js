/* world.js: the map of Argo Harbor (plan 6.5, 9.2, 9.3, 9.4).

   The map is drawn by one function from one plain state object. Nothing else decides what is on the map.

   ARGO.world.render(state, {animate})   draws exactly this state. With animate (and not ?static=1) the camera
                                         glides there; the end picture is the same as without animate.
   The state (every field is optional):
     camera:   {whole: true}               the whole map (the default)
               {fit: ["NLRTM", "TRALI"]}   the closest whole-number zoom that shows these ports
               {fit: [...], routes: [["NLRTM", "TRALI"]]}   and these sea paths too (the short tour)
     at:       "REQ-01539"     the fleet is drawn as it was at this email (default: the first email)
     ports:    {NLRTM: "load", TRALI: "discharge", TNSFA: "normal"}
               load gets a green L flag, discharge a checked D flag. Every port named here gets a name label.
     closed:   ["EGALY"]       red and white barrier (use ARGO.world.closedAt(rid) for the closures of the news)
     badges:   {"AB-07": "A", "AB-10": "B"}   letter badges A to H and X on ships
     dim:      "others" (every ship without a badge) or ["AB-01", ...]. Busy ships are always dim unless badged.
     crossed:  ["AB-07"]       a red cross on the ship (removed by a note)
     cursors:  [{ship: "AB-04", system: "filter"}]   one or two; colour by system, or give color: "--teal"
     routes:   [{from: "TRNEM", to: "NLRTM", kind: "empty"}, {from: "NLRTM", to: "TRALI", kind: "loaded"}]
               dotted, along the sea path. empty = grey dots, loaded = white dots
     selected: {ship: "AB-04"} or {port: "NLRTM"}   a gold frame
     hide:     ["AB-04"]       ships not drawn (for example while they sail)

   Animation on top (all end in a static picture; with ?static=1 they finish at once):
     ARGO.world.sail(ship, ["TRNEM", "NLRTM", "TRALI"]) -> Promise. The ship leaves its spot and sails along the
       sea paths (1.2 to 3 s), then the promise resolves. The state is not changed: the caller then renders the
       next state (for example the fleet of the next email). With ?static=1 or reduced motion it resolves at once.
     With animate, a new cursor glides in from the top of the map (0.6 s), and a barrier that comes or goes
       blinks first (0.9 s).
     ARGO.world.stop()   ends every animation now (a sail promise resolves) and draws the static picture.
     ARGO.world.busy()   true while something moves (camera, ship, cursor, barrier).
     ARGO.world.start()  starts the slow sea shimmer and bobbing (twice a second). Never with ?static=1 or
       reduced motion.
   Every frame-driven animation runs on one frame clock (nextFrame): the browser's frame timer, or with
   ?frames=timer a plain 16 ms timer (headless Chrome with virtual time runs timers but no frames; the
   animation check ?animtest=1 needs that). Nothing else differs between the two.
   For the animation check: ARGO.world.paints() counts map redraws; ARGO.world.pixels() is a short hash of the
   map picture, drawn with the shimmer frame fixed at 0.

   Two ports in one map cell (Aliaga and Nemrut Bay) that both get a label share one label: "Aliaga / Nemrut Bay".

   Questions to the data:
     ARGO.world.fleetAt(rid)  -> {ship: {port, free, busy}}   where each ship is free (the fleet table Argo sees)
     ARGO.world.closedAt(rid) -> ["EGALY"]                     ports closed by public news at that email
     ARGO.world.path(a, b)    -> [[x, y], ...]                 sea path from dock to dock (cached)
     ARGO.world.checkPaths()  -> {pairs, missing}              every pair the stream needs has a sea path
     ARGO.world.screenOf(code) -> {x, y}   where a port is in the map box, for the camera the last render asked for
     ARGO.world.cursorColor(system) -> "--gold"   the colour of the cursor of a system
   Mouse: ARGO.world.hitTest(x, y) -> {kind: "ship" | "port", id} or null. Hover shows a gold frame and the port
     name; a click opens a card (ship or port). ARGO.world.hooks.hover / .pick (functions of hit) let ui.js listen;
     if hooks.pick returns true, no card opens. ARGO.world.light(shipId) lights a ship from outside (table row).
*/
var ARGO = window.ARGO || (window.ARGO = {});
ARGO.data = window.ARGO_DEMO;
ARGO.map = window.ARGO_MAP;

ARGO.world = (function () {
  'use strict';
  var D = ARGO.data, M = ARGO.map, W = M.w, H = M.h;
  var ZOOMS = [1, 2, 3, 4, 6, 8];                // screen pixels per map cell, always whole numbers
  var ORDER = Object.keys(D.requests), POS = {};  // the stream emails in order
  ORDER.forEach(function (rid, i) { POS[rid] = i; });
  var CURSOR_COLORS = { filter: '--gold', calc: '--grey', reads: '--teal', once: '--paper', replay: '--right', noreplay: '--orange' };

  // ---------- the land mask (row 0 is north; runs take turns: sea, land, sea, ...) ----------
  var land = new Uint8Array(W * H);
  (function () {
    var i = 0, isLand = 0;
    M.land_runs.forEach(function (n) { if (isLand) land.fill(1, i, i + n); i += n; isLand ^= 1; });
  })();
  function isSea(x, y) { return x >= 0 && y >= 0 && x < W && y < H && !land[y * W + x]; }
  function latOfRow(y) {
    var yM = M.y_top - (y + 0.5) * M.step;
    return (2 * Math.atan(Math.exp(yM * Math.PI / 180)) - Math.PI / 2) * 180 / Math.PI;
  }
  function hash(a, b) { var h = (a * 374761393 + b * 668265263) | 0; h = (h ^ (h >>> 13)) * 1274126177 | 0; return (h ^ (h >>> 16)) >>> 0; }

  // ---------- dates ----------
  var DAYS = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
  var MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  function fmtDay(iso) { var d = new Date(iso); return DAYS[d.getUTCDay()] + ' ' + d.getUTCDate() + ' ' + MONTHS[d.getUTCMonth()]; }

  // ---------- questions to the data ----------
  var fleetCache = {};
  function fleetAt(rid) {
    rid = rid || ORDER[0];
    if (fleetCache[rid]) return fleetCache[rid];
    var idx = POS[rid], now = new Date(D.requests[rid].t), pos = {};
    Object.keys(D.fleet.start).forEach(function (s) { pos[s] = D.fleet.start[s].slice(); });
    D.fleet.changes.forEach(function (c) {
      if (POS[c.at] > idx) return;
      if (c.port === null) delete pos[c.ship]; else pos[c.ship] = [c.port, c.free];
    });
    var out = {};
    Object.keys(pos).sort().forEach(function (s) {
      out[s] = { port: pos[s][0], free: pos[s][1], busy: new Date(pos[s][1]) > now };
    });
    return (fleetCache[rid] = out);
  }
  function closedAt(rid) {
    var now = new Date(D.requests[rid || ORDER[0]].t), closed = {};
    D.events.forEach(function (e) {
      if (!e.public || new Date(e.date) > now) return;
      if (e.effect.port_closed) closed[e.effect.port_closed] = true;
      if (e.effect.port_open) delete closed[e.effect.port_open];
    });
    return Object.keys(closed).sort();
  }

  // ---------- sea paths: A* from dock to dock, 8 neighbours, no diagonal between two land cells ----------
  var pathCache = {}, warned = {};
  var gCost = new Float64Array(W * H), seen = new Int32Array(W * H), done = new Int32Array(W * H), came = new Int32Array(W * H), stamp = 0;
  var STEPS = [[1, 0], [-1, 0], [0, 1], [0, -1], [1, 1], [1, -1], [-1, 1], [-1, -1]];
  function astar(a, b) {
    var start = a[1] * W + a[0], goal = b[1] * W + b[0];
    stamp++;
    var heapI = [start], heapF = [0];
    function push(i, f) {
      var n = heapI.length; heapI.push(i); heapF.push(f);
      while (n > 0) { var p = (n - 1) >> 1; if (heapF[p] <= f) break; heapI[n] = heapI[p]; heapF[n] = heapF[p]; n = p; }
      heapI[n] = i; heapF[n] = f;
    }
    function pop() {
      var top = heapI[0], li = heapI.pop(), lf = heapF.pop(), n = heapI.length, k = 0;
      if (n) {
        for (;;) {
          var c = 2 * k + 1; if (c >= n) break;
          if (c + 1 < n && heapF[c + 1] < heapF[c]) c++;
          if (heapF[c] >= lf) break;
          heapI[k] = heapI[c]; heapF[k] = heapF[c]; k = c;
        }
        heapI[k] = li; heapF[k] = lf;
      }
      return top;
    }
    function h(i) { var dx = Math.abs(i % W - b[0]), dy = Math.abs(((i / W) | 0) - b[1]); return Math.max(dx, dy) + 0.4142 * Math.min(dx, dy); }
    seen[start] = stamp; gCost[start] = 0; came[start] = -1;
    while (heapI.length) {
      var cur = pop();
      if (cur === goal) break;
      if (done[cur] === stamp) continue;
      done[cur] = stamp;
      var cx = cur % W, cy = (cur / W) | 0;
      for (var s = 0; s < 8; s++) {
        var dx = STEPS[s][0], dy = STEPS[s][1], nx = cx + dx, ny = cy + dy;
        if (!isSea(nx, ny)) continue;
        if (dx && dy && !isSea(nx, cy) && !isSea(cx, ny)) continue;   // the corner rule of the map builder
        var ni = ny * W + nx, g = gCost[cur] + (dx && dy ? 1.4142 : 1);
        if (seen[ni] !== stamp || g < gCost[ni]) { seen[ni] = stamp; gCost[ni] = g; came[ni] = cur; push(ni, g + h(ni)); }
      }
    }
    if (seen[goal] !== stamp) return null;
    var out = [];
    for (var i = goal; i !== -1; i = came[i]) out.push([i % W, (i / W) | 0]);
    return out.reverse();
  }
  function lineIsSea(a, b) {
    var n = Math.max(Math.abs(b[0] - a[0]), Math.abs(b[1] - a[1])) * 3;
    for (var k = 1; k < n; k++) {
      var t = k / n;
      if (!isSea(Math.floor(a[0] + 0.5 + (b[0] - a[0]) * t), Math.floor(a[1] + 0.5 + (b[1] - a[1]) * t))) return false;
    }
    return true;
  }
  function smooth(p) {   // light smoothing: drop points that lie on a straight sea line (look 40 cells ahead)
    var out = [p[0]], i = 0;
    while (i < p.length - 1) {
      var j = Math.min(p.length - 1, i + 40);
      while (j > i + 1 && !lineIsSea(p[i], p[j])) j--;
      out.push(p[j]); i = j;
    }
    return out;
  }
  function path(a, b) {
    var key = a + '>' + b;
    if (pathCache[key]) return pathCache[key];
    var da = M.ports[a].dock, db = M.ports[b].dock, p;
    if (da[0] === db[0] && da[1] === db[1]) p = [da, db];
    else {
      p = astar(da, db);
      if (p) p = smooth(p);
      else {
        p = [da, db];
        if (!warned[key]) { warned[key] = true; console.warn('no sea path from ' + a + ' to ' + b + ', drawing a straight line'); }
      }
    }
    return (pathCache[key] = p);
  }
  function checkPaths() {   // every pair the stream needs: load to discharge, discharge to discharge, free port to load
    var pairs = {}, missing = [];
    ORDER.forEach(function (rid) {
      var r = D.requests[rid], stops = [r.cargo.load].concat(r.cargo.discharge);
      for (var i = 0; i + 1 < stops.length; i++) if (stops[i] !== stops[i + 1]) pairs[stops[i] + '>' + stops[i + 1]] = 1;
      r.table.forEach(function (row) { if (row[2] !== r.cargo.load) pairs[row[2] + '>' + r.cargo.load] = 1; });
    });
    Object.keys(pairs).forEach(function (k) {
      var ab = k.split('>');
      path(ab[0], ab[1]);
      if (warned[k]) missing.push(k);
    });
    return { pairs: Object.keys(pairs).length, missing: missing };
  }

  // ---------- the page part: canvas, camera, drawing ----------
  var cv, ctx, box, labelsEl, legendEl, S = 2, VW = 0, VH = 0;
  var cam = { cx: W / 2, cy: H / 2, z: 1 }, target = null, glide = null, sailing = null;
  var state = {}, frame = 0, timer = null, raf = 0, hits = [], hover = null, lit = null, cardEl = null;
  var cursorIn = null, blink = null;   // the cursor glide and the barrier blink: {t0, ms, e} while they run
  var landImg = {}, C = {};

  function col(name) { return ARGO.sprites.color(name); }
  function opt(name) { return ARGO.opts && ARGO.opts[name]; }
  function reduced() { return opt('static') || (window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches); }
  // the frame clock: one place decides how the next frame is asked for
  function nextFrame(fn) { return opt('frames') === 'timer' ? setTimeout(function () { fn(performance.now()); }, 16) : requestAnimationFrame(fn); }
  function cancelFrame(id) { if (opt('frames') === 'timer') clearTimeout(id); else cancelAnimationFrame(id); }

  var BAYER = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5];
  function buildLand(speckle) {
    var c = document.createElement('canvas'); c.width = W; c.height = H;
    var g = c.getContext('2d'), img = g.createImageData(W, H);
    var cols = {};
    ['--land', '--land-dark', '--sand', '--dry'].forEach(function (n) {
      var v = parseInt(col(n).slice(1), 16); cols[n] = [(v >> 16) & 255, (v >> 8) & 255, v & 255];
    });
    for (var y = 0; y < H; y++) {
      var lat = latOfRow(y);
      for (var x = 0; x < W; x++) {
        if (!land[y * W + x]) continue;
        var shore = isSea(x + 1, y) || isSea(x - 1, y) || isSea(x, y + 1) || isSea(x, y - 1);
        var hs = hash(x, y), lon = M.lon0 + (x + 0.5) * M.step;
        // the dry Sahara: a wavy band, its edges dithered with a fixed 4 x 4 pattern
        var north = 30 + 2 * Math.sin((lon + 10) / 9), south = 16 + 1.5 * Math.sin(lon / 6);
        var t = lon < -18 ? 0 : Math.min(1, Math.max(0, (north - lat) / 3)) * Math.min(1, Math.max(0, (lat - south) / 3));
        var dry = t > BAYER[(y % 4) * 4 + (x % 4)] / 16;
        var c3 = shore ? cols['--sand'] : dry ? cols['--dry'] : (speckle && hs % 37 === 0) ? cols['--land-dark'] : cols['--land'];
        var i = (y * W + x) * 4;
        img.data[i] = c3[0]; img.data[i + 1] = c3[1]; img.data[i + 2] = c3[2]; img.data[i + 3] = 255;
      }
    }
    g.putImageData(img, 0, 0);
    return c;
  }

  function init(canvas, labels, legend) {
    cv = canvas; ctx = cv.getContext('2d'); box = cv.parentNode; labelsEl = labels; legendEl = legend;
    ['--deep', '--sea', '--sea-light', '--ink', '--paper', '--grey', '--gold', '--white'].forEach(function (n) { C[n] = col(n); });
    landImg.plain = buildLand(false); landImg.speckle = buildLand(true);
    cv.addEventListener('mousemove', onMove);
    cv.addEventListener('mouseleave', function () { setHover(null); });
    cv.addEventListener('click', onClick);
    document.addEventListener('keydown', function (e) { if (e.key === 'Escape') closeCard(); });
  }

  function resize(w, h, s) {
    S = s; VW = w; VH = h;
    cv.width = w; cv.height = h;
    cv.style.width = w + 'px'; cv.style.height = h + 'px';
    ctx = cv.getContext('2d');
    if (target) { target = cameraFor(state.camera); cam = Object.assign({}, target); }
    paint(true);
  }

  // the camera for a state: z in screen pixels per cell, cx and cy the cell at the centre of the view
  var LEGEND_W = 100;   // game pixels kept free on the left for the legend when the map is narrower than the box
  function cameraFor(c) {
    c = c || { whole: true };
    var x0 = 0, y0 = 0, x1 = W, y1 = H, padX = 2 * S, padT = 2 * S, padB = 2 * S;
    if (c.fit && c.fit.length) {
      x0 = 1e9; y0 = 1e9; x1 = -1e9; y1 = -1e9;
      c.fit.forEach(function (code) {
        var p = M.ports[code];
        [p.cell, p.dock].forEach(function (q) { x0 = Math.min(x0, q[0]); y0 = Math.min(y0, q[1]); x1 = Math.max(x1, q[0] + 1); y1 = Math.max(y1, q[1] + 1); });
      });
      padX = 44 * S; padT = 26 * S; padB = 22 * S;
    }
    // routes (the short tour): these sea paths must be in view too, with a small edge of their own
    var rx0 = x0, ry0 = y0, rx1 = x1, ry1 = y1, rp = c.fit && c.routes ? 8 * S : 0;
    if (rp) c.routes.forEach(function (r) {
      path(r[0], r[1]).forEach(function (q) { rx0 = Math.min(rx0, q[0]); ry0 = Math.min(ry0, q[1]); rx1 = Math.max(rx1, q[0] + 1); ry1 = Math.max(ry1, q[1] + 1); });
    });
    var z = ZOOMS[0];
    ZOOMS.forEach(function (k) {
      if ((x1 - x0) * k + 2 * padX <= VW && (y1 - y0) * k + padT + padB <= VH && (rx1 - rx0) * k + 2 * rp <= VW && (ry1 - ry0) * k + 2 * rp <= VH) z = k;
    });
    var cx = (x0 + x1) / 2, cy = (y0 + y1) / 2 - (padT - padB) / 2 / z;
    if (rp) {   // the centre of ports and routes together, as far as the port labels keep their room
      cx = Math.max(x1 - (VW / 2 - padX) / z, Math.min(x0 + (VW / 2 - padX) / z, (rx0 + rx1) / 2));
      cy = Math.max(y1 - (VH / 2 - padB) / z, Math.min(y0 + (VH / 2 - padT) / z, (ry0 + ry1) / 2));
    }
    if (W * z > VW) cx = Math.max(VW / 2 / z, Math.min(W - VW / 2 / z, cx));
    else {   // the map is narrower than the box: the map at the right edge, the legend in the column on the left
      var free = VW - W * z, left = free >= (LEGEND_W + 8) * S ? free : free / 2;
      cx = (VW / 2 - Math.round(left)) / z;
    }
    if (H * z > VH) cy = Math.max(VH / 2 / z, Math.min(H - VH / 2 / z, cy)); else cy = H / 2;
    return { cx: cx, cy: cy, z: z };
  }
  function offset(c) { return { ox: Math.round(c.cx * c.z - VW / 2), oy: Math.round(c.cy * c.z - VH / 2) }; }

  // ---------- ships: where each one is drawn ----------
  var seaDirCache = {};
  function seaDir(code) {   // which way is open water from this port: the mean offset of sea cells around the dock
    if (seaDirCache[code]) return seaDirCache[code];
    var d = M.ports[code].dock, sx = 0, sy = 0;
    for (var dy = -8; dy <= 8; dy++) for (var dx = -8; dx <= 8; dx++) if (isSea(d[0] + dx, d[1] + dy)) { sx += dx; sy += dy; }
    return (seaDirCache[code] = { x: sx, y: sy });
  }
  function portXY(code, o, z) { var c = M.ports[code].cell; return { x: Math.round(-o.ox + (c[0] + 0.5) * z), y: Math.round(-o.oy + (c[1] + 0.5) * z) }; }
  function overlaps(r, list) {
    for (var i = 0; i < list.length; i++) {
      var q = list[i];
      if (r.x < q.x + q.w && q.x < r.x + r.w && r.y < q.y + q.h && q.y < r.y + r.h) return true;
    }
    return false;
  }
  function onSea(r, o, z) {   // the waterline of the ship (left end, middle, right end) lies on sea cells
    var y = Math.floor((r.y + r.h - S + o.oy) / z);
    return [r.x + S, r.x + r.w / 2, r.x + r.w - S].every(function (x) { return isSea(Math.floor((x + o.ox) / z), y); });
  }
  // every ship gets the first free spot of a fixed fan pattern next to its port; above 5 ships: 4 and "+n".
  // At the zoom of the whole map a ship is as long as 6 degrees of sea: there each port shows one ship, right next
  // to it, and "+n" for the others (else ships drift far out and look like they are at sea).
  function placeShips(fleet, o, z) {
    var byPort = {}, placed = [], more = [], taken = [];
    Object.keys(fleet).forEach(function (s) {
      if ((state.hide || []).indexOf(s) >= 0 || (sailing && sailing.ship === s) || !M.ports[fleet[s].port]) return;
      (byPort[fleet[s].port] = byPort[fleet[s].port] || []).push(s);
    });
    var badges = state.badges || {}, focus = state.ports || {};
    var ports = Object.keys(byPort).sort(function (a, b) { return (focus[b] ? 1 : 0) - (focus[a] ? 1 : 0) || (a < b ? -1 : 1); });
    ports.forEach(function (code) { var p = portXY(code, o, z); taken.push({ x: p.x - 4 * S, y: p.y - 4 * S, w: 8 * S, h: 8 * S }); });
    ports.forEach(function (code) {
      var list = byPort[code].sort(function (a, b) {
        var ba = badges[a] || 'Z', bb = badges[b] || 'Z';
        return ba < bb ? -1 : ba > bb ? 1 : (a < b ? -1 : 1);
      });
      var lettered = list.filter(function (s) { return badges[s]; }).length;   // ships with a letter are always drawn
      var shown = z <= 1 ? list.slice(0, Math.max(1, lettered)) : list.length > 5 ? list.slice(0, 4) : list;
      var p = portXY(code, o, z), side = seaDir(code).x >= 0 ? 1 : -1, one = z <= 1 && shown.length === 1;
      var slots = [], near = (focus[code] || z > 2) ? 14 : 10;
      [0, 1, 2, 3].slice(0, one ? 1 : 4).forEach(function (c) { [0, -1, 1, -2, 2].slice(0, one ? 3 : 5).forEach(function (r) { slots.push([c, r]); }); });
      [-1, -2].slice(0, one ? 1 : 2).forEach(function (c) { [0, -1, 1].forEach(function (r) { slots.push([c, r]); }); });   // the other side
      var last = null;
      shown.forEach(function (s) {
        var w = ARGO.sprites.SHIP_W[D.vessels[s].size] * S, h = 8 * S, rect = null, spare = null, sSide = side, spareSide = side;
        for (var i = 0; i < slots.length; i++) {
          var c0 = slots[i][0], cx = p.x + side * (c0 >= 0 ? near + c0 * 19 : -(near + 4 + (-c0 - 1) * 19)) * S, cy = p.y + slots[i][1] * 12 * S;
          var r = { x: Math.round(cx - w / 2), y: Math.round(cy - h / 2), w: w, h: h };
          var pad = { x: r.x - S, y: r.y - 4 * S, w: r.w + 2 * S, h: r.h + 5 * S };
          var inside = r.x >= S && r.y >= 5 * S && r.x + w <= VW - S && r.y + h <= VH - S;
          if (!inside || overlaps(pad, taken)) continue;
          if (onSea(r, o, z)) { rect = r; sSide = c0 >= 0 ? side : -side; break; }
          if (!spare) { spare = r; spareSide = c0 >= 0 ? side : -side; }
        }
        if (!rect && spare) sSide = spareSide;
        rect = rect || spare || { x: Math.round(p.x + side * near * S - w / 2), y: Math.round(p.y - h / 2), w: w, h: h };
        taken.push({ x: rect.x - S, y: rect.y - 4 * S, w: rect.w + 2 * S, h: rect.h + 5 * S });
        placed.push({ id: s, port: code, x: rect.x, y: rect.y, w: rect.w, h: rect.h, side: sSide });
        last = rect;
      });
      if (list.length > shown.length) more.push({ port: code, n: list.length - shown.length, x: last.x + (side > 0 ? last.w + 2 * S : -2 * S), y: last.y, side: side });
    });
    return { ships: placed, more: more, taken: taken };
  }

  // ---------- drawing ----------
  function blit(sprite, x, y) { ctx.drawImage(sprite, Math.round(x), Math.round(y), sprite.width * S, sprite.height * S); }
  function frameRect(r, color) {
    ctx.fillStyle = color;
    ctx.fillRect(r.x - 2 * S, r.y - 2 * S, r.w + 4 * S, S); ctx.fillRect(r.x - 2 * S, r.y + r.h + S, r.w + 4 * S, S);
    ctx.fillRect(r.x - 2 * S, r.y - 2 * S, S, r.h + 4 * S); ctx.fillRect(r.x + r.w + S, r.y - 2 * S, S, r.h + 4 * S);
  }
  function drawSea(mx, my, mw, mh, z) {
    ctx.fillStyle = C['--deep']; ctx.fillRect(0, 0, VW, VH);
    ctx.fillStyle = C['--sea']; ctx.fillRect(mx, my, mw, mh);
    // the shimmer: small wave marks on a fixed grid of the map, two frames
    var sx = 22 * S, sy = 13 * S;
    ctx.fillStyle = C['--sea-light'];
    var j0 = Math.max(0, Math.floor(-my / sy)), j1 = Math.min(Math.ceil(mh / sy), Math.ceil((VH - my) / sy));
    var i0 = Math.max(0, Math.floor(-mx / sx) - 1), i1 = Math.min(Math.ceil(mw / sx), Math.ceil((VW - mx) / sx));
    for (var j = j0; j <= j1; j++) {
      for (var i = i0; i <= i1; i++) {
        var hs = hash(i, j), x = mx + i * sx + (j % 2) * sx / 2 + (hs % 6) * S + frame * S, y = my + j * sy + ((hs >> 4) % 3) * S;
        var cx = Math.floor((x - mx) / z), cy = Math.floor((y - my) / z), r = Math.max(1, Math.ceil(3 * S / z));
        if (!isSea(cx - r, cy) || !isSea(cx + r + 1, cy) || !isSea(cx, cy - r) || !isSea(cx, cy + r)) continue;
        ctx.fillRect(x, y + S, S, S); ctx.fillRect(x + S, y, 2 * S, S); ctx.fillRect(x + 3 * S, y + S, S, S);
      }
    }
  }
  function drawRoute(rt, o, z) {
    var p = path(rt.from, rt.to), dotCol = rt.kind === 'loaded' ? C['--white'] : C['--grey'];
    var pts = p.map(function (q) { return [-o.ox + (q[0] + 0.5) * z, -o.oy + (q[1] + 0.5) * z]; });
    var dot = z <= 2 ? 2 * S : S, step = (z <= 2 ? 5 : 4) * S, carry = 0;   // bigger dots when zoomed out
    for (var i = 0; i + 1 < pts.length; i++) {
      var ax = pts[i][0], ay = pts[i][1], dx = pts[i + 1][0] - ax, dy = pts[i + 1][1] - ay, len = Math.hypot(dx, dy);
      var nx = rt.kind === 'loaded' || !len ? 0 : dy / len * 3 * S, ny = rt.kind === 'loaded' || !len ? 0 : -dx / len * 3 * S;
      for (var d = carry; d < len; d += step) {
        var x = Math.round(ax + dx * d / len - dot / 2 + nx), y = Math.round(ay + dy * d / len - dot / 2 + ny);
        ctx.fillStyle = C['--ink']; ctx.fillRect(x + 1, y + 1, dot, dot);
        ctx.fillStyle = dotCol; ctx.fillRect(x, y, dot, dot);
      }
      carry = (carry - len) % step; if (carry < 0) carry += step;
    }
  }

  var layout = null, paints = 0;   // what the last paint placed: ships, ports, for labels and the mouse
  function paint(labelsToo) {
    if (!ctx || !VW) return;
    paints++;
    var z = cam.z, o = offset(cam), mx = -o.ox, my = -o.oy, mw = W * z, mh = H * z;
    ctx.imageSmoothingEnabled = false;
    drawSea(mx, my, mw, mh, z);
    ctx.drawImage(z >= 3 && z <= 6 ? landImg.speckle : landImg.plain, mx, my, mw, mh);
    ctx.fillStyle = C['--ink'];   // a thin frame where the map ends
    if (mw < VW) { ctx.fillRect(mx - 1, my, 1, mh); ctx.fillRect(mx + mw, my, 1, mh); }
    if (mh < VH) { ctx.fillRect(mx, my - 1, mw, 1); ctx.fillRect(mx, my + mh, mw, 1); }
    (state.routes || []).forEach(function (rt) { drawRoute(rt, o, z); });

    hits = [];
    var fleet = fleetAt(state.at), focus = state.ports || {}, closed = state.closed || [];
    var portRects = {}, marks = [];
    Object.keys(D.ports).sort().forEach(function (code) {
      if (!M.ports[code]) return;
      var p = portXY(code, o, z), isFocus = focus[code] || closed.indexOf(code) >= 0;
      if (!isFocus) {
        blit(ARGO.sprites.get('dot'), p.x - 2 * S, p.y - 2 * S);
        portRects[code] = { x: p.x - 2 * S, y: p.y - 2 * S, w: 4 * S, h: 4 * S };
      } else {
        blit(ARGO.sprites.get('port'), p.x - 4 * S, p.y - 4 * S);
        portRects[code] = { x: p.x - 4 * S, y: p.y - 4 * S, w: 8 * S, h: 8 * S };
      }
      if (isFocus) marks.push(portRects[code]);
      if (focus[code] === 'load' || focus[code] === 'discharge') {
        blit(ARGO.sprites.get('flag_' + focus[code]), p.x + S, p.y - 15 * S);
        marks.push({ x: p.x + S, y: p.y - 15 * S, w: 9 * S, h: 11 * S });
      }
      if (closed.indexOf(code) >= 0) marks.push({ x: p.x - 6 * S, y: p.y - S, w: 12 * S, h: 7 * S });
      hits.push({ kind: 'port', id: code, r: { x: portRects[code].x - S, y: portRects[code].y - S, w: portRects[code].w + 2 * S, h: portRects[code].h + 2 * S } });
    });

    var place = placeShips(fleet, o, z), badges = state.badges || {}, crossed = state.crossed || [];
    var dimList = state.dim === 'others' ? null : (state.dim || []);
    place.ships.forEach(function (sh) {
      var f = fleet[sh.id], badged = !!badges[sh.id];
      var dim = !badged && (f.busy || (state.dim === 'others' ? true : dimList.indexOf(sh.id) >= 0));
      var bob = reduced() ? 0 : (frame + hash(sh.id.length, sh.id.charCodeAt(4) * 7 + sh.id.charCodeAt(3))) % 2;
      blit(ARGO.sprites.ship(sh.id, { flip: sh.side < 0, dim: dim, frame: bob }), sh.x, sh.y);
      hits.push({ kind: 'ship', id: sh.id, r: sh });
    });
    place.ships.forEach(function (sh) {   // marks on top of all ships
      if (crossed.indexOf(sh.id) >= 0) blit(ARGO.sprites.get('cross'), sh.x + sh.w / 2 - 4.5 * S, sh.y + sh.h / 2 - 4.5 * S);
      if (badges[sh.id]) blit(ARGO.sprites.get('badge_' + badges[sh.id]), sh.side > 0 ? sh.x + sh.w - 6 * S : sh.x - S, sh.y - 5 * S);
      var mine = (state.cursors || []).filter(function (c) { return c.ship === sh.id; });
      mine.forEach(function (c, k) {
        var spr = ARGO.sprites.get('cursor', { swap: { C: c.color || CURSOR_COLORS[c.system] || '--gold' }, flip: sh.side > 0 });
        var x = sh.side > 0 ? sh.x + sh.w + (1 + 9 * k) * S : sh.x - (9 + 9 * k) * S, y = sh.y;
        if (cursorIn) { var e = cursorIn.e; x = VW / 2 + (x - VW / 2) * e; y = -10 * S + (y + 10 * S) * e; }
        blit(spr, x, y);
      });
    });
    var bars = closed.slice(), on = !blink || Math.floor(blink.t / 150) % 2 === 1;
    if (blink) bars = bars.filter(function (c) { return blink.codes.indexOf(c) < 0; }).concat(on ? blink.codes : []);
    bars.forEach(function (code) {   // barriers on top of everything else
      if (M.ports[code]) { var p = portXY(code, o, z); blit(ARGO.sprites.get('barrier'), p.x - 6 * S, p.y - S); }
    });
    var sel = state.selected || {};
    place.ships.forEach(function (sh) {
      if (sel.ship === sh.id || lit === sh.id || (hover && hover.kind === 'ship' && hover.id === sh.id)) frameRect(sh, C['--gold']);
    });
    if (sel.port && portRects[sel.port]) frameRect(portRects[sel.port], C['--gold']);
    if (hover && hover.kind === 'port' && portRects[hover.id]) frameRect(portRects[hover.id], C['--gold']);

    if (sailing) {
      var sp = sailing.at, spr2 = ARGO.sprites.ship(sailing.ship, { flip: sailing.dx < 0, frame: 0 });
      blit(spr2, sp[0] - spr2.width * S / 2, sp[1] - (spr2.height - 1) * S / 2);
    }
    layout = { o: o, z: z, ships: place.ships, more: place.more, taken: place.taken.concat(marks), portRects: portRects };
    if (labelsToo) placeLabels();
  }

  // ---------- HTML labels over the canvas: never overlapping ----------
  function portName(code) { return (D.ports[code] && D.ports[code].name) || code; }
  function placeLabels() {
    labelsEl.textContent = '';
    if (glide || !layout) return;
    var focus = state.ports || {}, closed = state.closed || [], placedR = layout.taken.slice(), names = [];
    var rank = { load: 0, discharge: 1 };
    var codes = Object.keys(focus).concat(closed.filter(function (c) { return !focus[c]; }));
    codes.sort(function (a, b) { return ((rank[focus[a]] !== undefined ? rank[focus[a]] : 2) - (rank[focus[b]] !== undefined ? rank[focus[b]] : 2)) || (a < b ? -1 : 1); });
    var cellOf = function (c) { return M.ports[c].cell.join(','); }, joined = {};
    codes.forEach(function (code) {
      if (!layout.portRects[code] || joined[code]) return;
      var mates = codes.filter(function (c) { return c !== code && cellOf(c) === cellOf(code); });   // the same map cell
      mates.forEach(function (c) { joined[c] = true; });
      var el = document.createElement('div');
      el.className = 'plabel ' + (closed.indexOf(code) >= 0 ? 'closed' : (focus[code] || ''));
      el.textContent = [code].concat(mates).map(portName).join(' / ') + (closed.indexOf(code) >= 0 ? ' (closed)' : '');
      labelsEl.appendChild(el);
      var w = el.offsetWidth, h = el.offsetHeight, p = portXY(code, layout.o, layout.z);
      var off = M.ports[code].label, side = seaDir(code).x >= 0 ? 1 : -1;
      var tries = (off[0] || off[1]) ? [off] : [];
      tries = tries.concat([[-6 * side, 0], [0, 7], [0, -8], [6 * side, 0], [-6 * side, -8], [-6 * side, 8]]);
      var best = null, fewest = 1e9;   // the first place that hits nothing, else the one that hits the fewest things
      for (var i = 0; i < tries.length && fewest; i++) {
        var dx = tries[i][0] * S, dy = tries[i][1] * S;
        var x = dx < 0 ? p.x + dx - w : dx > 0 ? p.x + dx : p.x - w / 2;
        var y = dy < 0 ? p.y + dy - h : dy > 0 ? p.y + dy : p.y - h / 2;
        var r = { x: Math.round(x), y: Math.round(y), w: w, h: h };
        var hit = placedR.filter(function (q) { return overlaps(r, [q]); }).length;
        if (r.x >= 2 && r.y >= 2 && r.x + w <= VW - 2 && r.y + h <= VH - 2 && hit < fewest) { best = r; fewest = hit; }
      }
      var must = focus[code] === 'load' || focus[code] === 'discharge' || closed.indexOf(code) >= 0;
      if (!best || (overlaps(best, placedR) && !must)) { el.remove(); return; }
      el.style.left = best.x + 'px'; el.style.top = best.y + 'px';
      placedR.push(best); names.push(best);
    });
    layout.more.forEach(function (m) {   // "+n" next to the last ship of a port; left out where a port name sits
      var el = document.createElement('div');
      el.className = 'plabel more'; el.textContent = '+' + m.n;
      labelsEl.appendChild(el);
      var r = { x: Math.round(m.side > 0 ? m.x : m.x - el.offsetWidth), y: Math.round(m.y), w: el.offsetWidth, h: el.offsetHeight };
      if (overlaps(r, names)) { el.remove(); return; }
      el.style.left = r.x + 'px'; el.style.top = r.y + 'px';
    });
    if (hover && hover.kind === 'port' && !codes.some(function (c) { return c === hover.id; })) {
      var hl = document.createElement('div'), hp = portXY(hover.id, layout.o, layout.z);
      hl.className = 'plabel hover'; hl.textContent = portName(hover.id);
      labelsEl.appendChild(hl);
      hl.style.left = Math.round(Math.min(VW - hl.offsetWidth - 2, Math.max(2, hp.x - hl.offsetWidth / 2))) + 'px';
      hl.style.top = Math.round(Math.max(2, hp.y - 8 * S - hl.offsetHeight)) + 'px';
    }
    if (hover && hover.kind === 'ship') {
      var sh = layout.ships.filter(function (q) { return q.id === hover.id; })[0];
      if (sh) {
        var sl = document.createElement('div');
        sl.className = 'plabel hover'; sl.textContent = D.vessels[hover.id].name;
        labelsEl.appendChild(sl);
        sl.style.left = Math.round(Math.min(VW - sl.offsetWidth - 2, Math.max(2, sh.x + sh.w / 2 - sl.offsetWidth / 2))) + 'px';
        sl.style.top = Math.round(Math.max(2, sh.y - 7 * S - sl.offsetHeight)) + 'px';
      }
    }
    drawLegend();
  }

  function drawLegend() {
    var o = layout.o, mapLeft = -o.ox;
    function none() { legendEl.hidden = true; legendEl.textContent = ''; legendEl.removeAttribute('style'); }   // nothing left behind
    if (mapLeft < LEGEND_W * S + 8 * S) return none();
    var fleet = fleetAt(state.at), ids = Object.keys(fleet);
    var lq = ids.filter(function (s) { return s.indexOf('LQ-') === 0; }).length, busy = ids.filter(function (s) { return fleet[s].busy; }).length;
    legendEl.textContent = '';
    var h = document.createElement('h3');
    h.textContent = 'Our fleet: ' + ids.length + ' ships';
    legendEl.appendChild(h);
    function row(sprite, text) {
      var r = document.createElement('div'), ic = document.createElement('div'), t = document.createElement('span');
      r.className = 'row'; ic.className = 'ic'; ic.appendChild(ARGO.sprites.big(sprite, S)); t.textContent = text;
      r.appendChild(ic); r.appendChild(t); legendEl.appendChild(r);
    }
    var ab = ids.filter(function (s) { return s.indexOf('AB-') === 0; })[0];
    if (ab) row(ARGO.sprites.ship(ab, { frame: 0 }), 'Argo Bulk ship');
    if (lq) row(ARGO.sprites.get('ship_handy', { swap: { S: '--teal' }, frame: 0 }), 'Lindqvist ship');
    row(ARGO.sprites.get('ship_handy', { swap: { F: '--white' }, frame: 0 }), 'white funnel top: has a scrubber');
    if (busy) row(ARGO.sprites.get('ship_handy', { dim: true, frame: 0 }), 'dim: busy, free later');
    row(ARGO.sprites.get(layout.z <= 2 ? 'dot' : 'port'), 'port');
    var hint = document.createElement('div'); hint.className = 'hint';
    hint.textContent = 'Each ship is drawn at the port where it is free.' + (layout.more.length ? ' +n: more ships there.' : '') + ' Click a ship or a port.';
    legendEl.appendChild(hint);
    legendEl.hidden = false;
    if (legendEl.offsetHeight > VH - 8 * S) return none();   // a short map box (small window): no room
    legendEl.style.left = Math.round(Math.max(4 * S, (mapLeft - legendEl.offsetWidth) / 2)) + 'px';
    legendEl.style.top = Math.round((VH - legendEl.offsetHeight) / 2) + 'px';
  }

  // ---------- render, animation, timers ----------
  function render(st, how) {
    if (st !== state) closeCard();   // the same state again (after a resize or the fonts) keeps an open card
    var before = state;
    state = st || {};
    target = cameraFor(state.camera);
    var go = how && how.animate && !reduced() && VW;
    cursorIn = null; blink = null;
    if (go) {
      var had = (before.cursors || []).map(function (c) { return c.ship + c.system; }).join();
      if ((state.cursors || []).length && (state.cursors || []).map(function (c) { return c.ship + c.system; }).join() !== had)
        cursorIn = { t0: performance.now(), ms: 600, e: 0 };
      var was = before.closed || [], now = state.closed || [];
      var changed = now.filter(function (c) { return was.indexOf(c) < 0; }).concat(was.filter(function (c) { return now.indexOf(c) < 0; }));
      if (changed.length) blink = { codes: changed, t0: performance.now(), ms: 900, t: 0 };
    }
    if (cursorIn || blink) loop();
    if (go && (target.z !== cam.z || Math.abs(target.cx - cam.cx) > 0.5 || Math.abs(target.cy - cam.cy) > 0.5)) {
      glide = { from: Object.assign({}, cam), t0: performance.now(), ms: 700 };
      loop();
    } else {
      glide = null; cam = Object.assign({}, target); paint(true);
    }
  }
  function loop() {
    cancelFrame(raf);
    raf = nextFrame(function step(now) {
      if (glide) {
        var t = Math.min(1, (now - glide.t0) / glide.ms), e = t < 0.5 ? 2 * t * t : 1 - Math.pow(-2 * t + 2, 2) / 2;
        var f = glide.from;
        cam = { cx: f.cx + (target.cx - f.cx) * e, cy: f.cy + (target.cy - f.cy) * e, z: Math.exp(Math.log(f.z) + (Math.log(target.z) - Math.log(f.z)) * e) };
        if (t >= 1) { glide = null; cam = Object.assign({}, target); }
      }
      if (cursorIn) {
        var tc = Math.min(1, (now - cursorIn.t0) / cursorIn.ms);
        cursorIn.e = 1 - Math.pow(1 - tc, 3);
        if (tc >= 1) cursorIn = null;
      }
      if (blink) { blink.t = now - blink.t0; if (blink.t >= blink.ms) blink = null; }
      if (sailing) {
        var s = sailing, d = Math.min(s.total, (now - s.t0) / s.ms * s.total), k = 0;
        while (k < s.cum.length - 2 && s.cum[k + 1] < d) k++;
        var a = s.pts[k], b = s.pts[k + 1], seg = (s.cum[k + 1] - s.cum[k]) || 1, u = (d - s.cum[k]) / seg;
        s.at = [a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u]; s.dx = (b[0] - a[0]) || s.dx;
        if (d >= s.total) { sailing = null; s.done(); }
      }
      paint(!glide);
      if (glide || sailing || cursorIn || blink) raf = nextFrame(step);
    });
  }
  function sail(ship, stops) {
    return new Promise(function (done) {
      if (reduced() || !layout || !stops || stops.length < 2) { done(); return; }
      var o = layout.o, z = layout.z, pts = [];
      for (var i = 0; i + 1 < stops.length; i++) {
        path(stops[i], stops[i + 1]).forEach(function (q) { pts.push([-o.ox + (q[0] + 0.5) * z, -o.oy + (q[1] + 0.5) * z]); });
      }
      var cum = [0];
      for (var j = 1; j < pts.length; j++) cum.push(cum[j - 1] + Math.hypot(pts[j][0] - pts[j - 1][0], pts[j][1] - pts[j - 1][1]));
      var total = cum[cum.length - 1];
      if (!total) { done(); return; }
      sailing = { ship: ship, pts: pts, cum: cum, total: total, t0: performance.now(), ms: Math.max(1200, Math.min(3000, total * 4)), at: pts[0], dx: 1, done: done };
      loop();
    });
  }
  function stop() {
    cancelFrame(raf);
    glide = null; cursorIn = null; blink = null;
    if (target) cam = Object.assign({}, target);
    if (sailing) { var s = sailing; sailing = null; s.done(); }
    paint(true);
  }
  function start() {   // shimmer and bobbing, twice a second at most; never with ?static=1 or reduced motion
    if (timer || reduced()) return;
    timer = setInterval(function () {
      if (document.hidden || glide || sailing || cursorIn || blink) return;
      frame ^= 1; paint(false);
    }, 500);
  }

  // ---------- mouse: hover, click, cards ----------
  function hitTest(x, y) {
    for (var i = hits.length - 1; i >= 0; i--) {
      var r = hits[i].r;
      if (x >= r.x && x < r.x + r.w && y >= r.y && y < r.y + r.h) return { kind: hits[i].kind, id: hits[i].id };
    }
    return null;
  }
  function same(a, b) { return (!a && !b) || (a && b && a.kind === b.kind && a.id === b.id); }
  function setHover(h) {
    if (same(h, hover)) return;
    hover = h;
    cv.classList.toggle('pointing', !!h);
    if (ARGO.world.hooks.hover) ARGO.world.hooks.hover(h);
    if (!glide && !sailing) paint(true);
  }
  function onMove(e) { var r = cv.getBoundingClientRect(); setHover(hitTest(e.clientX - r.left, e.clientY - r.top)); }
  function onClick(e) {
    var r = cv.getBoundingClientRect(), h = hitTest(e.clientX - r.left, e.clientY - r.top);
    if (h && ARGO.world.hooks.pick && ARGO.world.hooks.pick(h)) return;
    if (h) openCard(h, e.clientX - r.left, e.clientY - r.top); else closeCard();
  }
  function light(ship) { if (lit !== ship) { lit = ship; if (!glide && !sailing) paint(false); } }

  function closeCard() { if (cardEl) { cardEl.remove(); cardEl = null; } }
  function openCard(h, x, y) {
    closeCard();
    var fleet = fleetAt(state.at), el = document.createElement('div'), rows = [], title;
    el.className = 'card panel';
    if (h.kind === 'ship') {
      var v = D.vessels[h.id], f = fleet[h.id];
      title = v.name;
      rows = [['Size', v.size], ['Built', String(v.built)], ['Scrubber', v.scrubber ? 'yes' : 'no'], ['Owner', v.owner],
        ['Free', f ? (f.busy ? 'at ' + portName(f.port) + ' from ' + fmtDay(f.free) : 'now, at ' + portName(f.port)) : '-']];
    } else {
      var isClosed = (state.closed || []).indexOf(h.id) >= 0;
      var here = Object.keys(fleet).filter(function (s) { return fleet[s].port === h.id; });
      title = portName(h.id);
      rows = [['Port', isClosed ? 'closed' : 'open'], ['Ships here', here.length ? String(here.length) : 'none']];
      el.dataset.ships = here.join(' ');
    }
    var hd = document.createElement('h4'); hd.textContent = title; el.appendChild(hd);
    var dl = document.createElement('dl');
    rows.forEach(function (r) {
      var dt = document.createElement('dt'), dd = document.createElement('dd');
      dt.textContent = r[0]; dd.textContent = r[1]; dl.appendChild(dt); dl.appendChild(dd);
    });
    el.appendChild(dl);
    if (h.kind === 'port' && el.dataset.ships) {
      var ul = document.createElement('ul');
      el.dataset.ships.split(' ').forEach(function (s) {
        var li = document.createElement('li');
        li.textContent = D.vessels[s].name + (fleet[s].busy ? ' (free from ' + fmtDay(fleet[s].free) + ')' : ' (free now)');
        ul.appendChild(li);
      });
      el.appendChild(ul);
    }
    var x2 = document.createElement('button'); x2.className = 'x'; x2.textContent = 'x'; x2.title = 'Close (Esc)';
    x2.addEventListener('click', function (e) { e.stopPropagation(); closeCard(); });
    el.appendChild(x2);
    box.appendChild(el);
    cardEl = el;
    var left = x + 12 * S + el.offsetWidth > VW ? x - 12 * S - el.offsetWidth : x + 12 * S;
    el.style.left = Math.round(Math.max(2 * S, left)) + 'px';
    el.style.top = Math.round(Math.max(2 * S, Math.min(VH - el.offsetHeight - 2 * S, y - el.offsetHeight / 2))) + 'px';
  }

  return {
    init: init, resize: resize, render: render, sail: sail, stop: stop, start: start,
    fleetAt: fleetAt, closedAt: closedAt, path: path, checkPaths: checkPaths,
    hitTest: hitTest, light: light, openCard: openCard, closeCard: closeCard,
    hooks: { hover: null, pick: null }, order: ORDER, fmtDay: fmtDay, portName: portName,
    busy: function () { return !!(glide || sailing || cursorIn || blink); },
    cursorColor: function (sys) { return CURSOR_COLORS[sys] || '--gold'; },
    screenOf: function (code) { var c = target || cam, p = portXY(code, offset(c), c.z); return { x: p.x, y: p.y }; },
    paints: function () { return paints; },
    pixels: function () {   // a short hash of the map picture, with the shimmer frame fixed at 0
      var f = frame; frame = 0; paint(false);
      var d = ctx.getImageData(0, 0, VW, VH).data, h = 2166136261;
      for (var i = 0; i < d.length; i += 4) h = Math.imul(h ^ (d[i] | d[i + 1] << 8 | d[i + 2] << 16), 16777619);
      frame = f; paint(false);
      return (h >>> 0).toString(16);
    }
  };
})();
