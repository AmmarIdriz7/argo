/* ui.js: everything around the map: top bar, side panel, dialogue box, cards, tooltips (plan 6.1, 6.6, 6.7, 9.2).

   ARGO.render(state, {animate})  draws exactly this screen state. Without animate (and always with ?static=1)
   there is no animation: the picture is final at once. With animate the camera glides, a ship may sail and the
   text is typed; the end picture is the same. Every field is optional.

   The screen state (a plain object; the episode builder, the story and free play make these):
   {
     kind:  "answer"                 the beat kind (for tests and the story; not drawn)
     top:   {week: 1, day: "Wed 7 Oct 2026", system: "filter", automatic: false}
            the top bar: week and date, and the chip "Answering: <name>" (with EXTRA for an extra system).
            system null: no chip. automatic true: the chip says that no system answers.
     map:   {...}                    the map state of world.js (see its top comment)
     sail:  {ship: "AB-04", stops: ["TRNEM", "NLRTM", "TRALI"]} or null   with animate the ship sails these stops
     panel: {
       tab:   "email" | "ships" | "notebook"     the open tab
       rid:   "REQ-01539" or null                the email of the Email and Ships tabs (null: a short hint)
       table: {choice:  ship id | "NO_SHIP" | null     Argo's answer: a cursor on its row
               right:   ship id | "NO_SHIP" | null     the right answer: green row and the word RIGHT
               removed: {shipId: [{filter, note}]}     rows struck through, with a tag naming the note
               noShip:  {filter, note} or null         the stamp NO SHIP on the table (a no-ship note fired)
               stamp:   "ACCEPTED" | "CHANGED" | null  the stamp of the person's reply
               highlight: "scrubber" | null}           one detail lit in every row
       notebook: {system, at: rid, fresh: [entry ids with a NEW badge], fired: [entry ids that fired now],
                  showRetired: false} or {system, none: true}  (none: "This version has no notebook.")
       compare: [{system, choice, right}] or null    the compare strip under the table
       numbers: a chart spec (its numbers as a table)  or  list: {title, hint, rows: [{head, text}]}  instead of a tab
     }
     say:   {who: "narrator" | "argo" | "person" | "calculator" | "robot" | "notebook" | "brain",
             lamp: "off" | "green" | "red" (Argo only), name: text instead of the usual name,
             text, small (a smaller second line), lock: true (a lock and "Argo cannot see this")}
     dots:  {i: 2, n: 6} or null      progress dots in the dialogue box
     card:  {title, text, small, icon: "newspaper" | "memo" | "lock" | "envelope", place: "top" (a strip at the top
             of the map), faces: [{face: "notebook", label, text}]} or null   a card over the map
     cover: {title, text, small, buttons: [{mode, label}]} or null   a card over the whole screen (story title and
             end; a button calls ARGO.ui.hooks.mode(mode))
     chart: {type: "weeks" | "bars", systems: [...], week, ceiling} or null   a chart over the map (js/charts.js)
     pops:  {title, items: [{head, text, mark: "RIGHT" | "WRONG" | null, lines: [...]}], counter} or null
             small notes over the map (the montage of the story)
   }
   The story adds to `say`: extra: ["Notebook + simple code"] (an EXTRA tag right after that name in the text),
   and to the notebook state: retiredNow: [entry ids] (retired at this moment: shown first, struck through).
   js/tour.js adds: tour: {b, on, overview, inbox, notes} (the short tour: the side panel is a mail window, see tourPanel),
   card.bars: {title, rows: [{system, label}]}, card.mark: "RIGHT" | "WRONG" (a verdict on a strip card),
   dots.count (a counter "3 / 15" instead of dots), and a cover button with mode "next".
   js/modes.js adds: mode: "free" | "scores" | "about" | "person" (no mode: the story), with free: {rid, sys, beat}
   or person: {q, pick, picks}. It draws these parts itself (ARGO.ui.hooks.before, called first by render).

   Score before feedback (plan rule 6): every element that shows right or wrong has the class "verdict"
   (right row, WRONG tag, stamps ACCEPTED and CHANGED, compare chips, Argo's lamp in colour). Before a reply
   beat there must be none; the self-test looks for this class.

   Other files use:
     ARGO.ui.control({next: fn, back: fn})   who handles next and back (the story player takes over here)
     ARGO.ui.next() / ARGO.ui.back()         what the keys and the dialogue box call (next first ends the typing)
     ARGO.ui.showTab("ships")                open a tab by hand (keys E, T, N)
     ARGO.ui.closeCard()                     close the card (Esc)
     ARGO.ui.hooks.mode = fn(name)           the mode buttons of the top bar call this ("story", "free", ...)
     ARGO.ui.hooks.finish = fn() -> bool     next() calls it first: it ends running animations (true if there were)
     ARGO.ui.hooks.before = fn(state)        render() calls it first (modes.js: layout of the mode, timeline, pages)
     ARGO.ui.setMode(name)                   light the mode button
     ARGO.ui.current()                       the state on screen now
     ARGO.ui.tips(element)                   glossary tooltips for the words in an element
     ARGO.ui.tagExtra(element)               an EXTRA tag after the name of an extra system in an element
     ARGO.selftest.add(id, what, fn)         a self-test item; fn() returns {ok, problems: [...], ...}
*/
var ARGO = window.ARGO || (window.ARGO = {});

ARGO.selftest = { items: [], add: function (id, what, fn) { this.items.push({ id: String(id), what: what, fn: fn }); } };

