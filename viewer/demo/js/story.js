/* story.js: the story player (plan 5.4, 5.5, 9.2). Seven chapters, numbered 0 to 6, from ARGO.data.story.

   ARGO.story.stateAt(c, b)  -> the full screen state of beat b (0 = the first) of chapter c (ui.js top comment).
                                A beat keeps what the earlier beats of its chapter put on the screen, so the state
                                is made by walking the chapter from its first beat. Same input, same state.
   ARGO.story.open(c, b, animate)   shows that beat and takes over next and back (ARGO.ui.control)
   ARGO.story.resume()       back to the story where it was left (the Story button, Esc on Scores or About)
   ARGO.story.chapters       the chapters of data.js;  ARGO.story.where() -> {c, b}
   ARGO.story.step(prev, beat), blank(chapter), play(state), finish()   the same machine for the short tour (js/tour.js)

   Beat kinds: title and end (a card over the whole screen), say, the episode beats mail, table, filter, answer,
   reply, note (made by ARGO.episode with the story's words), event (news or memo with its exact text, and the
   change on the map), note after news, compare, montage, chart. The texts are already filled in by the builder
   (src/argo/eval/demo_story.py): no number is typed here.

   Animation (only with next, never with ?static=1 or reduced motion): the camera glides, the envelope flies from
   the load port to the top bar, the cursor glides to the chosen ship, the ship sails after the reply, the barrier
   blinks, the news card drops in, the EXTRA tag pulses, montage cards come one after another. Each one ends in
   exactly the static state of its beat. Next during an animation ends it at once (ARGO.ui.hooks.finish).
*/
var ARGO = window.ARGO || (window.ARGO = {});

