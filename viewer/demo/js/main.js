/* main.js: starts the page (plan 6.2, 6.7, 9.2).

   URL options for now: ?static=1 (no animation, no timers), ?scale=2 or 3 (force the pixel scale S),
   ?r=REQ-01539 (the map for this email in its finished state), ?sheet=1 (the sprite sheet),
   ?pick=AB-04 or ?pick=NLRTM (open the card of this ship or port, for the screenshots),
   ?fit=NLRTM,BEANR (camera on these ports, all with labels: to check that each port sits on its coast).
   The pixel scale S: one game pixel is S screen pixels. S = 2 below 1600 px window width, 3 from 1600 px.
   The side panel and the dialogue box hold placeholder text until ui.js exists (step 3b).
*/
var ARGO = window.ARGO || (window.ARGO = {});

(function () {
  'use strict';
  var q = new URLSearchParams(location.search);
  ARGO.opts = { static: q.get('static') === '1', scale: parseInt(q.get('scale'), 10) || 0, r: q.get('r'), sheet: q.get('sheet') === '1', pick: q.get('pick'), fit: q.get('fit') };
  var D = ARGO.data, root = document.documentElement.style, current = null;
  function $(id) { return document.getElementById(id); }

  function pickScale() { return ARGO.opts.scale || (window.innerWidth >= 1600 ? 3 : 2); }
  function applyScale() {
    var s = ARGO.S = pickScale();
    root.setProperty('--s', String(s));
    // font sizes in whole pixels (19 and 15 at s = 2, 28 and 22 at s = 3)
    root.setProperty('--fs-dialogue', Math.round(11 * s) + 'px');
    root.setProperty('--fs-panel', Math.round(10 * s) + 'px');
    root.setProperty('--fs-table', Math.floor(9.5 * s) + 'px');
    root.setProperty('--fs-small', Math.floor(7.5 * s) + 'px');
    // the map column gets a whole number of pixels, so the canvas never sits on half a pixel
    var gap = 4 * s, inner = Math.max(1100, window.innerWidth) - 2 * gap - (gap + s);
    root.setProperty('--map-w', Math.round(inner * 0.62) + 'px');
  }
  function sizeMap() {
    var box = $('mapbox');
    ARGO.world.resize(box.clientWidth, box.clientHeight, ARGO.S);
  }

  // the finished state of one email: what the map shows after the person replied (step 3b moves this into episode.js)
  function finishedState(rid) {
    var r = D.requests[rid], dec = (D.decisions.filter || {})[rid] || {}, ports = {}, badges = {}, free = {};
    ports[r.cargo.load] = 'load';
    r.cargo.discharge.forEach(function (d) { ports[d] = 'discharge'; });
    r.table.forEach(function (row) { badges[row[1]] = row[0]; free[row[1]] = row[2]; if (!ports[row[2]]) ports[row[2]] = 'normal'; });
    var routes = [], fin = dec.reply ? dec.reply.final : null;
    if (fin && fin !== 'NO_SHIP') {
      var from = free[fin] || (ARGO.world.fleetAt(rid)[fin] || {}).port;
      if (from && from !== r.cargo.load) routes.push({ from: from, to: r.cargo.load, kind: 'empty' });
      var stops = [r.cargo.load].concat(r.cargo.discharge);
      for (var i = 0; i + 1 < stops.length; i++) routes.push({ from: stops[i], to: stops[i + 1], kind: 'loaded' });
    }
    return {
      camera: { fit: Object.keys(ports) }, at: rid, ports: ports, closed: ARGO.world.closedAt(rid), badges: badges, dim: 'others',
      crossed: Object.keys(dec.removed || {}), routes: routes,
      cursors: dec.c && dec.c !== 'NO_SHIP' ? [{ ship: dec.c, system: 'filter' }] : []
    };
  }

  // ---- placeholders for the top bar, side panel and dialogue box (ui.js replaces them in step 3b) ----
  function topBar(rid) {
    var r = D.requests[rid];
    $('when').textContent = 'Week ' + r.week + ' · ' + ARGO.world.fmtDay(r.t) + ' ' + r.t.slice(0, 4);
    var sys = D.systems.filter, a = $('answering');
    a.textContent = 'Answering: ';
    var b = document.createElement('b'); b.textContent = sys.name; a.appendChild(b);
    if (sys.extra) { var t = document.createElement('span'); t.className = 'tag-extra'; t.textContent = 'EXTRA'; a.appendChild(t); }
  }
  function sidePanel(rid) {
    var body = $('tabbody');
    body.textContent = '';
    $('nbcount').textContent = String((D.notebook.filter || []).filter(function (e) { return e.seen_from && ARGO.world.order.indexOf(e.seen_from) <= ARGO.world.order.indexOf(rid) && (!e.gone_from || ARGO.world.order.indexOf(e.gone_from) > ARGO.world.order.indexOf(rid)); }).length);
    if (!ARGO.opts.r) {
      var p = document.createElement('p'); p.className = 'hint';
      p.textContent = 'The email, the ship table and the notebook appear here.';
      body.appendChild(p);
      return;
    }
    var r = D.requests[rid], dl = document.createElement('dl');
    dl.className = 'mailhead';
    [['From', r.sender], ['Subject', r.subject], ['Date', ARGO.world.fmtDay(r.t) + ', ' + r.t.slice(11, 16)]].forEach(function (x) {
      var dt = document.createElement('dt'), dd = document.createElement('dd');
      dt.textContent = x[0]; dd.textContent = x[1]; dl.appendChild(dt); dl.appendChild(dd);
    });
    body.appendChild(dl);
    var pre = document.createElement('div'); pre.className = 'mailbody'; pre.textContent = r.body;
    body.appendChild(pre);
  }
  function dialogue(rid) {
    var who = 'NARRATOR', face = ARGO.sprites.face('compass'), text;
    if (ARGO.opts.r) {
      var dec = (D.decisions.filter || {})[rid] || {}, r = D.requests[rid];
      var row = r.table.filter(function (x) { return x[1] === dec.c; })[0];
      who = 'ARGO';
      face = ARGO.sprites.face('lighthouse', dec.reply ? (dec.reply.ok ? 'green' : 'red') : 'off');
      text = dec.c === 'NO_SHIP' ? 'No ship. We decline.' : 'I suggest ' + D.vessels[dec.c].name + ', line ' + (row ? row[0] : '?') + '.';
    } else {
      text = 'This is Argo Bulk. A made-up shipping company with ' + D.facts.fleet.start + ' ships.';
    }
    var frame = $('faceframe');
    frame.textContent = '';
    frame.appendChild(ARGO.sprites.big(face, 2 * ARGO.S));
    $('who').textContent = who;
    $('say').textContent = text;
    $('dots').textContent = '● ● ○ ○';
  }

  function show() {
    var rid = ARGO.opts.r && D.requests[ARGO.opts.r] ? ARGO.opts.r : ARGO.world.order[0];
    if (ARGO.opts.r && !D.requests[ARGO.opts.r]) console.warn('unknown email ' + ARGO.opts.r);
    current = ARGO.opts.r ? finishedState(rid) : { camera: { whole: true }, at: rid };
    if (ARGO.opts.fit) {   // ?fit=NLRTM,BEANR: the camera on these ports, each with its label (to check the coast)
      var codes = ARGO.opts.fit.split(',').filter(function (c) { return ARGO.map.ports[c]; }), ports = {};
      codes.forEach(function (c) { ports[c] = 'normal'; });
      current = { camera: { fit: codes }, at: rid, ports: ports };
    }
    topBar(rid); sidePanel(rid); dialogue(rid);
    ARGO.world.render(current);
    if (ARGO.opts.pick) pick(ARGO.opts.pick);
  }
  // ?pick=AB-04 or ?pick=NLRTM opens the card of this ship or port (for the screenshots)
  function pick(id) {
    var kind = D.vessels[id] ? 'ship' : 'port', box = $('mapbox').getBoundingClientRect();
    for (var y = 0; y < box.height; y += 2) for (var x = 0; x < box.width; x += 2) {
      var h = ARGO.world.hitTest(x, y);
      if (h && h.kind === kind && h.id === id) { ARGO.world.openCard(h, x, y); return; }
    }
  }

  function start() {
    applyScale();
    if (ARGO.opts.sheet) {
      $('app').hidden = true;
      document.body.classList.add('sheet');
      var el = document.createElement('div'); el.id = 'sheet';
      document.body.appendChild(el);
      ARGO.sprites.sheet(el);
      return;
    }
    ARGO.world.init($('map'), $('labels'), $('legend'));
    sizeMap();
    show();
    window.addEventListener('resize', function () {
      var before = ARGO.S;
      applyScale(); sizeMap();
      if (ARGO.S !== before) show(); else ARGO.world.render(current);
    });
    // labels are measured, so draw again once both fonts are really loaded
    if (document.fonts && document.fonts.load) {
      Promise.all([document.fonts.load('16px Pixelify'), document.fonts.load('16px VT323')]).then(function () {
        ARGO.world.render(current);
        if (ARGO.opts.pick) pick(ARGO.opts.pick);
      });
    }
    ARGO.world.start();
  }

  start();
})();
