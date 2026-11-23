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
     }
     say:   {who: "narrator" | "argo" | "person" | "calculator" | "robot" | "notebook" | "brain",
             lamp: "off" | "green" | "red" (Argo only), name: text instead of the usual name,
             text, small (a smaller second line), lock: true (a lock and "Argo cannot see this")}
     dots:  {i: 2, n: 6} or null      progress dots in the dialogue box
     card:  {title, text, small, icon: "newspaper" | "memo" | "lock" | "envelope"} or null   a card over the map
   }

   Score before feedback (plan rule 6): every element that shows right or wrong has the class "verdict"
   (right row, WRONG tag, stamps ACCEPTED and CHANGED, compare chips, Argo's lamp in colour). Before a reply
   beat there must be none; the self-test looks for this class.

   Other files use:
     ARGO.ui.control({next: fn, back: fn})   who handles next and back (the story player takes over here)
     ARGO.ui.next() / ARGO.ui.back()         what the keys and the dialogue box call (next first ends the typing)
     ARGO.ui.showTab("ships")                open a tab by hand (keys E, T, N)
     ARGO.ui.closeCard()                     close the card (Esc)
     ARGO.ui.hooks.mode = fn(name)           the mode buttons of the top bar call this ("story", "free", ...)
     ARGO.ui.setMode(name)                   light the mode button
     ARGO.ui.current()                       the state on screen now
     ARGO.ui.tips(element)                   glossary tooltips for the words in an element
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
  var state = null, typing = null, control = { next: null, back: null }, hooks = { mode: null };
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
    top(state.top);
    if (!how.noMap) {
      W.render(state.map || {}, { animate: how.animate });
      if (how.animate && state.sail && !reduced()) W.sail(state.sail.ship, state.sail.stops);
    }
    panel(state.panel);
    dialogue(state.say || {}, how.animate && !reduced());
    dots(state.dots);
    card(state.card);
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
  function panel(p) {
    p = p || {};
    var tab = p.tab || 'email', body = $('tabbody');
    [].forEach.call(document.querySelectorAll('#side .tab'), function (b) { b.classList.toggle('on', b.dataset.tab === tab); });
    body.textContent = '';
    body.scrollTop = 0;
    var nb = notebookLists(p.notebook);
    $('nbcount').textContent = nb ? String(nb.active.length) : '-';
    // the Notebook tab glows when a note fired or a new one came in, and the tab is not open
    var ping = p.notebook && ((p.notebook.fired || []).length || (p.notebook.fresh || []).length);
    document.querySelector('#side .tab[data-tab="notebook"]').classList.toggle('ping', !!ping && tab !== 'notebook');
    if (!p.rid) add(body, 'p', 'hint', 'The email, the ship table and the notebook appear here.');
    else if (tab === 'email') emailTab(body, p.rid);
    else if (tab === 'ships') shipsTab(body, p.rid, p.table || {});
    else notebookTab(body, p.notebook, nb);
    compareStrip(tab === 'ships' && p.rid ? p.compare : null);
    tips(body);
    // what matters now (the NO SHIP stamp, right answer, choice, struck rows) must be in view: scroll the table if needed
    // (the smallest scroll that shows the lowest of them; rows above stay in view when there is room)
    var keys = ['.noship', '.srow.isright', '.srow.chosen'].map(function (k) { return body.querySelector(k); }).filter(Boolean);
    if (!keys.length && body.querySelector('.srow.removed')) keys = [body.querySelector('.srow.removed')];
    var low = Math.max.apply(null, keys.map(function (k) { return k.offsetTop + k.offsetHeight; }).concat([0]));
    if (low > body.clientHeight) body.scrollTop = low - body.clientHeight + 2 * ARGO.S;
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
    if (!r.table.length) add(body, 'p', 'hint', 'Automatic email: the answer is "no ship" without asking Argo, and nobody replies.');
    if (t.noShip) {
      var st = add(body, 'div', 'noship');
      add(st, 'span', 'stamp none', 'NO SHIP');
      add(st, 'span', 'why', (WHY[t.noShip.filter] || t.noShip.filter) + noteTag(t.noShip.note));
    }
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
      add(l1, 'span', 'sn', SHORT[c.system] || D.systems[c.system].name);
      if (D.systems[c.system].extra) l1.appendChild(extraTag());
      var l2 = add(chip, 'div', 'l2');
      add(l2, 'span', 'mark', c.right ? 'RIGHT' : 'WRONG');
      var line = c.choice === 'NO_SHIP' ? 'X' : (r.table.filter(function (x) { return x[1] === c.choice; })[0] || ['?'])[0];
      add(l2, 'span', 'ch', c.choice === 'NO_SHIP' ? 'X · no ship' : line + ' · ' + shipName(c.choice));
    });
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
    if (animate && s.text) type(say, s.text);
    else { say.textContent = s.text || ''; tips(say); }
    tips(small);
  }
  function dots(d) {
    var box = $('dots'), out = [];
    if (d) for (var i = 0; i < d.n; i++) out.push(i === d.i ? '◆' : i < d.i ? '●' : '○');
    box.textContent = out.join(' ');
  }
  // the typewriter: two letters every 30 ms, then it stops (no timer runs when nothing types)
  function type(target, text) {
    var i = 0;
    typing = { el: target, text: text, t: 0 };
    target.textContent = '';
    (function step() {
      if (!typing) return;
      i = Math.min(text.length, i + 2);
      target.textContent = text.slice(0, i);
      if (i >= text.length) finishTyping(); else typing.t = setTimeout(step, 30);
    })();
  }
  function finishTyping(silent) {
    if (!typing) return false;
    clearTimeout(typing.t);
    var t = typing;
    typing = null;
    if (!silent) { t.el.textContent = t.text; tips(t.el); }
    return true;
  }
  function next() { if (finishTyping()) return; if (control.next) control.next(); }
  function back() { finishTyping(); if (control.back) control.back(); }

  // ---------- a card over the map (title cards, news, memos) ----------
  function card(c) {
    var box = $('overlay');
    box.textContent = '';
    box.hidden = !c;
    if (!c) return;
    if (c.icon) box.appendChild(ARGO.sprites.big(ARGO.sprites.get(c.icon), 3 * ARGO.S));
    if (c.title) add(box, 'h3', null, c.title);
    if (c.text) add(box, 'p', 'ctext', c.text);
    if (c.small) add(box, 'p', 'hint', c.small);
    tips(box);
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
    $('backbtn').addEventListener('click', function (e) { e.stopPropagation(); back(); });
    $('nextbtn').addEventListener('click', function (e) { e.stopPropagation(); next(); });
    W.hooks.hover = function (h) {
      [].forEach.call(document.querySelectorAll('.srow[data-ship]'), function (row) {
        row.classList.toggle('lit', !!h && h.kind === 'ship' && row.dataset.ship === h.id);
      });
    };
    initTips();
  }

  return {
    init: init, render: render, next: next, back: back, showTab: showTab, closeCard: closeCard, setMode: setMode, tips: tips,
    control: function (c) { control = c || { next: null, back: null }; },
    typing: function () { return !!typing; }, current: function () { return state; }, hooks: hooks
  };
})();
ARGO.render = ARGO.ui.render;
