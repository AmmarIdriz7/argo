/* animtest.js: the animation check (plan 6.7 and 9.2). Open the page with ?animtest=1&frames=timer.

   Rule 9.2: every animation ends in exactly the static picture of its beat. This check plays with animation,
   as a presenter would, and compares each end picture with the static one:
     0. the short tour (what the page opens with), one press of → per step, then again with two quick presses;
     1. the whole story, one press of → per beat;
     2. the whole story again, with two quick presses per beat: the second press must end the typing and every
        animation at once, and stay on the same beat;
     3. free play: step through one email whose ship sails, then the next email, then the play button for three
        emails;
     4. play as the person: one pick.
   After each press it waits until nothing moves (at most LIMIT ms of page time). Then it takes a snapshot: the
   screen state, the HTML of every panel (without the classes that only say "is animating": enter, pulse) and a
   hash of the map pixels (shimmer frame fixed). At the end it draws the same screens without animation and
   compares the two snapshots.
   Idle (plan 6.7, no busy loop): after some animations it watches 3 s of page time. The map may redraw for the
   sea shimmer (twice a second); nothing in the page may change.
   With prefers-reduced-motion nothing may move: right after a press nothing is busy (run 2 is left out then).
   The result goes as JSON into <pre id="animtest">: {ok, motion, steps, idle, ms, problems}.
*/
var ARGO = window.ARGO || (window.ARGO = {});