ARGO.story = (function () {
  'use strict';
  var D = ARGO.data, W = ARGO.world, E = ARGO.episode;
  var CH = (D.story && D.story.chapters) || [];
  var SHORT = { calc: 'Calculator', once: 'Trained once', reads: 'Reads notebook', filter: 'Notebook + code', replay: 'With replay', noreplay: 'No replay' };
  var EPISODE = { mail: 1, table: 1, filter: 1, answer: 1, reply: 1, note: 1 };
  var pos = { c: 0, b: 0 }, live = [];

  function clone(x) { return JSON.parse(JSON.stringify(x)); }
  function reduced() { return ARGO.opts.static || (window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches); }
  function day(iso) { return W.fmtDay(iso) + ' ' + iso.slice(0, 4); }
  function firstAfter(iso) { return W.order.filter(function (r) { return D.requests[r].t >= iso; })[0] || W.order[W.order.length - 1]; }
  function eventOf(id) { return D.events.filter(function (e) { return e.source_id === id; })[0]; }
  function extraNames(beat) { return (beat.extra || []).map(function (k) { return D.systems[k].name; }); }
  function sayOf(beat) {
    return { who: beat.who || 'narrator', lamp: 'off', text: beat.text || '', small: beat.small || '', lock: !!beat.lock, extra: extraNames(beat) };
  }
  function lineOf(rid, id) { return id === 'NO_SHIP' ? 'X' : (D.requests[rid].table.filter(function (x) { return x[1] === id; })[0] || ['?'])[0]; }

  // the top bar of a chapter before its first email: the email, news or (for charts) the whole stream
  function chapterTop(ch) {
    for (var i = 0; i < ch.beats.length; i++) {
      var b = ch.beats[i], rid = b.rid || (b.requests || [])[0];
      if (rid) return { week: D.requests[rid].week, day: day(D.requests[rid].t) };
      if (b.news) { var ev = eventOf(b.news); return { week: ev.week, day: day(ev.date) }; }
      if (b.kind === 'chart') return streamTop();
    }
    return { week: 1, day: day(D.requests[W.order[0]].t) };
  }
  function streamTop() {
    var m = D.meta.stream;
    return { day: 'Weeks 1 to ' + m.weeks + ' · ' + W.fmtDay(m.first + 'T00:00:00Z').slice(4) + ' to ' + W.fmtDay(m.last + 'T00:00:00Z').slice(4) + ' ' + m.last.slice(0, 4) };
  }

  // ---------- one beat on top of the state of the beat before ----------
  function step(prev, beat) {
    var st = clone(prev), k = beat.kind;
    st.kind = k; st.card = null; st.cover = null; st.sail = null; st.pulse = !!beat.pulse;
    if (k === 'title' || k === 'end') {
      st.cover = { title: beat.title, text: beat.text, small: beat.small, buttons: beat.buttons, big: !!beat.big };
      st.say = sayOf({ text: beat.title });
      st.chart = null; st.pops = null;
      return st;
    }
    if (EPISODE[k] && !beat.news) {
      var own = {};
      ['text', 'small', 'who'].forEach(function (f) { if (beat[f]) own[f] = beat[f]; });
      var opts = { say: {}, compare: [] };
      opts.say[k] = own;
      var e = E.at(beat.rid, beat.system, k, opts);
      if (prev.highlight && prev.highlight.rid === beat.rid) e.panel.table.highlight = prev.highlight.what;
      if (beat.highlight) e.panel.table.highlight = beat.highlight;
      e.say.extra = extraNames(beat);
      e.highlight = e.panel.table.highlight ? { rid: beat.rid, what: e.panel.table.highlight } : null;
      if (k !== 'reply') e.sail = null;
      return e;
    }
    st.say = sayOf(beat);
    st.chart = null; st.pops = null;
    if (k === 'say' && beat.fit) st.map = fitMap(beat.fit, beat.rid || st.map.at);   // the fleet of the beat's own moment
    if (k === 'say' && beat.faces) st.card = { faces: beat.faces };
    if (k === 'say' && beat.list) listBeat(st, beat);
    if (k === 'say' && beat.tab) {   // show one email, its table or the notebook at that email in the side panel
      var rid = beat.rid || st.panel.rid;
      st.panel = { tab: beat.tab, rid: rid, table: {}, compare: null, notebook: { system: 'filter', at: rid, fresh: [], fired: [] } };
      st.top = { week: D.requests[rid].week, day: day(D.requests[rid].t), system: null };
    }
    if (k === 'event') eventBeat(st, beat);
    if (k === 'note') newsNote(st, beat);
    if (k === 'compare') return compareBeat(st, beat);
    if (k === 'montage') return beat.montage === 'silent' ? silentMontage(st, beat) : weekMontage(st, beat);
    if (k === 'chart') {   // the chart over the map, its numbers as a table in the side panel
      st.chart = { type: beat.chart, systems: beat.systems, week: beat.week, ceiling: beat.ceiling };
      st.panel = { numbers: st.chart };
      st.top = streamTop();
    }
    if (k === 'say' && prev.chart) st.chart = Object.assign({}, prev.chart, { focus: beat.focus || null });   // keep it, maybe lit
    if (k === 'say' && prev.pops) st.pops = prev.pops;
    return st;
  }
  // a list in the side panel: our fleet at the email on the map, or the corrections of one week (and that week's map)
  function listBeat(st, beat) {
    var at = st.map.at, rows;
    if (beat.list === 'fleet') {
      var fleet = W.fleetAt(at), ids = Object.keys(fleet);
      rows = ids.map(function (s) {
        var v = D.vessels[s], f = fleet[s];
        return { head: v.name, text: v.size + ' · built ' + v.built + (v.scrubber ? ' · scrubber' : '') + ' · free at ' + W.portName(f.port) + (f.busy ? ' from ' + W.fmtDay(f.free).slice(4) : ' now') };
      });
      st.panel = { list: { title: 'Our fleet on ' + W.fmtDay(D.requests[at].t).slice(4) + ': ' + ids.length + ' ships', hint: 'Where each ship is free, from the fleet table Argo sees.', rows: rows } };
      return;
    }
    var sys = beat.system, week = W.order.filter(function (r) { return D.requests[r].week === beat.week && D.decisions[sys][r].reply; });
    at = week[week.length - 1];
    st.map = { camera: { whole: true }, at: at };
    st.top = { week: beat.week, day: day(D.requests[at].t), system: null };
    rows = week.filter(function (r) { return !D.decisions[sys][r].reply.ok; }).map(function (r) {
      return { head: W.fmtDay(D.requests[r].t).slice(4) + ' · ' + D.requests[r].customer, text: '"' + D.decisions[sys][r].reply.msg + '"' };
    });
    st.panel = { list: { title: 'Week ' + beat.week + ': ' + rows.length + ' corrections in ' + week.length + ' replies',
      hint: 'The replies where the person changed the answer of ' + D.systems[sys].name + '. Each week the model is retrained on the new week.', rows: rows } };
  }
  function fitMap(codes, at) {
    var ports = {};
    codes.forEach(function (c) { ports[c] = 'normal'; });
    return { camera: { fit: codes }, at: at || W.order[0], ports: ports, closed: W.closedAt(at || W.order[0]) };
  }
  // news or a memo: its exact text on a strip, and the change on the map
  function eventBeat(st, beat) {
    var ev = eventOf(beat.news), at = firstAfter(ev.date), fx = ev.effect || {};
    var port = fx.port_closed || fx.port_open;
    st.map = port ? fitMap(beat.fit || [port], at) : { camera: { whole: true }, at: at };
    if (fx.ships_join) st.map.dim = Object.keys(W.fleetAt(at)).filter(function (s) { return D.vessels[s].from.slice(0, 10) < ev.day; });
    st.top = { week: ev.week, day: day(ev.date), system: null };
    var before = W.order[Math.max(0, W.order.indexOf(at) - 1)];   // the notebook just before the news comes in
    st.panel = { tab: 'notebook', rid: null, compare: null, notebook: { system: 'filter', at: before, fresh: [], fired: [] } };
    st.card = { place: 'top', icon: ev.title ? 'memo' : 'newspaper', title: ev.title || 'News of ' + W.fmtDay(ev.date).slice(4),
      text: ev.text, small: 'The exact text, as Argo got it.' };
  }
  // the notebook right after news: the new entry is NEW, the entry it replaces is retired (struck through)
  function newsNote(st, beat) {
    var fresh = (D.notebook.filter || []).filter(function (e) { return e.source === beat.news; });
    var gone = fresh.map(function (e) { return e.replaces; }).filter(Boolean);
    st.top.system = 'filter';   // whose notebook this is
    st.panel = { tab: 'notebook', rid: st.panel.rid, table: st.panel.table, compare: null,
      notebook: { system: 'filter', at: fresh[0].seen_from, fresh: fresh.map(function (e) { return e.id; }), fired: [], showRetired: false, retiredNow: gone } };
  }
  function compareBeat(st, beat) {
    var e = E.at(beat.rid, beat.system, 'reply', { compare: beat.systems, say: { reply: sayOf(beat) } });
    e.kind = 'compare'; e.sail = null; e.highlight = st.highlight;
    e.panel.compare.forEach(function (c) { c.cursor = c.choice !== 'NO_SHIP'; });
    e.map.cursors = e.map.cursors.concat(e.panel.compare.filter(function (c) { return c.cursor; }).map(function (c) { return { ship: c.choice, system: c.system }; }));
    return e;
  }
  // chapter 4: every reply "No. Take ..." to the system, as small cards over Brazil
  function silentMontage(st, beat) {
    var f = D.facts.silent;
    st.map = fitMap(beat.fit, f.requests[f.requests.length - 1]);
    st.top = streamTop();
    st.pops = { title: 'Replies with no reason', counter: { n: f.n, label: 'replies like this' },
      items: f.requests.map(function (r) { return { head: W.fmtDay(D.requests[r].t).slice(4) + ' · ' + D.requests[r].customer, text: '"' + D.decisions[f.system][r].reply.msg + '"' }; }) };
    return st;
  }
  // chapter 5: three emails of one week, two systems, two cursors
  function weekMontage(st, beat) {
    var last = beat.requests[beat.requests.length - 1], sys = beat.systems;
    var e = E.at(last, sys[sys.length - 1], 'reply', { compare: sys, say: { reply: sayOf(beat) } });
    e.kind = 'montage'; e.sail = null; e.top.system = null;
    e.panel.compare.forEach(function (c) { c.cursor = c.choice !== 'NO_SHIP'; });
    e.map.cursors = e.panel.compare.filter(function (c) { return c.cursor; }).map(function (c) { return { ship: c.choice, system: c.system }; });
    e.pops = { title: 'Week ' + D.requests[last].week + ': ' + beat.requests.length + ' emails', items: beat.requests.map(function (r) {
      var q = D.requests[r];
      return { head: W.fmtDay(q.t).slice(4) + ' · ' + W.portName(q.cargo.load) + ' to ' + q.cargo.discharge.map(W.portName).join(', '),
        lines: sys.map(function (s) { var c = D.decisions[s][r].c; return { right: c === q.correct, extra: D.systems[s].extra,
          text: SHORT[s] + ': line ' + lineOf(r, c) + ' · ' + E.shipName(c) }; }) };
    }) };
    return e;
  }

  // the empty screen before the first beat of a chapter (or of the short tour, js/tour.js)
  function blank(ch) { return { top: chapterTop(ch), map: { camera: { whole: true }, at: W.order[0] }, panel: { tab: 'email', rid: null }, say: {} }; }
  var cache = {};
  function stateAt(c, b) {
    var ch = CH[c];
    if (!ch || !ch.beats[b]) throw new Error('no beat ' + (b + 1) + ' in chapter ' + c);
    var key = c + '.' + b;
    if (!cache[key]) {
      var st = b > 0 ? stateAt(c, b - 1) : blank(ch);
      st = step(st, ch.beats[b]);
      st.dots = { i: b, n: ch.beats.length };
      st.story = { c: c, b: b };
      cache[key] = st;
    }
    return clone(cache[key]);
  }

  // ---------- the player ----------
  function open(c, b, animate) {
    finish();
    pos = { c: c, b: b };
    var st = stateAt(c, b), go = animate && !reduced();
    ARGO.ui.setMode('story');
    ARGO.ui.control({ next: next, back: back });
    ARGO.render(st, { animate: go });
    if (go) play(st);
  }
  function next() {
    if (pos.b + 1 < CH[pos.c].beats.length) open(pos.c, pos.b + 1, true);
    else if (pos.c + 1 < CH.length) open(pos.c + 1, 0, true);
  }
  function back() {
    if (pos.b > 0) open(pos.c, pos.b - 1, false);
    else if (pos.c > 0) open(pos.c - 1, CH[pos.c - 1].beats.length - 1, false);
  }

  // ---------- animation: each one registers how to end it at once ----------
  function later(ms, done) { var t = setTimeout(function () { end(); }, ms), end = function () { clearTimeout(t); live.splice(live.indexOf(end), 1); done(); }; live.push(end); }
  function cssOnce(nodes, cls, ms, delay) {
    [].forEach.call(nodes, function (n, i) { n.classList.add(cls); if (delay) n.style.animationDelay = i * delay + 'ms'; });
    later(ms + (delay || 0) * nodes.length, function () { [].forEach.call(nodes, function (n) { n.classList.remove(cls); n.style.animationDelay = ''; }); });
  }
  function finish() {
    var busy = live.length > 0 || W.busy();
    while (live.length) live[0]();
    if (busy) W.stop();
    return busy;
  }
  function play(st) {
    var $ = function (id) { return document.getElementById(id); };
    if (st.cover) cssOnce([$('cover')], 'enter', 400);
    if (st.card && st.card.place === 'top') cssOnce([$('overlay')], 'enter', 500);
    if (st.pulse) cssOnce(document.querySelectorAll('#dialogue .tag-extra, #answering .tag-extra'), 'pulse', 1300);
    if (st.pops) {
      var items = $('pops').querySelectorAll('.pop'), num = $('pops').querySelector('.counter .num');
      cssOnce(items, 'enter', 300, 140);
      if (num) items.forEach(function (it, i) { later(i * 140, function () { num.textContent = String(Math.round((i + 1) * st.pops.counter.n / items.length)); }); });
    }
    if (st.kind === 'mail') envelope(st);
  }
  function envelope(st) {   // from the load port on the map to the date in the top bar (the tour: to step 1 of its panel)
    var box = document.getElementById('mapbox').getBoundingClientRect();
    var to = (document.querySelector('#app.tour .lstep.s1 .lava') || document.getElementById('when')).getBoundingClientRect();
    var p = W.screenOf(D.requests[st.rid].cargo.load), S = ARGO.S;
    var env = ARGO.sprites.big(ARGO.sprites.get('envelope'), 2 * S);
    env.className = 'flying';
    document.body.appendChild(env);
    var x0 = box.left + p.x - env.width / 2, y0 = box.top + p.y - env.height / 2;
    env.style.left = x0 + 'px'; env.style.top = y0 + 'px';
    if (env.animate) env.animate([{ transform: 'translate(0, 0)' }, { transform: 'translate(' + Math.round(to.left - x0) + 'px,' + Math.round(to.top - y0) + 'px)', opacity: 0.2 }],
      { duration: 800, easing: 'cubic-bezier(.3,0,.2,1)', fill: 'forwards' });
    later(800, function () { env.remove(); });
  }

  // next ends every running animation first; the mode buttons of the top bar and of the end card (js/modes.js)
  ARGO.ui.hooks.finish = finish;
  ARGO.ui.hooks.mode = function (name) { if (name === 'story') resume(); else if (name === 'tour') ARGO.tour.open(0, false); else ARGO.modes.open(name); };
  function resume() { open(pos.c, pos.b, false); }

  // ---------- self-test item 1: every beat of every chapter renders, and shows EXTRA when it names that system ----------
  ARGO.selftest.add(1, 'every beat of every chapter renders without an error', function () {
    var r = { ok: true, problems: [], beats: 0 };
    CH.forEach(function (ch, c) {
      ch.beats.forEach(function (beat, b) {
        try {
          ARGO.render(stateAt(c, b));
          r.beats++;
          var shown = [].filter.call(document.querySelectorAll('.tag-extra'), function (t) { return t.offsetParent !== null; });
          if (beat.extra.length && !shown.length && !document.querySelector('#cover:not([hidden])'))
            r.problems.push('chapter ' + c + ' beat ' + (b + 1) + ' names an extra system but shows no EXTRA tag');
        } catch (e) { r.problems.push('chapter ' + c + ' beat ' + (b + 1) + ': ' + e.message); }
      });
    });
    r.ok = !r.problems.length;
    return r;
  });

  return { chapters: CH, stateAt: stateAt, open: open, resume: resume, where: function () { return { c: pos.c, b: pos.b }; },
    busy: function () { return live.length > 0; },
    step: step, blank: blank, play: play, finish: finish };   // for the short tour (js/tour.js): the same beats, its own path
})();
