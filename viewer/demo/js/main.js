/* main.js: starts the page: URL options, keys, resize, the self-test (plan 6.2, 6.7, 9.2, 10.2).

   URL options:
     ?mode=free&r=REQ-01539&s=filter   this email for this system in its finished state (s defaults to filter;
                                       ?r= alone does the same)
     &p=mail|table|filter|answer|reply|note   one beat of it instead     &tab=email|ships|notebook   force the tab
     ?static=1   no animation, no timers       ?scale=2 or 3   force the pixel scale S
     ?sheet=1    the sprite sheet              ?pick=AB-04 or ?pick=NLRTM   open the card of this ship or port
     ?fit=NLRTM,BEANR   camera on these ports, all with labels (to check that each port sits on its coast)
     ?selftest=1&static=1   run the checks and write the result as JSON into <pre id="selftest">
     ?animtest=1&frames=timer   play the story and some modes with animation; check that each ends in its static
                            picture and that the page is quiet when idle (js/animtest.js, <pre id="animtest">)
     ?frames=timer   animations use a plain 16 ms timer instead of the browser's frame timer (for headless Chrome)
     No option: the short tour from its title (js/tour.js).   ?t=5   the short tour at step 5 (the title is 1)
     ?c=2&b=9    the story at chapter 2, beat 9 (beats count from 1, as in the plan).   ?mode=story   the story from the start
     ?mode=scores (&scroll=tables: scrolled to the tables)   ?mode=about
     ?mode=person&q=3   quiz email 3 (from 1) before the pick;  &pick=B (or X) after that pick   (js/modes.js)
   Keys: → Space Enter next, ← back. Outside the short tour also: 0 to 6 chapters, E T N tabs, F S Q free play /
         scores / play as the person, A or ? about, Esc closes a card.
   The pixel scale S: one game pixel is S screen pixels. S = 2 below 1600 px window width, 3 from 1600 px.
*/
var ARGO = window.ARGO || (window.ARGO = {});