ARGO.animtest = (function () {
  'use strict';
  var LIMIT = 8000, IDLE_MS = 3000, MAX_PAINTS = 7;   // shimmer: 2 redraws a second for 3 s, plus one at the edge
  var IDLE_AT = { 'c1 b5': 1, 'c3 b2': 1, 'c5 b4': 1, 't7': 1, 't15': 1 };   // a ship sails, a barrier blinks, a chart is measured; the tour: a ship sails, the reply cards
  var PARTS = ['top', 'mapbox', 'side', 'strip', 'page', 'dialogue', 'cover'];
  var problems = [], idles = [];
  function $(id) { return document.getElementById(id); }
  function wait(ms) { return new Promise(function (ok) { setTimeout(ok, ms); }); }
  function reduced() { return !!(window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches); }
  function busy() { return ARGO.ui.typing() || ARGO.story.busy() || ARGO.world.busy() || !!document.querySelector('.flying'); }
  function press() { document.dispatchEvent(new KeyboardEvent('keydown', { key: 'ArrowRight', bubbles: true })); }
  function settle(tag) {   // wait until nothing moves by itself
    var t0 = performance.now();
    return Promise.resolve((function poll() {
      if (!busy()) return null;
      if (performance.now() - t0 > LIMIT) { problems.push(tag + ': still moving after ' + LIMIT + ' ms'); return null; }
      return wait(20).then(poll);
    })());
  }

  // ---------- snapshots ----------
  function snap() {
    var app = $('app').cloneNode(true), out = { app: app.className };
    [].forEach.call(app.querySelectorAll('*'), function (e) {
      e.classList.remove('enter', 'pulse');
      if (e.style) e.style.removeProperty('animation-delay');
      if (e.getAttribute('class') === '') e.removeAttribute('class');
      if (e.getAttribute('style') === '') e.removeAttribute('style');
      [].map.call(e.attributes, function (a) { return [a.name, a.value]; }).sort().forEach(function (a) {   // one order
        e.removeAttribute(a[0]); e.setAttribute(a[0], a[1]);
      });
    });
    var play = app.querySelector('#tlplay');
    if (play) play.textContent = '';   // "stop" while the play button runs is right, not an animation
    PARTS.forEach(function (id) { out[id] = app.querySelector('#' + id).outerHTML; });
    out.scroll = $('tabbody').scrollTop + ' ' + $('page').scrollTop;
    out.state = JSON.stringify(ARGO.ui.current());
    out.pixels = ARGO.world.pixels();
    out.flying = String(document.querySelectorAll('.flying').length);
    return out;
  }
  function shot(list, tag) {
    var st = ARGO.ui.current(), s = { tag: tag, snap: snap() };
    if (st.tour) s.tour = st.tour.b;
    else if (st.mode === 'free') s.free = st.free;
    else if (st.mode === 'person') s.person = st.person;
    else s.story = ARGO.story.where();
    list.push(s);
  }
  function staticSnap(s) {   // the same screen, drawn without animation
    if (s.tour !== undefined) ARGO.tour.open(s.tour, false);
    else if (s.story) ARGO.story.open(s.story.c, s.story.b, false);
    else {
      ARGO.ui.setMode(s.free ? 'free' : 'person');
      ARGO.render(s.free ? ARGO.modes.freeState(s.free.rid, s.free.sys, s.free.beat) : ARGO.modes.personState(s.person.q, s.person.pick, s.person.picks));
    }
    return snap();
  }
  function compare(tag, a, b) {
    Object.keys(b).forEach(function (k) {
      if (a[k] === b[k]) return;
      var i = 0;
      while (a[k][i] === b[k][i]) i++;
      problems.push(tag + ': ' + k + ' differs. animated: "' + a[k].slice(Math.max(0, i - 40), i + 60) + '" static: "' + b[k].slice(Math.max(0, i - 40), i + 60) + '"');
    });
  }
  function idle(tag) {   // 3 s of page time after an animation: count map redraws and page changes
    var p0 = ARGO.world.paints(), changes = [];
    var mo = new MutationObserver(function (list) { changes = changes.concat(list); });
    mo.observe(document.body, { subtree: true, childList: true, attributes: true, characterData: true });
    return wait(IDLE_MS).then(function () {
      mo.disconnect();
      var p = ARGO.world.paints() - p0, c = changes[0], on = c && (c.target.nodeType === 3 ? c.target.parentNode : c.target);
      idles.push(tag + ': ' + p + ' map redraws, ' + changes.length + ' page changes');
      if (p > MAX_PAINTS) problems.push(tag + ': ' + p + ' map redraws in ' + IDLE_MS + ' ms while idle');
      if (c) problems.push(tag + ': ' + changes.length + ' page changes while idle (first: ' + c.type + ' on ' + (on.id || on.className || on.nodeName) + ')');
    });
  }

  // ---------- 0, 1 and 2: the tour and the story. A path: its steps by name, how to start it, where it is now ----------
  function storyPath() {
    var steps = [];
    ARGO.story.chapters.forEach(function (ch, c) { ch.beats.forEach(function (x, b) { steps.push('c' + c + ' b' + (b + 1)); }); });
    return { steps: steps, start: function () { ARGO.story.open(0, 0, true); }, where: function () { var w = ARGO.story.where(); return 'c' + w.c + ' b' + (w.b + 1); } };
  }
  function tourPath() {
    return { steps: ARGO.tour.beats.map(function (x, b) { return 't' + (b + 1); }), start: function () { ARGO.tour.open(0, true); },
      where: function () { return (ARGO.ui.current().tour ? 't' : 'not the tour ') + (ARGO.tour.where() + 1); } };
  }
  function pathRun(name, path, twice, shots) {
    var i = 0;
    function step() {
      if (i >= path.steps.length) return null;
      var where = path.steps[i], tag = name + ' ' + where;
      if (i === 0) path.start(); else press();
      if (reduced() && busy()) problems.push(tag + ': something moves with reduced motion');
      var go = !twice ? null : wait(30).then(function () {
        press();
        if (busy()) problems.push(tag + ': the second press did not end every animation');
      });
      return Promise.resolve(go).then(function () { return settle(tag); }).then(function () {
        if (path.where() !== where) problems.push(tag + ': ended on ' + path.where());
        shot(shots, tag);
        i++;
        return !twice && IDLE_AT[where] ? idle(tag) : null;
      }).then(step);
    }
    return step();
  }

  // ---------- 3: free play. REQ-01479: the person changes the ship, and Kehrwieder sails ----------
  function freeRun(shots) {
    var rid = 'REQ-01479', sys = 'filter', kinds = ARGO.episode.kinds(rid, sys), k = 0;
    ARGO.modes.open('free', { rid: rid, sys: sys });
    function tagNow() { var f = ARGO.ui.current().free; return 'free ' + f.rid + ' ' + (f.beat === null ? 'done' : ARGO.episode.kinds(f.rid, f.sys)[f.beat]); }
    function walk() {   // "Step through this email", → for each beat, → to the finished email, → to the next email
      if (k > kinds.length + 1) return null;
      if (k === 0) $('tlstep').click(); else press();
      k++;
      return settle('free step ' + k).then(function () {
        var tag = tagNow();
        shot(shots, tag);
        return /reply$/.test(tag) ? idle(tag) : null;
      }).then(walk);
    }
    function play(m, at) {   // the play button: wait for the next email three times, then stop
      var t0 = performance.now();
      return Promise.resolve((function next() {
        if (ARGO.ui.current().free.rid === at && performance.now() - t0 < LIMIT) return wait(20).then(next);
        return settle('play ' + m);
      })()).then(function () {
        shot(shots, 'play ' + m + ': ' + tagNow());
        if (m < 3) return play(m + 1, ARGO.ui.current().free.rid);
        $('tlplay').click();
        return idle('after play');
      });
    }
    return Promise.resolve(walk()).then(function () { var at = ARGO.ui.current().free.rid; $('tlplay').click(); return play(1, at); });
  }

  // ---------- 4: play as the person, one pick ----------
  function personRun(shots) {
    ARGO.modes.open('person', { q: 0 });
    return settle('person before').then(function () {
      shot(shots, 'person email 1 before the pick');
      $('tabbody').querySelector('.ships .srow').click();   // line A
      return settle('person pick');
    }).then(function () {
      shot(shots, 'person email 1 after the pick');
      return idle('person after the pick');
    });
  }

  function run() {   // after the page has loaded completely (the parser may still add text to the page before)
    if (document.readyState !== 'complete') { window.addEventListener('load', function () { run(); }); return; }
    var t0 = performance.now(), shots = [], twice = [];
    function done() {
      shots.concat(twice).forEach(function (s) { compare(s.tag, s.snap, staticSnap(s)); });
      (ARGO.caught || []).forEach(function (c) { problems.push('console: ' + c); });
      var out = { ok: !problems.length, motion: reduced() ? 'reduced' : 'full', steps: shots.length + twice.length,
        idle: idles, ms: Math.round(performance.now() - t0), problems: problems.slice(0, 40) };
      var pre = document.createElement('pre');
      pre.id = 'animtest';
      pre.textContent = JSON.stringify(out);
      document.body.appendChild(pre);
    }
    Promise.resolve(pathRun('tour', tourPath(), false, shots))
      .then(function () { return reduced() ? null : pathRun('tour twice', tourPath(), true, twice); })
      .then(function () { return pathRun('story', storyPath(), false, shots); })
      .then(function () { return reduced() ? null : pathRun('story twice', storyPath(), true, twice); })
      .then(function () { return freeRun(shots); })
      .then(function () { return personRun(shots); })
      .catch(function (e) { problems.push('error: ' + e.message); })
      .then(done);
  }

  return { run: run };
})();
