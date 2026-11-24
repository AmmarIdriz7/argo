/* modes.js: the modes after the story (plan 5.6, 5.7, 6.7, 9.2): free play, scores, About, play as the person.

   Every mode is a screen state like the story's (ui.js top comment), with `mode` set, drawn by ARGO.render:
     ARGO.modes.freeState(rid, sys, beat)    free play: one email for one system. beat null: the finished email;
                                             beat 0, 1, ...: one beat while stepping through it
     ARGO.modes.pageState("scores" | "about")
     ARGO.modes.personState(q, pick, picks)  play as the person: quiz email q (0 = the first). pick: null before the
                                             pick, else a line letter ("A", ... or "X" for no ship). picks: {q: letter}
                                             of the emails answered so far (for the tally)
   ARGO.render calls ARGO.ui.hooks.before(state) first. Here it draws the strip under the map (the timeline of free
   play, or the pick bar of play as the person) and the page over map and side panel (Scores, About).

   ARGO.modes.open(name, args)   switch mode: "free" {rid, sys, kind or beat, tab}, "scores" {scroll: "tables"},
                                 "about", "person" {q, pick}, "story" (back to where the story was left)
   ARGO.modes.escape() -> bool   Esc: close Scores or About and go back to where the person was

   The timeline: one square per stream email, in 8 week blocks. Right: a filled square. Wrong: a hollow square.
   Automatic email (no ship can do it): a small grey dot. The email on screen has a dark frame. While stepping
   through an email, before the reply, its own square shows no verdict (gold), so the answer stays hidden.
   Every element that shows right or wrong has the class "verdict" (plan rule 6, ui.js).
*/
var ARGO = window.ARGO || (window.ARGO = {});