ARGO.ui = (function () {
  'use strict';
  var D = ARGO.data, W = ARGO.world;
  var FACES = { narrator: 'compass', argo: 'lighthouse', person: 'person', calculator: 'calculator', robot: 'robot', notebook: 'notebook', brain: 'brain' };
  var NAMES = { narrator: 'NARRATOR', argo: 'ARGO', person: 'THE PERSON', calculator: 'THE CALCULATOR', robot: 'THE SMALL MODEL', notebook: 'THE NOTEBOOK', brain: 'THE BRAIN' };
  var SHORT = { calc: 'Calculator', once: 'Trained once', reads: 'Reads notebook', filter: 'Notebook + code', replay: 'Weekly, replay', noreplay: 'Weekly, no replay' };
  var WHY = { max_age: 'too old', named_ship: 'ship named in a note', port_closed: 'port closed', customer_blocked: 'customer blocked' };
  var GROUPS = [['fact', 'Facts'], ['rule', 'Rules'], ['example', 'Examples']];
  var state = null, typing = [], control = { next: null, back: null }, hooks = { mode: null, finish: null, before: null };
  var POS = {};
  W.order.forEach(function (rid, i) { POS[rid] = i; });

  function $(id) { return document.getElementById(id); }
  function el(tag, cls, text) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text !== undefined && text !== null) e.textContent = text;
    return e;
  }
  function add(parent, tag, cls, text) { return parent.appendChild(el(tag, cls, text)); }
  function reduced() { return ARGO.opts.static || (window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches); }
  function shipName(id) { return ARGO.episode.shipName(id); }
  function extraTag() { return el('span', 'tag-extra', 'EXTRA'); }

  // ---------- render: one state, drawn exactly ----------
  function render(st, how) {
    how = how || {};
    finishTyping(true);
    state = st || {};
    $('app').classList.toggle('tour', !!state.tour);   // the short tour: no tabs, no mode buttons, one big Next button
    if (hooks.before) hooks.before(state);   // modes.js: the timeline, the Scores and About page (may resize the map)
    top(state.top);
    if (!how.noMap) {
      W.render(state.map || {}, { animate: how.animate });
      if (how.animate && state.sail && !reduced()) W.sail(state.sail.ship, state.sail.stops);
    }
    path(state.tour);
    panel(state.panel, how.animate && !reduced());
    dialogue(state.say || {}, how.animate && !reduced());
    dots(state.dots);
    card(state.card);
    cover(state.cover);
    layers(state);
  }

  // ---------- top bar ----------
  function top(t) {
    t = t || {};
    $('when').textContent = t.week ? 'Week ' + t.week + ' · ' + t.day : (t.day || '');
    var a = $('answering');
    a.textContent = '';
    if (t.automatic) { a.appendChild(document.createTextNode('Answering: ')); add(a, 'b', null, 'nobody (automatic email)'); return; }
    if (!t.system) return;
    var sys = D.systems[t.system];
    a.appendChild(document.createTextNode('Answering: '));
    add(a, 'b', null, sys.name);
    if (sys.extra) a.appendChild(extraTag());
  }
  function setMode(name) {
    [].forEach.call(document.querySelectorAll('#modes .btn'), function (b) { b.classList.toggle('on', b.dataset.mode === name); });
  }

  // ---------- side panel ----------
  function panel(p, animate) {
    p = p || {};
    var tab = p.tab || 'email', body = $('tabbody');
    [].forEach.call(document.querySelectorAll('#side .tab'), function (b) { b.classList.toggle('on', !p.numbers && !p.list && b.dataset.tab === tab); });
    body.textContent = '';
    body.scrollTop = 0;
    body.className = state.tour ? 'loop' + (state.tour.inbox ? ' inbox' : state.tour.overview ? ' overview' : '') : '';
    if (state.tour) {   // the hidden tabs keep nothing from the screen before
      $('nbcount').textContent = '-';
      document.querySelector('#side .tab[data-tab="notebook"]').classList.remove('ping');
      tourPanel(body, state); compareStrip(null); tips(body);
      if (animate && state.kind === 'answer' && body.querySelector('.dtext')) typeDraft(body.querySelector('.dtext'));   // Argo writes
      var mp = body.querySelector('.mpane');   // a small window: the newest thing Argo shows must be in view
      if (mp) mp.scrollTop = mp.scrollHeight;
      return;
    }
    if (p.numbers || p.list) {   // a chart is on the map: its numbers as a table here; or a plain list of the story
      $('nbcount').textContent = '-';
      if (p.numbers) ARGO.charts.table(body, p.numbers);
      else {
        add(body, 'h4', 'group', p.list.title);
        add(body, 'p', 'hint', p.list.hint);
        p.list.rows.forEach(function (x) { var it = add(body, 'div', 'note'); add(it, 'div', 'meta', x.head); add(it, 'div', 'ntext', x.text); });
      }
      compareStrip(null);
      tips(body);
      return;
    }
    var nb = notebookLists(p.notebook);
    $('nbcount').textContent = nb ? String(nb.active.length) : '-';
    // the Notebook tab glows when a note fired or a new one came in, and the tab is not open
    var ping = p.notebook && ((p.notebook.fired || []).length || (p.notebook.fresh || []).length);
    document.querySelector('#side .tab[data-tab="notebook"]').classList.toggle('ping', !!ping && tab !== 'notebook');
    if (!p.rid && !(tab === 'notebook' && nb)) add(body, 'p', 'hint', 'The email, the ship table and the notebook appear here.');
    else if (tab === 'email') emailTab(body, p.rid);
    else if (tab === 'ships') shipsTab(body, p.rid, p.table || {});
    else notebookTab(body, p.notebook, nb);
    compareStrip(tab === 'ships' && p.rid ? p.compare : null);
    tips(body);
    // what matters now (the NO SHIP stamp, right answer, choice, else a struck row) must be in view. Scroll as little
    // as needed, then on to a row edge, so no row sits half under the sticky table head.
    var keys = ['.noship', '.srow.isright', '.srow.chosen'].map(function (k) { return body.querySelector(k); }).filter(Boolean);
    if (!keys.length && body.querySelector('.srow.removed')) keys = [body.querySelector('.srow.removed')];
    var low = Math.max.apply(null, keys.map(function (k) { return k.offsetTop + k.offsetHeight; }).concat([0]));
    if (low > body.clientHeight) {
      var head = body.querySelector('.shiphead'), hh = head ? head.offsetHeight : 0, need = low - body.clientHeight + 2 * ARGO.S;
      var edges = [].map.call(body.querySelectorAll('.ships .srow'), function (r) { return r.offsetTop - hh; }).filter(function (y) { return y >= need; });
      var to = edges.length ? edges[0] : need, room = to + body.clientHeight - body.scrollHeight;
      if (room > 0) add(body, 'div', 'room').style.height = room + 'px';   // at the end of the table: room to scroll that far
      body.scrollTop = to;
    }
    var fresh = body.querySelector('.note .badge-new, .note.fired, .note.now');   // the notebook: the new or used note in view
    if (fresh) {   // scroll to the note (or to its group head right above it), never into the middle of the note before
      var nt = fresh.closest('.note'), top = nt.previousElementSibling && nt.previousElementSibling.tagName === 'H4' ? nt.previousElementSibling : nt;
      if (nt.offsetTop + nt.offsetHeight > body.clientHeight) body.scrollTop = top.offsetTop - 2 * ARGO.S;
    }
  }
  function showTab(tab) {
    if (!state || !state.panel) return;
    state.panel.tab = tab;
    panel(state.panel);
  }

  function pairs(parent, cls, rows) {
    var dl = add(parent, 'dl', cls);
    rows.forEach(function (x) { add(dl, 'dt', null, x[0]); add(dl, 'dd', null, x[1]); });
    return dl;
  }
  function emailTab(body, rid) {
    var r = D.requests[rid], c = r.cargo, num = ARGO.episode.num;
    pairs(body, 'mailhead', [['From', r.sender], ['Subject', r.subject], ['Date', W.fmtDay(r.t) + ', ' + r.t.slice(11, 16)]]);
    var ask = add(body, 'div', 'ask');
    var h = add(ask, 'div', 'askhead');
    add(h, 'span', null, 'What they ask');
    add(h, 'span', 'hint', 'read correctly for Argo');
    var freight = c.freight === null ? 'they ask us for a price'
      : c.freight + ' USD per tonne (' + (c.freight_type === 'bid' ? 'their offer' : c.freight_type === 'idea_range' ? 'about' : 'their idea') + ')';
    pairs(ask, 'askrows', [['Quantity', num(c.qty) + ' tonnes'], ['Cargo', c.commodity.replace(/_/g, ' ')], ['From', W.portName(c.load)],
      ['To', c.discharge.map(W.portName).join(', ')], ['Loading window', W.fmtDay(c.window[0] + 'T00:00:00Z').slice(4) + ' to ' + W.fmtDay(c.window[1] + 'T00:00:00Z').slice(4)],
      ['Freight', freight]]);
    add(body, 'div', 'mailbody', r.body);
  }

  // the table Argo sees: two lines per ship (line, name and money big; the details small below)
  function shipsTab(body, rid, t) {
    var r = D.requests[rid], num = ARGO.episode.num, removed = t.removed || {};
    var head = add(body, 'div', 'shiphead');   // stays at the top when the table scrolls
    add(head, 'div', 'title', r.table.length ? 'The table Argo sees' : 'No ship of ours can do it');
    if (t.stamp) add(head, 'span', 'stamp verdict ' + (t.stamp === 'ACCEPTED' ? 'ok' : 'changed'), t.stamp);
    add(head, 'div', 'hint money', r.money_kind === 'result' ? 'money: result after hire, USD (higher is better)' : 'money: break-even, USD per tonne (lower is better)');
    var list = add(body, 'div', 'ships');
    if (r.table.length) {   // the column names, in the same grid as the rows; they stay in the sticky head
      var hr = add(head, 'div', 'srow headrow');
      subline(hr, ['size', 'built', 'scrubber', 'free at', 'empty trip', 'spare days', 'tonnes'], -1);
      hr.querySelector('.c4').title = 'sea miles (nm) from where the ship is free to the load port';
    }
    function mark(row, id) {
      var m = add(row, 'span', 'mk');
      if (t.choice === id) m.appendChild(ARGO.sprites.big(ARGO.sprites.get('cursor', { swap: { C: '--gold' } }), ARGO.S));
      var tags = add(row, 'span', 'tags');
      if (t.right === id) add(tags, 'span', 'vd right verdict', 'RIGHT');
      else if (t.right && t.choice === id) add(tags, 'span', 'vd wrong verdict', 'WRONG');
      if (t.right === id) row.classList.add('isright', 'verdict');
    }
    r.table.forEach(function (x) {
      var id = x[1], v = D.vessels[id], row = add(list, 'div', 'srow'), gone = removed[id];
      row.dataset.ship = id;
      mark(row, id);
      add(row, 'span', 'ln', x[0]);
      add(row, 'span', 'nm', v.name);
      add(row, 'span', 'mo', r.money_kind === 'result' ? num(Math.round(x[7])) : x[7].toFixed(2));
      var freeNow = new Date(x[3]) <= new Date(r.t);
      subline(row, [v.size, v.built, v.scrubber ? 'yes' : 'no', W.portName(x[2]) + ' ' + (freeNow ? 'now' : W.fmtDay(x[3]).slice(4)),
        num(x[4]), x[5], num(x[6])], t.highlight === 'scrubber' ? 2 : -1);
      if (gone) {
        row.classList.add('removed');
        gone.forEach(function (g) { add(row, 'div', 'why', 'removed: ' + (WHY[g.filter] || g.filter.replace(/_/g, ' ')) + noteTag(g.note)); });
      }
      if (t.choice === id) row.classList.add('chosen');
      row.addEventListener('mouseenter', function () { W.light(id); });
      row.addEventListener('mouseleave', function () { W.light(null); });
    });
    var xr = add(list, 'div', 'srow xrow');
    mark(xr, 'NO_SHIP');
    add(xr, 'span', 'ln', 'X');
    add(xr, 'span', 'nm', 'no ship (decline)');
    if (t.noShip) {   // the stamp sits in the X row, so the table stays short
      var st = add(xr, 'div', 'noship');
      add(st, 'span', 'stamp none', 'NO SHIP');
      add(st, 'span', 'why', (WHY[t.noShip.filter] || t.noShip.filter) + noteTag(t.noShip.note));
    }
    if (!r.table.length) add(body, 'p', 'hint', 'Automatic email: the answer is "no ship" without asking Argo, and nobody replies.');
  }
  // the small second line of a ship row: seven aligned cells (cell `lit` gets the highlight)
  function subline(row, cells, lit) {
    var sub = add(row, 'div', 'sub');
    cells.forEach(function (c, i) { add(sub, 'span', 'c' + i + (i === lit ? ' hl' : ''), String(c)); });
  }
  function noteTag(id) {
    var e = id && findEntry(id);
    return e ? ' (note from the ' + ARGO.episode.origin(e) + ')' : '';
  }
  function findEntry(id) {
    var out = null;
    Object.keys(D.notebook).forEach(function (s) { D.notebook[s].forEach(function (e) { if (e.id === id && !out) out = e; }); });
    return out;
  }

  // the notebook at this email: active entries (seen_from <= email < gone_from) plus the new ones, and the retired
  function notebookLists(nb) {
    if (!nb || nb.none || !D.notebook[nb.system]) return null;
    var p = POS[nb.at], fresh = nb.fresh || [], active = [], retired = [];
    D.notebook[nb.system].forEach(function (e) {
      var from = e.seen_from ? POS[e.seen_from] : Infinity, to = e.gone_from ? POS[e.gone_from] : Infinity;
      if (fresh.indexOf(e.id) >= 0 || (from <= p && p < to)) active.push(e);
      else if (to <= p) retired.push(e);
    });
    return { active: active.reverse(), retired: retired.reverse() };
  }
  function notebookTab(body, nb, lists) {
    if (!lists) { add(body, 'p', 'nonote', 'This version has no notebook.'); return; }
    add(body, 'div', 'hint', 'Argo reads these notes with every email. Newest first.');
    var now = nb.retiredNow || [];
    lists.retired.filter(function (e) { return now.indexOf(e.id) >= 0; }).forEach(function (e) {
      add(body, 'h4', 'group', 'Retired now');
      var it = add(body, 'div', 'note gone now');
      var meta = add(it, 'div', 'meta');
      add(meta, 'span', 'usednow', 'RETIRED');
      add(meta, 'span', null, 'from the ' + ARGO.episode.origin(e));
      add(it, 'div', 'ntext', e.text);
    });
    lists.retired = lists.retired.filter(function (e) { return now.indexOf(e.id) < 0; });
    function entry(parent, e, gone) {
      var it = add(parent, 'div', 'note' + (gone ? ' gone' : '') + ((nb.fired || []).indexOf(e.id) >= 0 ? ' fired' : ''));
      var meta = add(it, 'div', 'meta');
      if ((nb.fresh || []).indexOf(e.id) >= 0) meta.appendChild(el('span', 'badge-new', 'NEW'));
      if ((nb.fired || []).indexOf(e.id) >= 0) add(meta, 'span', 'usednow', 'USED NOW');
      add(meta, 'span', null, 'from the ' + ARGO.episode.origin(e));
      add(it, 'div', 'ntext', e.text);
    }
    GROUPS.forEach(function (g) {
      var mine = lists.active.filter(function (e) { return e.type === g[0]; });
      if (!mine.length) return;
      add(body, 'h4', 'group', g[1] + ' (' + mine.length + ')');
      mine.forEach(function (e) { entry(body, e, false); });
    });
    if (!lists.active.length) add(body, 'p', 'nonote', 'The notebook is empty.');
    if (lists.retired.length) {
      var det = add(body, 'details', 'retired');
      det.open = !!nb.showRetired;
      add(det, 'summary', null, 'Retired notes (' + lists.retired.length + ')');
      lists.retired.forEach(function (e) { entry(det, e, true); });
    }
  }

  // one chip per system: its choice and a right or wrong mark (a word, not only a colour)
  function compareStrip(list) {
    var box = $('compare');
    box.textContent = '';
    box.hidden = !list || !list.length;
    if (box.hidden) return;
    var r = D.requests[state.panel.rid];
    list.forEach(function (c) {
      var chip = add(box, 'div', 'chip verdict ' + (c.right ? 'ok' : 'bad'));
      var l1 = add(chip, 'div', 'l1');
      if (c.cursor) l1.appendChild(ARGO.sprites.big(ARGO.sprites.get('cursor', { swap: { C: W.cursorColor(c.system) } }), ARGO.S));
      add(l1, 'span', 'sn', SHORT[c.system] || D.systems[c.system].name);
      if (D.systems[c.system].extra) l1.appendChild(extraTag());
      var l2 = add(chip, 'div', 'l2');
      add(l2, 'span', 'mark', c.right ? 'RIGHT' : 'WRONG');
      var line = c.choice === 'NO_SHIP' ? 'X' : (r.table.filter(function (x) { return x[1] === c.choice; })[0] || ['?'])[0];
      add(l2, 'span', 'ch', c.choice === 'NO_SHIP' ? 'X' : line);   // free play shows only the line (less room there)
      add(l2, 'span', 'shipn', c.choice === 'NO_SHIP' ? ' · no ship' : ' · ' + shipName(c.choice));
    });
  }

  // ---------- the short tour (js/tour.js): the side panel is a mail program with Argo in it ----------
  // A mock-up of how Argo could sit in a mail program: the list of emails on the left, the open email (its exact
  // text) on the right, and under it Argo, the assistant: it drafts the reply, the person sends or edits the
  // draft, Argo keeps the correction. Kept light: one thing per step is new, the rest is quiet or folded.
  // What is from the run log: Argo's ship, the ships a note removed, the words
  // and the choice of the person, the note. What is ours: the letter around the ship, the buttons, Argo's short
  // lines. The four steps of the loop are the path in the top bar (path()).
  var LOOP = [['An email comes in', 'A customer wants cargo moved.'], ['Argo drafts the reply', 'It offers one of our ships.'],
    ['A person checks the draft', 'Send it. Or edit it, and say why.'], ['Argo remembers', 'The correction goes into its notebook.']];
  var WHO = ['envelope', 'lighthouse', 'person', 'notebook'];   // who acts in each step
  var STAMP = { ACCEPTED: 'APPROVED', CHANGED: 'CORRECTED' };   // the words of a draft that somebody checks
  function shipWords(id) { return D.vessels[id].name + ' (built ' + D.vessels[id].built + ')'; }
  function avatar(i) {
    var a = el('div', 'lava');
    a.appendChild(i ? ARGO.sprites.big(ARGO.sprites.face(WHO[i]), ARGO.S) : ARGO.sprites.big(ARGO.sprites.get(WHO[i]), 2 * ARGO.S));
    return a;
  }
  function firstName(sender) { var n = sender.split('@')[0]; return n.charAt(0).toUpperCase() + n.slice(1); }
  // the reply as a letter. Argo's real answer is only the ship: the letter around it is a fixed template.
  // `fin`: the ship the person took. When it differs, the offered ship is struck and the right one stands next to it.
  function draft(parent, r, offer, fin) {
    var p = add(parent, 'div', 'dtext');
    function ship(id, cls) { return add(p, id === offer && cls ? 's' : 'b', cls, id === 'NO_SHIP' ? 'no ship' : shipWords(id)); }
    p.appendChild(document.createTextNode('Dear ' + firstName(r.sender) + ', ' + (offer === 'NO_SHIP' ? 'sorry, we have ' : 'we can offer our ship ')));
    ship(offer, fin && fin !== offer ? 'verdict gone' : null);
    if (fin && fin !== offer) { p.appendChild(document.createTextNode(' ')); ship(fin, 'verdict'); }
    p.appendChild(document.createTextNode(' for this cargo.'));
    return p;
  }
  // open: with its exact text. Folded (when the step "Argo remembers" is not lit): only its head line.
  function note(parent, e, nb, open) {
    var fresh = (nb.fresh || []).indexOf(e.id) >= 0, fired = (nb.fired || []).indexOf(e.id) >= 0;
    var it = add(parent, 'div', 'note' + (fired ? ' fired' : '') + (fresh ? ' fresh' : '')), meta = add(it, 'div', 'meta');
    if (fresh) meta.appendChild(el('span', 'badge-new', 'NEW'));
    if (fired) add(meta, 'span', 'usednow', 'USED NOW');
    add(meta, 'span', null, 'Notebook · from the ' + ARGO.episode.origin(e));
    if (open) add(it, 'div', 'ntext', e.text); else it.classList.add('folded');
  }
  // the path in the top bar: the four steps, the ones of the moment lit
  function path(t) {
    var box = $('path');
    box.textContent = '';
    if (!t) return;
    LOOP.forEach(function (l, i) {
      if (i) add(box, 'span', 'parrow', '>');
      var c = add(box, 'span', 'pstep' + (t.on.indexOf(i + 1) >= 0 ? ' on' : ''));
      add(c, 'b', null, String(i + 1));
      c.appendChild(document.createTextNode(l[0]));
    });
  }
  function tourPanel(body, st) {
    var t = st.tour, p = st.panel || {}, tb = p.table || {}, nb = p.notebook || {}, r = t.overview ? null : D.requests[p.rid];
    var d = r && D.decisions[st.system][p.rid], last = Math.max.apply(null, t.on.concat([0]));
    var day = (r || D.requests[W.order[0]]).t, bar = add(body, 'div', 'mbar');   // the title bar of the mail program
    bar.appendChild(ARGO.sprites.big(ARGO.sprites.get('envelope'), ARGO.S));
    add(bar, 'span', 'mname', 'Mail');
    add(bar, 'span', 'mwhere', 'Inbox · ' + W.fmtDay(day));
    var cols = add(body, 'div', 'mcols'), list = add(cols, 'div', 'mlist'), pane = add(cols, 'div', 'mpane');
    // the list: the emails of this day, the newest on top, the open one marked (at most 9: the ones around it)
    var today = W.order.filter(function (id) { return D.requests[id].t.slice(0, 10) === day.slice(0, 10); }).reverse();
    var at = Math.max(0, today.indexOf(p.rid)), from = Math.max(0, Math.min(today.length - 8, at - 3));
    today.slice(from, from + 8).forEach(function (id) {
      var q = D.requests[id], open = !!r && id === p.rid, row = add(list, 'div', 'mrow' + (open ? ' open' : ''));
      add(row, 'span', 'mdot');
      if (open) add(row, 'span', 'mfrom', q.sender);
      add(row, 'span', 'msubj', q.subject);
      add(row, 'span', 'mtime', q.t.slice(11, 16));
      if (open && tb.stamp) add(row, 'span', 'mdone', 'replied');
    });
    if (t.inbox) {   // no email is open yet
      var none = add(pane, 'div', 'mempty');
      none.appendChild(ARGO.sprites.big(ARGO.sprites.get('envelope'), 4 * ARGO.S));
      add(none, 'div', 'mbig', today.length + ' emails today');
      add(none, 'div', 'lhint', 'Each one asks: which of your ships can carry my cargo?');
      return;
    }
    if (!r) {   // the overview: the four steps and who acts in each; steps after the lit ones are still to come
      pane.classList.add('about');
      add(pane, 'div', 'mbig', 'How Argo works: four steps');
      LOOP.forEach(function (l, i) {
        var bl = add(pane, 'div', 'lstep' + (t.on.indexOf(i + 1) >= 0 ? ' on' : '') + (last && i + 1 > last ? ' todo' : ''));
        bl.appendChild(avatar(i));
        var main = add(bl, 'div', 'lmain'), h = add(main, 'div', 'lhead');
        add(h, 'span', 'lnum', String(i + 1));
        add(h, 'span', 'ltitle', l[0]);
        add(main, 'div', 'lhint', l[1]);
      });
      add(pane, 'div', 'loopfoot', 'Then the next email comes in, and the four steps start again.');
      return;
    }
    // the open email: subject, sender and time, and its exact text (the customer's name is marked)
    var msg = add(pane, 'div', 'mmsg'), text = add(pane, 'div', 'mtext');
    add(msg, 'div', 'msubject', r.subject);
    var who = add(msg, 'div', 'mfromline');
    add(who, 'b', null, r.sender);
    add(who, 'span', null, W.fmtDay(r.t) + ', ' + r.t.slice(11, 16));
    r.body.split(r.customer).forEach(function (part, i) {
      if (i) add(text, 'mark', null, r.customer);
      text.appendChild(document.createTextNode(part));
    });
    // Argo, the assistant, under the email
    var argo = add(pane, 'div', 'margo'), head = add(argo, 'div', 'ahead'), lists = notebookLists(nb);
    var shown = Object.keys((st.map || {}).badges || {}).length > 0, fresh = t.notes.map(findEntry).filter(function (e) { return e && (nb.fresh || []).indexOf(e.id) >= 0; });
    var used = t.notes.map(findEntry).filter(function (e) { return e && (nb.fired || []).indexOf(e.id) >= 0; });
    head.appendChild(avatar(1));
    var ht = add(head, 'div', 'atitle');
    add(ht, 'b', null, 'Argo');
    add(ht, 'span', 'asub', !shown ? 'I can draft the reply for you.' : !tb.choice ? 'Before I draft, I read my notebook.'
      : !tb.stamp ? 'Here is my draft. Send it, or edit it.' : fresh.length ? 'Noted. I wrote it into my notebook.'
        : d.reply.ok ? 'The draft is sent as it is.' : 'The reply is sent with the ship you chose.');
    if (!shown) {
      var go = add(head, 'button', 'abtn go', 'Draft reply');
      go.addEventListener('click', function () { next(); });
    } else if (lists) add(head, 'span', 'acount', 'notebook: ' + lists.active.length + (lists.active.length === 1 ? ' note' : ' notes'));
    if (!shown) return;
    text.classList.add('folded');   // Argo works now: the email folds to its first lines
    pane.classList.add('working');
    var open = t.on.indexOf(4) >= 0;
    used.forEach(function (e) { note(argo, e, nb, open); });   // a note Argo read before it drafted
    // the ships, only when a note took some out: that is what the notebook changes. Else the draft says it all.
    var removed = tb.removed || {};
    if (Object.keys(removed).length) {
      var ships = add(argo, 'div', 'lships');
      r.table.forEach(function (x) {
        var id = x[1], v = D.vessels[id], row = add(ships, 'div', 'lrow' + (removed[id] ? ' removed' : '')), mk = add(row, 'span', 'mk');
        if (tb.choice === id) mk.appendChild(ARGO.sprites.big(ARGO.sprites.get('cursor', { swap: { C: '--gold' } }), ARGO.S));
        add(row, 'span', 'ln', x[0]);
        add(row, 'span', 'nm', v.name);
        add(row, 'span', 'yr', 'built ' + v.built);
        add(add(row, 'span', 'tags'), 'span', 'why', removed[id] ? removed[id].map(function (g) { return WHY[g.filter] || g.filter.replace(/_/g, ' '); }).join(', ') : '');
        row.addEventListener('mouseenter', function () { W.light(id); });
        row.addEventListener('mouseleave', function () { W.light(null); });
      });
    }
    if (!tb.choice) return;
    // the reply: to whom, draft or sent, and the letter
    var box = add(argo, 'div', 'mdraft' + (tb.stamp ? ' sent' : '')), re = add(box, 'div', 'mre');
    add(re, 'span', null, 'Reply to ' + r.sender);
    add(re, 'span', 'mstate' + (tb.stamp ? ' sent' : ''), tb.stamp ? 'SENT' : 'DRAFT');
    draft(box, r, tb.choice, tb.right);
    // the person: two buttons. Before the reply both wait; after it the one the person took is pressed.
    var check = add(argo, 'div', 'mcheck'), ok = tb.stamp === 'ACCEPTED';
    check.appendChild(avatar(2));
    var cm = add(check, 'div', 'cmain'), btns = add(cm, 'div', 'cbtns');
    [['Send', ok], ['Edit draft', !ok]].forEach(function (x) {
      var bt = add(btns, 'button', 'abtn' + (tb.stamp ? (x[1] ? ' took verdict' : ' nottaken') : ''), x[0]);
      if (!tb.stamp) bt.addEventListener('click', function () { next(); });
    });
    if (tb.stamp) {
      add(btns, 'span', 'stamp verdict ' + (ok ? 'ok' : 'changed'), STAMP[tb.stamp] || tb.stamp);
      add(cm, 'div', 'lquote', '"' + d.reply.msg + '"');
    } else add(btns, 'span', 'lhint', 'The person decides.');
    fresh.forEach(function (e) { note(argo, e, nb, true); });   // the note Argo writes after a correction
  }

  // ---------- dialogue box ----------
  function dialogue(s, animate) {
    var who = FACES[s.who] ? s.who : 'narrator', frame = $('faceframe');
    frame.textContent = '';
    frame.appendChild(ARGO.sprites.big(ARGO.sprites.face(FACES[who], s.lamp), 2 * ARGO.S));
    var lit = who === 'argo' && s.lamp && s.lamp !== 'off';
    frame.classList.toggle('verdict', !!lit);
    frame.dataset.lamp = who === 'argo' ? (s.lamp || 'off') : '';
    var name = $('who');
    name.textContent = s.name || NAMES[who];
    if (s.lock) { var lk = add(name, 'span', 'lock', 'Argo cannot see this'); lk.prepend(ARGO.sprites.big(ARGO.sprites.get('lock'), ARGO.S)); }
    var say = $('say'), small = $('small');
    small.textContent = s.small || '';
    small.hidden = !s.small;
    say.dataset.extra = (s.extra || []).join('|');
    if (animate && s.text) type(say, s.text);
    else { say.textContent = s.text || ''; tips(say); extraTags(say); }
    tips(small);
    small.dataset.extra = say.dataset.extra;
    extraTags(small);
  }
  // an EXTRA tag right after the first time `name` appears in root
  function tagAfter(root, name) {
    var walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT), node;
    while ((node = walker.nextNode())) {
      var i = node.nodeValue.toLowerCase().indexOf(name.toLowerCase());
      if (i < 0) continue;
      var rest = node.splitText(i + name.length);
      rest.parentNode.insertBefore(document.createTextNode(' '), rest);
      rest.parentNode.insertBefore(extraTag(), rest);
      return;
    }
  }
  // the dialogue box: after the extra systems the beat names (only once in the box)
  function extraTags(target) {
    var names = (target.dataset.extra || '').split('|').filter(Boolean);
    if (!names.length || $('dialogue').querySelector('.tag-extra')) return;
    names.forEach(function (name) { tagAfter(target, name); });
  }
  // cards and pages: after every extra system named in this element
  function tagExtra(root) {
    Object.keys(D.systems).forEach(function (s) { if (D.systems[s].extra) tagAfter(root, D.systems[s].name); });
  }
  function dots(d) {
    var box = $('dots'), out = [];
    if (d && d.count) { box.textContent = d.i + ' / ' + d.n; return; }   // the short tour: "3 / 15"
    if (d) for (var i = 0; i < d.n; i++) out.push(i === d.i ? '◆' : i < d.i ? '●' : '○');
    box.textContent = out.join(' ');
  }
  // the typewriter: two letters every 30 ms, then it stops (no timer runs when nothing types). Several can run
  // at once (the dialogue box, the draft in the tour's mail window). done(silent) leaves the final content.
  function typeInto(target, text, done) {
    var i = 0, job = { t: 0, done: done };
    typing.push(job);
    target.textContent = '';
    (function step() {
      if (typing.indexOf(job) < 0) return;
      i = Math.min(text.length, i + 2);
      target.textContent = text.slice(0, i);
      if (i >= text.length) { typing.splice(typing.indexOf(job), 1); done(false); } else job.t = setTimeout(step, 30);
    })();
  }
  function type(target, text) {
    typeInto(target, text, function (silent) { if (!silent) { target.textContent = text; tips(target); } extraTags(target); });
  }
  // the draft of the tour: its words are typed into a stand-in; at the end the real draft (with its marks) is shown
  function typeDraft(node) {
    var ghost = el('div', node.className + ' typed');
    node.hidden = true;
    node.parentNode.insertBefore(ghost, node);
    typeInto(ghost, node.textContent, function () { ghost.remove(); node.hidden = false; });
  }
  function finishTyping(silent) {
    if (!typing.length) return false;
    var jobs = typing;
    typing = [];
    jobs.forEach(function (j) { clearTimeout(j.t); j.done(!!silent); });
    return true;
  }
  function next() {
    var busy = finishTyping();
    if (hooks.finish && hooks.finish()) busy = true;   // one press ends the typing and every animation
    if (!busy && control.next) control.next();
  }
  function back() { finishTyping(); if (control.back) control.back(); }

  // ---------- a card over the map (title cards, news, memos) ----------
  function card(c) {
    var box = $('overlay');
    box.textContent = '';
    box.hidden = !c;
    box.className = 'panel' + (c && c.place === 'top' ? ' strip' : '') + (c && c.faces ? ' faces' : '') + (c && c.bars ? ' bars' : '');
    $('mapbox').classList.toggle('carded', !!c && !c.place && !c.faces);   // a card in the middle hides the map legend
    if (!c) return;
    if (c.icon) box.appendChild(ARGO.sprites.big(ARGO.sprites.get(c.icon), 3 * ARGO.S));
    var words = c.place === 'top' ? add(box, 'div', 'words') : box;
    if (c.title) add(words, 'h3', null, c.title);
    if (c.text) add(words, 'p', 'ctext', c.text);
    if (c.mark) add(box, 'span', 'vd verdict ' + (c.mark === 'RIGHT' ? 'right' : 'wrong'), c.mark);   // the tour: another version's answer
    if (c.small) add(words, 'p', 'hint', c.small);
    if (c.bars) {   // the short tour: one fat bar per system, its right answers on the stream, with n
      add(box, 'h3', null, c.bars.title);
      c.bars.rows.forEach(function (x) {
        var sc = D.scores[x.system].stream, row = add(box, 'div', 'brow' + (D.systems[x.system].extra ? ' hero' : ''));
        var lab = add(row, 'div', 'bl', x.label);
        if (D.systems[x.system].extra) { lab.appendChild(document.createTextNode(' ')); lab.appendChild(extraTag()); }
        var plot = add(row, 'div', 'bplot');
        add(plot, 'div', 'bar').style.width = sc.top1 + '%';
        add(plot, 'span', 'bv', sc.top1.toFixed(1) + '%');
        add(row, 'div', 'bn', ARGO.charts.rightOf(sc.right, sc.n) + ' emails');
      });
    }
    (c.faces || []).forEach(function (f) {
      var fc = add(box, 'div', 'face');
      fc.appendChild(ARGO.sprites.big(ARGO.sprites.face(f.face), 3 * ARGO.S));
      add(fc, 'h3', null, f.label);
      add(fc, 'p', 'ctext', f.text);
    });
    tips(box);
    tagExtra(box);
  }
  // a card over the whole screen: the title of a chapter, the end of the story; big: the opening title
  function cover(c) {
    var box = $('cover'), S = ARGO.S;
    box.textContent = '';
    box.hidden = !c;
    if (!c) return;
    var w = Math.floor(box.clientWidth / S), h = Math.floor(box.clientHeight / S);
    if (w > 0 && h > 0) { var sc = ARGO.sprites.big(ARGO.sprites.scene(w, h), S); sc.className = 'scene'; box.appendChild(sc); }
    var inner = add(box, 'div', 'coverbox' + (c.big ? ' big' : ''));
    add(inner, 'h1', null, c.title);
    if (c.text) add(inner, 'p', 'ctext', c.text);
    if (c.buttons) {
      var row = add(inner, 'div', 'buttons');
      c.buttons.forEach(function (b) {
        var bt = add(row, 'button', 'btn big' + (b.main ? ' go' : ''), b.label);
        bt.dataset.mode = b.mode;
        bt.addEventListener('click', function (e) { e.stopPropagation(); if (b.mode === 'next') next(); else if (hooks.mode) hooks.mode(b.mode); });
      });
    }
    if (c.small) add(inner, 'p', 'hint', c.small);
  }
  // the layers over the map: a chart, or the small notes of a montage
  function layers(st) {
    var cb = $('chart'), pb = $('pops');
    cb.textContent = ''; cb.hidden = !st.chart;
    function size() { return cb.clientWidth + 'x' + cb.clientHeight; }
    if (st.chart) { ARGO.charts[st.chart.type](cb, st.chart); cb.drawn = size(); }
    if (window.ResizeObserver && !cb.watched) {   // the chart is measured: draw it again when its box really changes size
      cb.watched = new ResizeObserver(function () {
        var c = state && state.chart;
        if (c && !cb.hidden && cb.drawn !== size()) { ARGO.charts[c.type](cb, c); cb.drawn = size(); }
      });
      cb.watched.observe(cb);
    }
    pb.textContent = ''; pb.hidden = !st.pops;
    if (!st.pops) return;
    if (st.pops.title) add(pb, 'div', 'pophead', st.pops.title);
    var list = add(pb, 'div', 'poplist' + (st.pops.items.length > 6 ? ' two' : ''));
    st.pops.items.forEach(function (it) {
      var p = add(list, 'div', 'pop' + (it.mark ? ' verdict ' + (it.mark === 'RIGHT' ? 'ok' : 'bad') : ''));
      add(p, 'div', 'ph', it.head);
      if (it.text) add(p, 'div', 'pt', it.text);
      (it.lines || []).forEach(function (l) {
        var ln = add(p, 'div', 'pl');
        add(ln, 'span', 'mark verdict ' + (l.right ? 'ok' : 'bad'), l.right ? 'RIGHT' : 'WRONG');
        add(ln, 'span', null, l.text);
        if (l.extra) ln.appendChild(extraTag());
      });
    });
    if (st.pops.counter) {
      var cn = add(pb, 'div', 'counter');
      add(cn, 'b', 'num', String(st.pops.counter.n));
      add(cn, 'span', null, ' ' + st.pops.counter.label);
    }
  }
  function closeCard() { $('overlay').hidden = true; }

  // ---------- glossary tooltips: the words of plan 6.8 get a one-sentence tip (list in ARGO.data.story.glossary) ----------
  function tips(root) {
    var gl = (D.story && D.story.glossary) || [];
    if (!gl.length || !root) return;
    gl = gl.slice().sort(function (a, b) { return b.term.length - a.term.length; });
    gl.forEach(function (g) {
      var re = new RegExp('\\b' + g.term.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + '\\b', 'i');
      var walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT), node;
      while ((node = walker.nextNode())) {
        if (node.parentNode.closest('.term')) continue;
        var m = re.exec(node.nodeValue);
        if (!m) continue;
        var after = node.splitText(m.index);
        after.splitText(m[0].length);
        var span = el('span', 'term', after.nodeValue);
        span.dataset.tip = g.text;
        after.parentNode.replaceChild(span, after);
        break;   // the first time a word appears is enough
      }
    });
  }
  function initTips() {
    var tip = $('tip');
    document.addEventListener('mouseover', function (e) {
      var t = e.target.closest && e.target.closest('.term');
      if (!t) { tip.hidden = true; return; }
      tip.textContent = t.dataset.tip;
      tip.hidden = false;
      var r = t.getBoundingClientRect();
      tip.style.left = Math.round(Math.max(4, Math.min(window.innerWidth - tip.offsetWidth - 4, r.left))) + 'px';
      tip.style.top = Math.round(r.top - tip.offsetHeight - 6 >= 4 ? r.top - tip.offsetHeight - 6 : r.bottom + 6) + 'px';
    });
  }

  // ---------- wiring ----------
  function init() {
    [].forEach.call(document.querySelectorAll('#side .tab'), function (b) {
      b.addEventListener('click', function () { showTab(b.dataset.tab); });
    });
    [].forEach.call(document.querySelectorAll('#modes .btn'), function (b) {
      b.addEventListener('click', function () { if (hooks.mode) hooks.mode(b.dataset.mode); });
    });
    $('dialogue').addEventListener('click', function () { next(); });
    $('cover').addEventListener('click', function () { next(); });
    $('backbtn').addEventListener('click', function (e) { e.stopPropagation(); back(); });
    $('nextbtn').addEventListener('click', function (e) { e.stopPropagation(); next(); });
    $('deep').addEventListener('click', function () { if (hooks.mode) hooks.mode('story'); });
    W.hooks.hover = function (h) {
      [].forEach.call(document.querySelectorAll('.srow[data-ship]'), function (row) {
        row.classList.toggle('lit', !!h && h.kind === 'ship' && row.dataset.ship === h.id);
      });
    };
    initTips();
  }

  return {
    init: init, render: render, next: next, back: back, showTab: showTab, closeCard: closeCard, setMode: setMode, tips: tips, tagExtra: tagExtra,
    control: function (c) { control = c || { next: null, back: null }; },
    typing: function () { return typing.length > 0; }, current: function () { return state; }, hooks: hooks
  };
})();
ARGO.render = ARGO.ui.render;
