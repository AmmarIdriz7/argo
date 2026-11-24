/* tour.js: the short tour. The page opens with it. One path, one button, for people who do not know the project.

   The tour is a list of beats in ARGO.data.story.tour (configs/demo_story.yaml, part `tour`). They are the same
   beat kinds as the story chapters and they are built by the same machine (ARGO.story.step). What is different:
   the screen. A tour state has `tour` set, and ui.js then hides the tabs, the mode buttons and the compare strip.
   The side panel becomes a mock-up of a mail program with Argo in it: the list of emails, the open email with
   its exact text, and Argo the assistant under it (draft reply, send or edit, the note). The four steps of the
   loop are a path in the top bar: 1 an email comes in, 2 Argo drafts the reply, 3 a person checks the draft,
   4 Argo remembers. The dialogue box gets one big Next button.
   The draft is a letter around Argo's real answer. The answer (the ship) is from the run log. The letter around
   it is a fixed template of ours (ui.js, draft), and the tour says so at its first draft.

   ARGO.tour.stateAt(b)       -> the full screen state of tour beat b (0 = the title). Same input, same state.
   ARGO.tour.open(b, animate)    shows that beat and takes over next and back
   ARGO.tour.where()          -> the beat on screen;   ARGO.tour.beats   the beats of data.js

   state.tour = {b, on: [steps lit now], overview: true (the panel explains the steps) or false (it shows the email
                 of the beat), inbox: true (the panel lists the emails of the first day),
                 notes: [ids of the notebook entries the tour has shown so far]}
   Score before feedback holds here too: the tour uses the episode states, so nothing shows right or wrong
   before the reply beat of an email (self-test item 11).
*/
var ARGO = window.ARGO || (window.ARGO = {});

ARGO.tour = (function () {
  'use strict';
  var D = ARGO.data, S = ARGO.story, B = ((D.story && D.story.tour) || { beats: [] }).beats;
  var STEP = { mail: 1, table: 2, filter: 2, answer: 2, compare: 2, reply: 3, note: 4 };   // the loop step of a beat kind
  var at = 0, cache = [];

  function clone(x) { return JSON.parse(JSON.stringify(x)); }
  function reduced() { return ARGO.opts.static || (window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches); }

  function stateAt(b) {
    var beat = B[b];
    if (!beat) throw new Error('no tour step ' + (b + 1));
    if (!cache[b]) {
      var prev = b > 0 ? stateAt(b - 1) : S.blank(D.story.tour);
      var st = S.step(prev, beat), nb = (st.panel && st.panel.notebook) || {};
      if (beat.kind !== 'montage') st.pops = null;
      if (st.map && st.map.camera && st.map.camera.fit && st.map.routes)   // the way of the cargo stays in view (the map is narrow here)
        st.map.camera.routes = st.map.routes.filter(function (x) { return x.kind === 'loaded'; }).map(function (x) { return [x.from, x.to]; });
      if (beat.bars) st.card = { bars: beat.bars };
      if (beat.kind === 'compare' && beat.without) {   // the answer of another version: a strip on the map, with its verdict
        var o = st.panel.compare[0];
        st.card = { place: 'top', title: beat.without, text: ARGO.episode.shipName(o.choice), mark: o.right ? 'RIGHT' : 'WRONG' };
      }
      var notes = ((prev.tour || {}).notes || []).slice();   // the notes shown so far stay in block 4
      (nb.fresh || []).concat(nb.fired || []).forEach(function (id) { if (notes.indexOf(id) < 0) notes.push(id); });
      var on = beat.step !== undefined ? beat.step : (STEP[beat.kind] || []);
      st.tour = { b: b, on: [].concat(on), overview: !!beat.overview || !(st.panel && st.panel.rid) || !!st.cover, inbox: !!beat.inbox, notes: notes };
      st.dots = { count: true, i: b, n: B.length - 2 };   // the title and the end card are not counted
      delete st.story;
      cache[b] = st;
    }
    return clone(cache[b]);
  }

  function open(b, animate) {
    S.finish();
    at = Math.max(0, Math.min(B.length - 1, b));
    var st = stateAt(at), go = !!animate && !reduced();
    ARGO.ui.setMode('tour');
    ARGO.ui.control({ next: next, back: back });
    ARGO.render(st, { animate: go });
    if (go) S.play(st);
  }
  function next() { if (at + 1 < B.length) open(at + 1, true); }
  function back() { if (at > 0) open(at - 1, false); }

  // ---------- self-test item 11: every tour beat renders, fits at 1280 x 720, and hides the answer before the reply ----------
  ARGO.selftest.add(11, 'the short tour: every step renders, nothing is cut off, nothing shows right or wrong before the reply', function () {
    var r = { ok: true, problems: [], beats: 0 }, replied = {};
    function $(id) { return document.getElementById(id); }
    function over(e) { return e.scrollHeight > e.clientHeight + 1 || e.scrollWidth > e.clientWidth + 1; }
    B.forEach(function (beat, b) {
      var tag = 'tour step ' + (b + 1) + ' ' + beat.kind;
      try {
        ARGO.render(stateAt(b));
        r.beats++;
        var box = $('mapbox').getBoundingClientRect();
        if (over($('talk'))) r.problems.push(tag + ': dialogue text overflows');
        if (over($('tabbody'))) r.problems.push(tag + ': the mail window does not fit');
        var mp = document.querySelector('.mpane');
        if (mp && over(mp)) r.problems.push(tag + ': the email and Argo do not fit under each other (' + (mp.scrollHeight - mp.clientHeight) + ' px too tall, ' + (mp.scrollWidth - mp.clientWidth) + ' px too wide)');
        if (over($('path')) || $('path').getBoundingClientRect().right > $('deep').getBoundingClientRect().left) r.problems.push(tag + ': the path in the top bar does not fit');
        if ($('nav').getBoundingClientRect().right > $('dialogue').getBoundingClientRect().right) r.problems.push(tag + ': the Next button is cut off');
        ['overlay', 'pops', 'cover'].forEach(function (id) {
          var e = $(id), q = e.getBoundingClientRect();
          if (e.hidden) return;
          if (over(e)) r.problems.push(tag + ': #' + id + ' is cut off');
          if (id !== 'cover' && (q.left < box.left - 1 || q.top < box.top - 1 || q.right > box.right + 1 || q.bottom > box.bottom + 1)) r.problems.push(tag + ': #' + id + ' does not fit on the map');
        });
        if (beat.kind === 'reply') replied[beat.rid] = true;
        if (beat.rid && !replied[beat.rid] && document.querySelectorAll('.verdict').length) r.problems.push(tag + ': shows right or wrong before the reply of ' + beat.rid);
        if (beat.bars && !document.querySelector('#overlay .tag-extra')) r.problems.push(tag + ': the bars name an extra system but show no EXTRA tag');
      } catch (e) { r.problems.push(tag + ': ' + e.message); }
    });
    if (B.length < 3) r.problems.push('the tour has no beats (configs/demo_story.yaml, part tour)');
    r.ok = !r.problems.length;
    return r;
  });

  return { beats: B, stateAt: stateAt, open: open, where: function () { return at; } };
})();