ARGO.modes = (function () {
  'use strict';
  var D = ARGO.data, W = ARGO.world, E = ARGO.episode, TXT = D.story || {};
  var ORDER = W.order, POS = {}, LOG = E.LOG, QUIZ = D.quiz || [];
  ORDER.forEach(function (r, i) { POS[r] = i; });
  var ALL = ['base', 'calc', 'once', 'reads', 'filter', 'replay', 'noreplay', 'both', 'ceiling'].filter(function (s) { return D.systems[s]; });
  var SHORT = { calc: 'Calculator', once: 'Trained once', reads: 'Reads notebook', filter: 'Notebook + code', replay: 'Weekly, replay',
    noreplay: 'Weekly, no replay', both: 'Notebook + weekly', base: 'Base model', ceiling: 'Ceiling' };
  var PAUSE = 2600;   // play: the calm pause between two emails, in ms
  var rightOf = ARGO.charts.rightOf;
  var last = { free: null, person: 0 }, back = null, picks = {}, playing = false, timer = 0, built = { strip: null, page: null };

  function $(id) { return document.getElementById(id); }
  function add(parent, tag, cls, text) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text !== undefined && text !== null) e.textContent = text;
    return parent.appendChild(e);
  }
  function button(parent, cls, text, fn, title) {
    var b = add(parent, 'button', cls, text);
    if (title) b.title = title;
    b.addEventListener('click', function (e) { e.stopPropagation(); fn(); });
    return b;
  }
  function extraTag(parent) { return add(parent, 'span', 'tag-extra', 'EXTRA'); }
  function sysName(parent, s, short) { add(parent, 'span', null, short ? SHORT[s] : D.systems[s].name); if (D.systems[s].extra) extraTag(parent); }
  function pts(x) { return (x < 0 ? '−' : x > 0 ? '+' : '') + Math.abs(x).toFixed(1); }
  function rng(lo, hi) { return pts(lo).replace('+', '') + ' to ' + pts(hi).replace('+', ''); }
  function day(iso) { return W.fmtDay(iso).slice(4); }
  // a text from the story file: `code` in backticks, and an EXTRA tag after the first name of an extra system
  function words(parent, tag, cls, text) {
    var p = add(parent, tag, cls);
    text.split('`').forEach(function (part, i) { if (i % 2) add(p, 'code', null, part); else p.appendChild(document.createTextNode(part)); });
    ARGO.ui.tagExtra(p);
    return p;
  }
  function verdictOf(rid, sys) {
    var r = D.requests[rid];
    return r.automatic ? 'auto' : D.decisions[sys][rid].c === r.correct ? 'ok' : 'bad';
  }
  function lineShip(r, letter) {
    if (letter === 'X') return 'NO_SHIP';
    var row = r.table.filter(function (x) { return x[0] === letter; })[0];
    if (!row) throw new Error('no line ' + letter + ' in this table');
    return row[1];
  }
  function lineOf(r, id) { return id === 'NO_SHIP' ? 'X' : (r.table.filter(function (x) { return x[1] === id; })[0] || ['?'])[0]; }

  // ---------- the screen states (plain functions of their arguments) ----------
  function freeState(rid, sys, beat) {
    if (beat === undefined) beat = null;
    var st = beat === null ? E.finished(rid, sys) : E.at(rid, sys, E.kinds(rid, sys)[beat]);
    if (beat !== null && st.kind !== E.kinds(rid, sys)[beat]) throw new Error(rid + ' has no beat ' + beat);
    if (beat === null) st.sail = null;   // moving from email to email: no sailing ship, only the camera
    st.top.day += ' · email ' + (POS[rid] + 1) + ' / ' + ORDER.length;
    st.mode = 'free';
    st.free = { rid: rid, sys: sys, beat: beat };
    return st;
  }
  function pageState(name, scroll) {
    var about = name === 'about';
    return { mode: name, kind: name, scroll: scroll || null, top: { day: (TXT[name] || {}).title || name }, map: { camera: { whole: true }, at: ORDER[0] }, panel: { rid: null },
      say: { who: 'narrator', lamp: 'off', text: about ? 'Where every number comes from, and what it does not show.' : 'Every number here comes from the run files. Its n is next to it.',
        small: about ? 'Esc: back to where you were.' : 'A or ?: where the numbers come from. Esc: back to where you were.' } };
  }
  function personState(q, pick, given) {
    var rid = QUIZ[q], r = D.requests[rid];
    if (!r) throw new Error('no quiz email ' + q);
    var st;
    if (!pick) {   // before the pick: the email, the table and the notebook of that day; nothing about the answer
      st = E.at(rid, 'filter', 'table');
      st.say = { who: 'narrator', lamp: 'off', text: 'You are the person now. Which ship would you take?',
        small: 'Click a line in the table or a button under the map. The Notebook tab shows the notes of that day.' };
    } else {
      var mine = lineShip(r, pick), d = D.decisions.filter[rid];
      st = E.at(rid, 'filter', 'reply', { compare: ['calc', 'filter'] });
      st.panel.table.choice = mine; st.panel.table.right = r.correct; st.panel.table.stamp = null;
      st.map.cursors = mine === 'NO_SHIP' ? [] : [{ ship: mine, color: '--gold' }];
      st.sail = null;
      st.say = { who: 'person', lamp: 'off', text: d.reply.msg, extra: [D.systems.filter.name],
        small: D.systems.filter.name + ' suggested ' + E.shipName(d.c) + '. The person took ' + E.shipName(r.correct) + ' (line ' + lineOf(r, r.correct) + ').' };
      if (q === QUIZ.length - 1) st.card = { title: 'That was the last email', text: tally(Object.assign({}, given, { [q]: pick })).map(function (t) { return t.who + ': ' + t.text; }).join('. ') + '.',
        small: 'Below the map: back to the story, or free play with every email.' };
    }
    st.mode = 'person'; st.kind = pick ? 'person-after' : 'person'; st.dots = null;
    st.top = { week: r.week, day: st.top.day, system: null };
    st.panel.tab = 'ships';
    st.person = { q: q, pick: pick || null, picks: given || {} };
    return st;
  }
  // right answers over the answered quiz emails: you, the calculator, notebook + simple code
  function tally(given) {
    var qs = Object.keys(given), n = qs.length, k = { you: 0, calc: 0, filter: 0 };
    qs.forEach(function (q) {
      var rid = QUIZ[q], r = D.requests[rid];
      if (lineShip(r, given[q]) === r.correct) k.you++;
      ['calc', 'filter'].forEach(function (s) { if (D.decisions[s][rid].c === r.correct) k[s]++; });
    });
    return [{ who: 'You', text: rightOf(k.you, n) }, { who: D.systems.calc.name, text: rightOf(k.calc, n) },
      { who: D.systems.filter.name, sys: 'filter', text: rightOf(k.filter, n) }];
  }

  // ---------- before every render: the layout of the mode, the strip and the page ----------
  function before(st) {
    var m = st.mode || null, app = $('app');
    ['free', 'person', 'scores', 'about'].forEach(function (k) { app.classList.toggle('m-' + k, m === k); });
    var strip = $('strip'), page = $('page');
    strip.hidden = m !== 'free' && m !== 'person';
    page.hidden = m !== 'scores' && m !== 'about';
    if (strip.hidden && built.strip) { strip.textContent = ''; strip.className = 'panel'; delete strip.dataset.week; built.strip = null; }   // nothing left behind
    if (page.hidden && built.page) { page.textContent = ''; built.page = null; }
    if (m === 'free') timeline(st.free);
    if (m === 'person') pickBar(st.person);
    if (m === 'scores' || m === 'about') fillPage(m, st.scroll);
    var box = $('mapbox'), cv = $('map');   // the strip takes height from the map: give the map its new size
    if (cv.width !== box.clientWidth || cv.height !== box.clientHeight) W.resize(box.clientWidth, box.clientHeight, ARGO.S);
  }

  // ---------- free play: the timeline ----------
  function timeline(f) {
    var box = $('strip'), key = 'free ' + f.sys + ' ' + ARGO.S;
    if (built.strip !== key) { buildTimeline(box, f.sys); built.strip = key; }
    var r = D.requests[f.rid], ks = E.kinds(f.rid, f.sys), replyAt = ks.indexOf('reply');
    var hide = f.beat !== null && replyAt >= 0 && f.beat < replyAt;   // score before feedback while stepping
    [].forEach.call(box.querySelectorAll('.sq.now'), function (q) { q.classList.remove('now', 'hide'); if (q.dataset.v !== 'auto') q.classList.add('verdict'); });
    var sq = box.querySelector('.sq[data-rid="' + f.rid + '"]');
    sq.classList.add('now');
    if (hide) sq.classList.remove('verdict'), sq.classList.add('hide');
    $('tlsys').value = f.sys;
    $('tlstep').textContent = f.beat === null ? 'Step through this email' : 'Show it all';
    $('tlstep').disabled = false;
    $('tlplay').textContent = playing ? '■ stop' : '▶ play';
    box.querySelector('.tlctl .tag-extra').hidden = !D.systems[f.sys].extra;
    box.dataset.week = r.week;
  }
  function buildTimeline(box, sys) {
    box.textContent = '';
    box.className = 'panel tl';
    var ctl = add(box, 'div', 'tlctl'), r1 = add(ctl, 'div', 'r');
    button(r1, 'btn', '◀', function () { move(-1); }, 'the email before (←)');
    var pl = button(r1, 'btn', '▶ play', togglePlay, 'one email after another; any key or click stops');
    pl.id = 'tlplay';
    if (ARGO.opts.static) { pl.disabled = true; pl.title = 'no animation with ?static=1'; }
    button(r1, 'btn', '▶', function () { move(1); }, 'the next email (→)');
    var lg = add(r1, 'span', 'tllegend');
    add(lg, 'i', 'sq ok'); add(lg, 'span', null, 'right');
    add(lg, 'i', 'sq bad'); add(lg, 'span', null, 'wrong');
    add(lg, 'i', 'sq auto'); add(lg, 'span', null, 'auto');
    lg.title = 'filled: right · hollow: wrong · dot: automatic email (no ship can do it)';
    var r2 = add(ctl, 'div', 'r'), sel = add(r2, 'select', 'pick');
    sel.id = 'tlsys'; sel.title = 'which version of Argo answers';
    LOG.forEach(function (s) { add(sel, 'option', null, D.systems[s].name).value = s; });
    sel.addEventListener('change', function () { var f = cur(); if (f) showFree(f.rid, sel.value, null, false); });
    extraTag(r2);
    var r3 = add(ctl, 'div', 'r');
    button(r3, 'btn', 'Step through this email', function () { var f = cur(); if (f) showFree(f.rid, f.sys, f.beat === null ? 0 : null, f.beat === null); }).id = 'tlstep';
    var weeks = add(box, 'div', 'tlweeks'), blocks = {};
    for (var w = 1; w <= D.meta.stream.weeks; w++) {
      var wk = add(weeks, 'div', 'wk'), head = add(wk, 'div', 'wkh');
      D.events.filter(function (e) { return e.week === w; }).forEach(flag.bind(null, head));
      add(head, 'span', 'wkn', 'Week ' + w);
      blocks[w] = add(wk, 'div', 'sqs');
    }
    ORDER.forEach(function (rid) {
      var r = D.requests[rid], v = verdictOf(rid, sys), q = add(blocks[r.week], 'i', 'sq ' + v + (v === 'auto' ? '' : ' verdict'));
      q.dataset.rid = rid; q.dataset.v = v;
      q.title = rid + ' · ' + day(r.t) + ' · ' + r.customer + ' · ' + (v === 'auto' ? 'automatic' : v === 'ok' ? 'RIGHT' : 'WRONG');
    });
    weeks.addEventListener('click', function (e) {
      var q = e.target.closest('.sq'), f = cur();
      if (q && f) showFree(q.dataset.rid, f.sys, null, true);
    });
  }
  // an event flag above its week: news, memo, or the lock for the silent change. Click: the first email after it.
  function flag(head, e) {
    var b = add(head, 'button', 'flag term' + (e.public ? '' : ' silent'));
    b.appendChild(ARGO.sprites.big(ARGO.sprites.get(!e.public ? 'lock' : e.title ? 'memo' : 'newspaper'), ARGO.S));
    b.dataset.tip = e.label + ' · ' + day(e.date) + (e.public ? '' : ' · Argo cannot see this');
    b.setAttribute('aria-label', b.dataset.tip);
    b.addEventListener('click', function (ev) {
      ev.stopPropagation();
      var rid = ORDER.filter(function (x) { return D.requests[x].t >= e.date; })[0], f = cur();
      if (rid && f) showFree(rid, f.sys, null, true);
    });
  }

  // ---------- free play: moving ----------
  function cur() { var s = ARGO.ui.current(); return s && s.mode === 'free' ? s.free : null; }
  function showFree(rid, sys, beat, animate, tab) {
    last.free = { rid: rid, sys: sys };
    var st = freeState(rid, sys, beat);
    if (tab) st.panel.tab = tab;
    ARGO.ui.setMode('free');
    ARGO.ui.control({ next: freeNext, back: freeBack });
    ARGO.render(st, { animate: animate });
  }
  function move(k) {
    var f = cur(), i = f ? POS[f.rid] + k : -1;
    if (i >= 0 && i < ORDER.length) showFree(ORDER[i], f.sys, null, k > 0);
  }
  function freeNext() {   // stepping: the next beat, then the finished email; else the next email
    var f = cur();
    if (f && f.beat !== null) showFree(f.rid, f.sys, f.beat + 1 < E.kinds(f.rid, f.sys).length ? f.beat + 1 : null, true);
    else move(1);
  }
  function freeBack() {
    var f = cur();
    if (f && f.beat !== null) { if (f.beat > 0) showFree(f.rid, f.sys, f.beat - 1, false); }
    else move(-1);
  }
  // play: one email after another with a calm pause; stops at the end, on any key or click (never with ?static=1)
  function togglePlay() { if (playing) stopPlay(); else if (!ARGO.opts.static) { playing = true; playStep(); } }
  function playStep() {
    var f = cur();
    if (!playing || !f || POS[f.rid] + 1 >= ORDER.length) return stopPlay();
    showFree(ORDER[POS[f.rid] + 1], f.sys, null, true);
    timer = setTimeout(playStep, PAUSE);
  }
  function stopPlay() {
    clearTimeout(timer); timer = 0;
    if (!playing) return;
    playing = false;
    var b = $('tlplay'); if (b) b.textContent = '▶ play';
  }

  // ---------- play as the person: the pick bar ----------
  function pickBar(p) {
    var box = $('strip'), key = 'person ' + JSON.stringify(p) + ' ' + ARGO.S;
    if (built.strip === key) return;
    built.strip = key;
    box.textContent = '';
    box.className = 'panel pk';
    var rid = QUIZ[p.q], r = D.requests[rid];
    var head = add(box, 'div', 'pkhead');
    add(head, 'b', null, 'Email ' + (p.q + 1) + ' / ' + QUIZ.length);
    add(head, 'span', 'hint', r.customer + ' · ' + day(r.t));
    var mid = add(box, 'div', 'pkmid');
    if (!p.pick) {
      add(mid, 'span', 'pklabel', 'Your pick:');
      r.table.forEach(function (x) { button(mid, 'btn', x[0], function () { showPerson(p.q, x[0]); }, 'line ' + x[0] + ': ' + E.shipName(x[1])); });
      button(mid, 'btn', 'X · no ship', function () { showPerson(p.q, 'X'); }, 'decline: no ship');
    } else {
      var mine = lineShip(r, p.pick), ok = mine === r.correct, res = add(mid, 'div', 'pkres verdict ' + (ok ? 'ok' : 'bad'));
      add(res, 'span', 'mark', ok ? 'RIGHT' : 'WRONG');
      add(res, 'span', null, 'You: ' + p.pick + ' · ' + E.shipName(mine));
      if (p.q + 1 < QUIZ.length) button(mid, 'btn', 'Next email ▶', function () { showPerson(p.q + 1); }, '→');
      else {
        button(mid, 'btn', 'Back to the story', function () { open('story'); });
        button(mid, 'btn', 'Free play', function () { open('free'); });
      }
    }
    var tl = add(box, 'div', 'pktally'), done = Object.assign({}, p.picks);
    if (p.pick) done[p.q] = p.pick;
    if (!Object.keys(done).length) { add(tl, 'span', 'hint', 'The tally starts after your first pick.'); return; }
    tally(done).forEach(function (t) {
      var row = add(tl, 'div', 'trow');
      add(row, 'span', 'who', t.who);
      if (t.sys) extraTag(row);
      add(row, 'span', 'num', t.text);
    });
  }
  function showPerson(q, pick) {
    q = Math.max(0, Math.min(QUIZ.length - 1, q || 0));
    if (pick) picks[q] = pick; else pick = picks[q] || null;
    last.person = q;
    var given = {};
    Object.keys(picks).forEach(function (k) { if (+k !== q) given[k] = picks[k]; });
    ARGO.ui.setMode('person');
    ARGO.ui.control({ next: function () { if (picks[q] && q + 1 < QUIZ.length) showPerson(q + 1); }, back: function () { if (q > 0) showPerson(q - 1); } });
    ARGO.render(personState(q, pick, given), { animate: true });
  }

  // ---------- the Scores page and the About page ----------
  function fillPage(m, scroll) {
    var page = $('page'), key = m + ' ' + ARGO.S + ' ' + window.innerWidth + ' ' + (scroll || '');
    if (built.page === key) return;
    built.page = key;
    page.textContent = '';
    if (m === 'scores') scoresPage(page); else aboutPage(page);
    var at = scroll && $('sc-' + scroll);   // ?scroll=tables: the page scrolled to this part
    page.scrollTop = at ? at.offsetTop - 4 * ARGO.S : 0;
  }
  function table(parent, cls, head) {
    var t = add(parent, 'table', 'ptable ' + (cls || '')), tr = add(t, 'tr');
    head.forEach(function (h) { var th = add(tr, 'th'); if (typeof h === 'string') th.textContent = h; else sysName(th, h.sys, true); });
    return t;
  }
  function cells(t, list, cls) {
    var tr = add(t, 'tr', cls);
    list.forEach(function (c) { var td = add(tr, 'td'); if (typeof c === 'string') td.textContent = c; else if (c.sys) sysName(td, c.sys, c.short); else { td.textContent = c.text; td.className = c.cls || ''; if (c.tip) td.title = c.tip; } });
    return tr;
  }
  function scoresPage(page) {
    var T = TXT.scores || {}, S = D.scores;
    var top = add(page, 'div', 'phead');
    add(top, 'h2', null, T.title || 'Scores');
    button(top, 'btn', 'Where the numbers come from (A)', function () { open('about'); });
    words(page, 'p', 'pintro', T.intro || '');
    ARGO.charts.bars(add(page, 'div', 'pchart'), { systems: ALL.filter(function (s) { return s !== 'ceiling'; }), ceiling: 'ceiling' });
    var two = add(page, 'div', 'ptwo');
    ARGO.charts.weeks(add(two, 'div', 'pchart'), { systems: ['calc', 'filter', 'replay', 'noreplay'], week: D.facts.week6.week });
    var s1 = add(two, 'section', 'psec');
    add(s1, 'h3', null, (T.paired_title || 'Paired') + ' (world 1)');
    add(s1, 'p', 'hint', T.paired_hint || '');
    pairedTable(s1, D.paired);
    // per change: rows the changes, columns the systems, cells "right of n"; n below 20 is marked in the row
    var sec = add(page, 'section', 'psec');
    sec.id = 'sc-tables';
    add(sec, 'h3', null, T.changes_title || 'Right answers per change');
    add(sec, 'p', 'hint', T.changes_hint || '');
    var t = table(sec, 'changes', ['Change', 'n'].concat(ALL.map(function (s) { return { sys: s }; })));
    (T.changes || []).forEach(function (c) {
      var n = S[ALL[0]].changes[c.key] ? S[ALL[0]].changes[c.key].n : 0, few = n < 20;
      cells(t, [{ text: c.label + (few ? ' (too few to trust)' : ''), cls: 'lab' }, { text: String(n) }].concat(ALL.map(function (s) {
        var v = S[s].changes[c.key] || { right: 0, n: 0 };
        return { text: v.right + ' of ' + v.n, cls: few ? 'few' : '', tip: D.systems[s].name + ': ' + rightOf(v.right, v.n) };
      })), few ? 'few' : '');
    });
    // the test with made-up notes: the model of the replay and try 6b, trained to follow notes (facts.obey, facts.obey_new)
    var F = D.facts;
    if (F.obey && F.obey_new) {
      var s3 = add(page, 'section', 'psec');
      s3.id = 'sc-notes';
      add(s3, 'h3', null, T.notes_title || 'The test with made-up notes');
      words(s3, 'p', 'hint', T.notes_hint || '');
      var nt = table(s3, 'notes', ['', T.notes_old || 'The model of this replay', T.notes_new || 'Trained to follow notes']);
      cells(nt, [{ text: T.notes_follow || 'Follows a note it should follow', cls: 'lab' }, rightOf(F.obey.k, F.obey.n), rightOf(F.obey_new.k, F.obey_new.n)]);
      cells(nt, [{ text: T.notes_ignore || 'Follows a note it should ignore', cls: 'lab' }, rightOf(F.fooled.k, F.fooled.n), rightOf(F.fooled_new.k, F.fooled_new.n)]);
    }
    var s2 = add(page, 'section', 'psec');
    add(s2, 'h3', null, T.world2_title || 'World 2');
    words(s2, 'p', 'hint', T.world2_hint || '');
    var two2 = add(s2, 'div', 'ptwo');
    var w2 = table(two2, '', ['Version', 'right', 'share', 'range']);
    Object.keys(D.world2.scores).forEach(function (s) {
      var st = D.world2.scores[s].stream;
      cells(w2, [{ sys: s, short: false }, rightOf(st.right, st.n), st.top1.toFixed(1) + '%', rng(st.range[0], st.range[1])]);
    });
    pairedTable(add(two2, 'div'), D.world2.paired);
  }
  function pairedTable(parent, pairs) {
    var t = table(parent, 'paired', ['A minus B', 'n', 'points', 'range', '']);
    Object.keys(pairs).forEach(function (id) {
      var p = pairs[id], tr = cells(t, ['', String(p.n), pts(p.diff), rng(p.lo, p.hi), p.clear ? 'a clear difference' : 'not a clear difference']);
      var td = tr.firstChild;
      sysName(td, p.a, true); add(td, 'span', 'minus', ' minus '); sysName(td, p.b, true);
    });
  }
  function aboutPage(page) {
    var A = TXT.about || {};
    var top = add(page, 'div', 'phead');
    add(top, 'h2', null, A.title || 'About');
    button(top, 'btn', 'Scores (S)', function () { open('scores'); });
    words(page, 'p', 'pintro', A.intro || '');
    var cols = add(page, 'div', 'pcols');
    (A.sections || []).forEach(function (sec) {
      var s = add(cols, 'section', 'psec' + (sec.table ? ' wide' : ''));
      add(s, 'h3', null, sec.title);
      (sec.text || []).forEach(function (x) { words(s, 'p', null, x); });
      if (sec.items) { var ul = add(s, 'ul'); sec.items.forEach(function (x) { words(ul, 'li', null, x); }); }
      if (sec.table === 'runs') runsTable(s);
    });
    var k = add(cols, 'section', 'psec');
    k.id = 'sc-keys';
    add(k, 'h3', null, A.keys_title || 'Keys');
    var dl = add(k, 'dl', 'keys');
    (A.keys || []).forEach(function (x) { add(dl, 'dt', null, x[0]); add(dl, 'dd', null, x[1]); });
  }
  function runsTable(parent) {
    var t = table(parent, 'runs', ['Version', 'internal', 'run id', 'git commit', 'config hash', 'n']);
    function row(sys, sc, where) {
      var run = sc.run || {};
      cells(t, [{ sys: sys, short: true }, D.systems[sys].internal + where, run.run_id || '-', run.git_commit || '-', run.config_hash || '-', String(sc.stream.n)]);
    }
    ALL.forEach(function (s) { row(s, D.scores[s], ''); });
    Object.keys(D.world2.scores).forEach(function (s) { row(s, D.world2.scores[s], ' · world 2'); });
  }

  // ---------- switching modes ----------
  function where(st) {
    if (st.mode === 'free') return { mode: 'free', args: { rid: st.free.rid, sys: st.free.sys, beat: st.free.beat } };
    if (st.mode === 'person') return { mode: 'person', args: { q: st.person.q } };
    return { mode: 'story' };
  }
  function open(name, args) {
    args = args || {};
    stopPlay();
    var now = ARGO.ui.current() || {};
    if (name === 'story') return ARGO.story.resume();
    if (name === 'scores' || name === 'about') {
      if (now.mode !== 'scores' && now.mode !== 'about') back = where(now);
      ARGO.ui.setMode(name);
      ARGO.ui.control({ next: function () {}, back: function () {} });
      return ARGO.render(pageState(name, args.scroll));
    }
    if (name === 'person') return showPerson(args.q !== undefined ? args.q : last.person, args.pick);
    if (name !== 'free') return;
    var rid = args.rid || (last.free && last.free.rid) || (now.panel && now.panel.rid) || ORDER[0];
    var sys = args.sys || (last.free && last.free.sys) || 'filter', beat = args.beat !== undefined ? args.beat : null;
    if (args.kind) {
      beat = E.kinds(rid, sys).indexOf(args.kind);
      if (beat < 0) { console.warn('email ' + rid + ' has no beat ' + args.kind + ' for ' + sys); beat = null; }
    }
    showFree(rid, sys, beat, false, args.tab);
  }
  function escape() {
    var m = (ARGO.ui.current() || {}).mode;
    if (m !== 'scores' && m !== 'about') return false;
    var b = back || { mode: 'story' };
    back = null;
    if (b.mode === 'story') ARGO.story.resume(); else open(b.mode, b.args);
    return true;
  }

  function init() {
    ARGO.ui.hooks.before = before;
    // play stops on any key or click (the play button itself toggles)
    document.addEventListener('keydown', function (e) { if (playing && e.target.id !== 'tlplay') stopPlay(); }, true);
    document.addEventListener('mousedown', function (e) { if (playing && !(e.target.closest && e.target.closest('#tlplay'))) stopPlay(); }, true);
    // play as the person: a click on a line of the table is the pick
    $('tabbody').addEventListener('click', function (e) {
      var st = ARGO.ui.current(), row = e.target.closest('.srow');
      if (!st || st.mode !== 'person' || st.person.pick || !row || row.classList.contains('headrow')) return;
      var ln = row.querySelector('.ln');
      if (ln) showPerson(st.person.q, ln.textContent);
    });
  }
  init();

  // ---------- self-test items 8 and 9 ----------
  function over(e, axis) { return axis === 'y' ? e.scrollHeight > e.clientHeight + 1 : e.scrollWidth > e.clientWidth + 1; }
  function cutInside(root) {
    return [].filter.call(root.querySelectorAll('*'), function (k) { return getComputedStyle(k).overflow === 'hidden' && (over(k, 'x') || over(k, 'y')); }).length;
  }
  ARGO.selftest.add(8, 'the free play timeline, Scores and About render at 1280 x 720; nothing is cut off without a scroll bar', function () {
    var r = { ok: true, problems: [], squares: {} };
    LOG.forEach(function (s) {
      ARGO.render(freeState(ORDER[0], s, null));
      var sq = $('strip').querySelectorAll('.sq[data-rid]'), seen = {};
      [].forEach.call(sq, function (q) { seen[q.dataset.rid] = (seen[q.dataset.rid] || 0) + 1; });
      r.squares[s] = sq.length;
      if (sq.length !== ORDER.length || Object.keys(seen).length !== ORDER.length) r.problems.push(s + ': ' + sq.length + ' squares for ' + ORDER.length + ' stream emails');
      if (over($('strip'), 'x') || over($('strip'), 'y') || cutInside($('strip'))) r.problems.push(s + ': the timeline is cut off');
      [].forEach.call($('strip').querySelectorAll('.sqs'), function (b) { if (over(b, 'y') || over(b, 'x')) r.problems.push(s + ': a week block is too small for its squares'); });
    });
    ['scores', 'about'].forEach(function (m) {
      try {
        built.page = null;
        ARGO.render(pageState(m));
        var p = $('page');
        if (p.hidden || !p.textContent) r.problems.push(m + ': the page is empty');
        if (over(p, 'x')) r.problems.push(m + ': the page is wider than its box');
        if (over(p, 'y') && getComputedStyle(p).overflowY !== 'auto') r.problems.push(m + ': the page is cut off without a scroll bar');
        if (cutInside(p)) r.problems.push(m + ': text is cut off inside the page');
        if (!p.querySelector('.tag-extra')) r.problems.push(m + ': no EXTRA tag');
      } catch (e) { r.problems.push(m + ': ' + e.message); }
    });
    r.ok = !r.problems.length;
    return r;
  });
  ARGO.selftest.add(9, 'play as the person: every quiz email renders before and after a pick; no verdict before the pick', function () {
    var r = { ok: true, problems: [], emails: QUIZ.length };
    QUIZ.forEach(function (rid, q) {
      try {
        ARGO.render(personState(q, null, {}));
        var v = document.querySelectorAll('.verdict').length, n = $('strip').querySelectorAll('.pkmid .btn').length;
        if (v) r.problems.push(rid + ': ' + v + ' verdict elements before the pick');
        if (n !== D.requests[rid].table.length + 1) r.problems.push(rid + ': ' + n + ' pick buttons');
        if (over($('strip'), 'x') || over($('strip'), 'y')) r.problems.push(rid + ': the pick bar is cut off');
        ['A', 'X'].forEach(function (pick) {
          if (pick === 'A' && !D.requests[rid].table.length) return;
          ARGO.render(personState(q, pick, { 0: 'A' }));
          if (!document.querySelector('#strip .verdict')) r.problems.push(rid + ': no verdict after the pick ' + pick);
          if (over($('strip'), 'x') || over($('strip'), 'y')) r.problems.push(rid + ': the pick bar is cut off after the pick');
        });
      } catch (e) { r.problems.push(rid + ': ' + e.message); }
    });
    r.ok = !r.problems.length;
    return r;
  });

  ARGO.selftest.add(10, 'every mode reaches every other mode with keys only and with clicks only; Esc goes back', function () {
    var r = { ok: true, problems: [], moves: 0 };
    var KEY = { story: '1', free: 'f', scores: 's', about: 'a', person: 'q' }, names = Object.keys(KEY);
    function mode() { return (ARGO.ui.current() || {}).mode || 'story'; }
    function go(m, how) {
      if (how === 'key') document.dispatchEvent(new KeyboardEvent('keydown', { key: KEY[m], bubbles: true }));
      else document.querySelector('#modes .btn[data-mode="' + m + '"]').click();
    }
    names.forEach(function (from) {
      names.forEach(function (to) {
        ['key', 'click'].forEach(function (how) {
          go(from, how); go(to, how); r.moves++;
          if (mode() !== from && mode() !== to) r.problems.push(how + ': from ' + from + ' to ' + to + ' ended in ' + mode());
          else if (mode() !== to) r.problems.push(how + ': from ' + from + ' to ' + to + ' stayed in ' + mode());
        });
      });
    });
    open('free', { rid: ORDER[5], sys: 'calc' }); open('about'); escape();
    if (mode() !== 'free' || ARGO.ui.current().free.rid !== ORDER[5]) r.problems.push('Esc on About does not go back to free play');
    ARGO.story.open(2, 3, false); open('scores'); open('about'); escape();
    var w = ARGO.story.where();
    if (mode() !== 'story' || w.c !== 2 || w.b !== 3) r.problems.push('Esc does not go back to the story beat');
    r.ok = !r.problems.length;
    return r;
  });

  return { open: open, escape: escape, freeState: freeState, pageState: pageState, personState: personState };
})();