(function () {
  'use strict';
  var q = new URLSearchParams(location.search);
  ARGO.opts = {
    static: q.get('static') === '1', scale: parseInt(q.get('scale'), 10) || 0, sheet: q.get('sheet') === '1',
    pick: q.get('pick'), fit: q.get('fit'), mode: q.get('mode'), r: q.get('r'), s: q.get('s'), p: q.get('p'),
    tab: q.get('tab'), c: q.get('c'), b: q.get('b'), selftest: q.get('selftest') === '1', q: q.get('q'), scroll: q.get('scroll'),
    animtest: q.get('animtest') === '1', frames: q.get('frames'), t: q.get('t')
  };
  var D = ARGO.data, root = document.documentElement.style, size = null;
  function $(id) { return document.getElementById(id); }

  function pickScale() { return ARGO.opts.scale || ((size ? size.w : window.innerWidth) >= 1600 ? 3 : 2); }
  function applyScale() {
    var s = ARGO.S = pickScale(), w = size ? size.w : window.innerWidth;
    root.setProperty('--s', String(s));
    // font sizes in whole pixels (22, 20, 19 and 15 at s = 2)
    root.setProperty('--fs-dialogue', Math.round(11 * s) + 'px');
    root.setProperty('--fs-panel', Math.round(10 * s) + 'px');
    root.setProperty('--fs-table', Math.floor(9.5 * s) + 'px');
    root.setProperty('--fs-small', Math.floor(7.5 * s) + 'px');
    // the map column gets a whole number of pixels, so the canvas never sits on half a pixel
    var gap = 4 * s, inner = Math.max(1100, w) - 2 * gap - (gap + s);
    root.setProperty('--map-w', Math.round(inner * 0.62) + 'px');
    root.setProperty('--tour-map-w', Math.round(inner * 0.43) + 'px');   // the short tour: the mail program is the wide part
  }
  function sizeMap() {
    var box = $('mapbox');
    ARGO.world.resize(box.clientWidth, box.clientHeight, ARGO.S);
  }

  // the story: ?c=2&b=9 opens chapter 2, beat 9; a wrong number warns and opens the nearest beat
  function story() {
    var n = ARGO.story.chapters.length, c = Math.max(0, Math.min(n - 1, parseInt(ARGO.opts.c, 10) || 0));
    var beats = ARGO.story.chapters[c].beats.length, b = Math.max(1, Math.min(beats, parseInt(ARGO.opts.b, 10) || 1));
    if (ARGO.opts.c && (String(c) !== ARGO.opts.c || (ARGO.opts.b && String(b) !== ARGO.opts.b))) console.warn('no story beat c=' + ARGO.opts.c + ' b=' + ARGO.opts.b);
    ARGO.story.open(c, b - 1, false);
  }
  function fitPorts() {   // ?fit=NLRTM,BEANR: the camera on these ports, each with its label (to check the coast)
    var codes = ARGO.opts.fit.split(',').filter(function (c) { return ARGO.map.ports[c]; }), ports = {};
    codes.forEach(function (c) { ports[c] = 'normal'; });
    ARGO.render({ map: { camera: { fit: codes }, at: ARGO.world.order[0], ports: ports }, panel: { rid: null }, say: { who: 'narrator', text: 'Ports: ' + codes.join(', ') } });
  }
  function route() {
    var o = ARGO.opts;
    if (o.fit) return fitPorts();
    if (o.mode === 'scores' || o.mode === 'about') return ARGO.modes.open(o.mode, { scroll: o.scroll });
    if (o.mode === 'person') return ARGO.modes.open('person', { q: (parseInt(o.q, 10) || 1) - 1, pick: ARGO.opts.pick });
    if (o.mode === 'free' || o.r) {
      var rid = o.r && D.requests[o.r] ? o.r : ARGO.world.order[0], sys = o.s && D.decisions[o.s] ? o.s : 'filter';
      if (o.r && !D.requests[o.r]) console.warn('unknown email ' + o.r);
      if (o.s && !D.decisions[o.s]) console.warn('no run log for system ' + o.s);
      return ARGO.modes.open('free', { rid: rid, sys: sys, kind: o.p, tab: o.tab });
    }
    if (o.mode === 'story' || o.c || o.b) return story();
    var n = ARGO.tour.beats.length, t = Math.max(1, Math.min(n, parseInt(o.t, 10) || 1));   // the short tour is the default
    if (o.t && String(t) !== o.t) console.warn('no tour step t=' + o.t);
    if (!n) return story();
    ARGO.tour.open(t - 1, false);
  }
  // ?pick=AB-04 or ?pick=NLRTM opens the card of this ship or port (for the screenshots)
  function pick(id) {
    var kind = D.vessels[id] ? 'ship' : 'port', box = $('mapbox').getBoundingClientRect();
    for (var y = 0; y < box.height; y += 2) for (var x = 0; x < box.width; x += 2) {
      var h = ARGO.world.hitTest(x, y);
      if (h && h.kind === kind && h.id === id) { ARGO.world.openCard(h, x, y); return; }
    }
  }

  function keys(e) {
    if (e.metaKey || e.ctrlKey || e.altKey) return;
    var k = e.key, tabs = { e: 'email', t: 'ships', n: 'notebook' }, modes = { f: 'free', s: 'scores', q: 'person', a: 'about', '?': 'about' };
    if (e.target.closest && e.target.closest('button') && (k === ' ' || k === 'Enter')) return;   // a focused button gets its own click
    if (k === 'ArrowRight' || k === ' ' || k === 'Enter') { e.preventDefault(); ARGO.ui.next(); }
    else if (k === 'ArrowLeft') { e.preventDefault(); ARGO.ui.back(); }
    else if ((ARGO.ui.current() || {}).tour) return;   // the short tour has one path: next and back only
    else if (/^[0-9]$/.test(k) && +k < ARGO.story.chapters.length) ARGO.story.open(+k, 0, true);
    else if (tabs[k.toLowerCase()]) ARGO.ui.showTab(tabs[k.toLowerCase()]);
    else if (modes[k.toLowerCase()] && ARGO.ui.hooks.mode) ARGO.ui.hooks.mode(modes[k.toLowerCase()]);
    else if (k === 'Escape' && !ARGO.modes.escape()) ARGO.ui.closeCard();
  }

  function start() {
    if (ARGO.opts.selftest || ARGO.opts.animtest) size = { w: 1280, h: 720 };   // the checks measure the design size
    applyScale();
    if (ARGO.opts.sheet) {
      $('app').hidden = true;
      document.body.classList.add('sheet');
      var el = document.createElement('div'); el.id = 'sheet';
      document.body.appendChild(el);
      ARGO.sprites.sheet(el);
      return;
    }
    if (size) { $('app').style.width = size.w + 'px'; $('app').style.height = size.h + 'px'; }
    ARGO.world.init($('map'), $('labels'), $('legend'));
    ARGO.ui.init();
    sizeMap();
    route();
    if (ARGO.opts.pick && ARGO.opts.mode !== 'person') pick(ARGO.opts.pick);
    document.addEventListener('keydown', keys);
    window.addEventListener('resize', function () {   // much is measured (table scroll, labels, chart, title scene): draw all again
      if (size) return;
      applyScale(); sizeMap();
      ARGO.render(ARGO.ui.current());
    });
    // labels are measured, so draw again once both fonts are really loaded
    if (document.fonts && document.fonts.load) {
      Promise.all([document.fonts.load('16px Pixelify'), document.fonts.load('16px VT323')]).then(function () {
        if (ARGO.opts.selftest || ARGO.opts.animtest) return;
        ARGO.render(ARGO.ui.current());
        if (ARGO.opts.pick && ARGO.opts.mode !== 'person') pick(ARGO.opts.pick);
      });
    }
    ARGO.world.start();
    var check = ARGO.opts.selftest ? runSelftest : ARGO.opts.animtest ? ARGO.animtest.run : null;
    if (check) { if (document.fonts && document.fonts.ready) document.fonts.ready.then(check); else check(); }
  }

  // ---------- the self-test (plan 10.2): items 2 to 7 here; other files add theirs with ARGO.selftest.add ----------
  function episodeChecks() {
    // items 2, 5 and 6 share one walk: every beat of every stream email for each system with a log, as free play
    // shows it (ARGO.modes.freeState, with the timeline under the map).
    // The map is drawn only for the finished state of each pair (drawing it for every beat takes too long);
    // the map state of every beat is still built and checked.
    var r2 = { ok: true, problems: [], pairs: 0, states: 0, ms: 0 }, r5 = { ok: true, problems: [], measured: 0 }, r6 = { ok: true, problems: [], checked: 0 };
    var seenSay = {}, seenPanel = {}, t0 = performance.now();
    function over(e, axis) { return axis === 'y' ? e.scrollHeight > e.clientHeight + 1 : e.scrollWidth > e.clientWidth + 1; }
    function measure(st, tag) {
      // dialogue: the text must fit its box. Measured once per different text.
      var sk = JSON.stringify(st.say);
      if (!seenSay[sk]) {
        seenSay[sk] = 1; r5.measured++;
        if (over($('talk'), 'y') || over($('talk'), 'x')) r5.problems.push(tag + ': dialogue text overflows');
      }
      // side panel: nothing cut off sideways; the tab body may scroll (it has a visible scroll bar), the rest must fit
      var pk = JSON.stringify(st.panel);
      if (!seenPanel[pk]) {
        seenPanel[pk] = 1; r5.measured++;
        if (over($('tabbody'), 'x')) r5.problems.push(tag + ': side panel is cut off at the side');
        var wide = [].filter.call(document.querySelectorAll('#compare .chip, #tabbody .sub, #tabbody .srow'), function (e) { return over(e, 'x'); });
        if (wide.length) r5.problems.push(tag + ': ' + wide.length + ' chips or ship rows are wider than their box');
        if (over($('side'), 'y') || over($('compare'), 'y')) r5.problems.push(tag + ': side panel is cut off at the bottom');
        var tb = $('tabbody'), head = tb.querySelector('.shiphead'), line = tb.scrollTop + (head ? head.offsetHeight : 0);
        if (tb.scrollTop && [].some.call(tb.querySelectorAll('.ships .srow'), function (r) { return r.offsetTop < line - 1 && r.offsetTop + r.offsetHeight > line + 1; }))
          r5.problems.push(tag + ': a ship row is half hidden under the table head');
        if (over($('answering'), 'x') || over($('top'), 'x')) r5.problems.push(tag + ': top bar overflows');
      }
    }
    ARGO.episode.LOG.forEach(function (sys) {
      ARGO.world.order.forEach(function (rid) {
        r2.pairs++;
        try {
          var states = ARGO.episode.kinds(rid, sys).map(function (k, i) { return ARGO.modes.freeState(rid, sys, i); }).concat([ARGO.modes.freeState(rid, sys, null)]);
          var replyAt = states.map(function (s) { return s.kind; }).indexOf('reply');
          if (replyAt < 0) replyAt = states.length;   // automatic: nothing ever shows right or wrong
          states.forEach(function (st, k) {
            var tag = rid + ' ' + sys + ' ' + st.kind;
            ARGO.render(st, { noMap: k < states.length - 1 });
            r2.states++;
            if (k < replyAt) {
              r6.checked++;
              // the other squares of the timeline may show their verdict; the square of this email must not
              var v = document.querySelectorAll('.verdict:not(.sq), .sq.now.verdict').length, routes = (st.map.routes || []).filter(function (x) { return x.kind === 'empty'; });
              if (v || routes.length || st.sail || st.panel.table.right || st.panel.compare || (st.say.lamp && st.say.lamp !== 'off'))
                r6.problems.push(tag + ': shows the right answer before the reply (' + v + ' verdict elements)');
            }
            measure(st, tag);
          });
        } catch (e) { r2.problems.push(rid + ' ' + sys + ': ' + e.message); }
      });
    });
    r2.ms = Math.round(performance.now() - t0);
    storyChecks(r5, r6, measure, over);
    [r2, r5, r6].forEach(function (r) { r.ok = !r.problems.length; r.problems = r.problems.slice(0, 20); });
    return { 2: r2, 5: r5, 6: r6 };
  }
  // items 5 and 6 for the story: every beat of every chapter, with the map, at 1280 x 720
  function storyChecks(r5, r6, measure, over) {
    function inside(a, b) { return a.left >= b.left - 1 && a.top >= b.top - 1 && a.right <= b.right + 1 && a.bottom <= b.bottom + 1; }
    ARGO.story.chapters.forEach(function (ch, c) {
      var replied = {};
      ch.beats.forEach(function (beat, b) {
        var tag = 'story c' + c + ' b' + (b + 1) + ' ' + beat.kind, st = ARGO.story.stateAt(c, b);
        ARGO.render(st);
        var box = $('mapbox').getBoundingClientRect();   // after the render: the map box is smaller in free play
        measure(st, tag);
        // cards, the full-screen card, the chart and the montage: nothing cut off, and over the map they stay inside it
        ['overlay', 'chart', 'pops', 'cover'].forEach(function (id) {
          var e = $(id);
          if (e.hidden) return;
          r5.measured++;
          if (over(e, 'y') || over(e, 'x')) r5.problems.push(tag + ': #' + id + ' is cut off');
          [].forEach.call(e.querySelectorAll('*'), function (k) { if (k.scrollWidth > k.clientWidth + 1 && getComputedStyle(k).overflow === 'hidden') r5.problems.push(tag + ': text cut off in #' + id); });
          if (id !== 'cover' && !inside(e.getBoundingClientRect(), box)) r5.problems.push(tag + ': #' + id + ' does not fit on the map');
        });
        // the thing the beat is about is in view: in the Ships tab the chosen row, the right row and the NO SHIP stamp
        if (st.panel && (st.panel.tab === 'ships' || st.panel.tab === 'notebook') && !st.cover) {
          var tb = $('tabbody').getBoundingClientRect();
          ['.srow.chosen', '.srow.isright', '.noship', '.note .badge-new', '.note.fired', '.note.now'].forEach(function (q) {
            var k = $('tabbody').querySelector(q);
            if (k && !inside(k.getBoundingClientRect(), tb)) r5.problems.push(tag + ': ' + q + ' is out of view');
          });
        }
        // score before feedback: before the reply beat of an email nothing shows right or wrong
        if (beat.kind === 'reply') replied[beat.rid] = true;
        if (beat.rid && !replied[beat.rid] && beat.kind !== 'compare') {
          r6.checked++;
          var v = document.querySelectorAll('.verdict').length;
          if (v) r6.problems.push(tag + ': ' + v + ' verdict elements before the reply of ' + beat.rid);
        }
      });
    });
  }
  var walk = null;
  function walked() { return walk || (walk = episodeChecks()); }
  ARGO.selftest.add(2, 'every beat of every stream email for each system with a log renders without an error', function () { return walked()[2]; });
  ARGO.selftest.add(3, 'a sea path for every pair of ports the stream needs', function () {
    var p = ARGO.world.checkPaths();
    return { ok: !p.missing.length, pairs: p.pairs, problems: p.missing.map(function (m) { return 'no sea path ' + m; }) };
  });
  ARGO.selftest.add(4, 'every sprite is well formed', function () { var p = ARGO.sprites.check(); return { ok: !p.length, problems: p }; });
  ARGO.selftest.add(5, 'at 1280 x 720 no dialogue text overflows and no side panel content is cut off', function () { return walked()[5]; });
  ARGO.selftest.add(6, 'before the reply beat nothing shows the right answer', function () { return walked()[6]; });

  function runSelftest() {
    var out = { ok: true, items: {}, problems: [] }, t0 = performance.now();
    ARGO.selftest.items.forEach(function (it) {
      var r;
      try { r = it.fn() || { ok: false, problems: ['no result'] }; } catch (e) { r = { ok: false, problems: [e.message] }; }
      r.what = it.what;
      out.items[it.id] = r;
      (r.problems || []).forEach(function (p) { out.problems.push(it.id + ': ' + p); });
      if (!r.ok) out.ok = false;
    });
    // item 7 last: no console warning or error was collected, from the start of the page until now
    var c = ARGO.caught || [];
    out.items['7'] = { ok: !c.length, what: 'no console warning or error', problems: c.slice(0, 20) };
    c.forEach(function (p) { out.problems.push('7: ' + p); });
    if (c.length) out.ok = false;
    out.ms = Math.round(performance.now() - t0);
    out.problems = out.problems.slice(0, 40);
    var pre = document.createElement('pre');
    pre.id = 'selftest';
    pre.textContent = JSON.stringify(out);
    document.body.appendChild(pre);
  }

  start();
})();
