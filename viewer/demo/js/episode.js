/* episode.js: the episode builder (plan 5.5). One email and one system give the list of beat states.

   An "episode" is everything about one email: the email, the ship table, the answer, the person's reply and
   the notebook change. Each beat is one screen state (the shape is in the top comment of ui.js).

   ARGO.episode.kinds(rid, sys)           -> ["mail", "table", "filter", "answer", "reply", "note"]
                                             only the beats this email has for this system:
                                             filter only when a note of this system fired, note only when the
                                             correction of this email adds a notebook entry (source = rid),
                                             automatic emails (no ship can do it) only have mail and table.
   ARGO.episode.beats(rid, sys, opts)     -> [state, ...] one screen state per kind, in order
   ARGO.episode.finished(rid, sys, opts)  -> the state with everything shown (free play lands here)
   ARGO.episode.at(rid, sys, kind, opts)  -> the state of one kind ("done" is the finished state)
   ARGO.episode.LOG                       -> the six systems with a run log
   ARGO.episode.origin(entry)             -> where a notebook entry came from: "correction on 1 Oct", "news of 2 Oct"

   opts (all optional; the story uses them, free play does not):
     say:     {answer: {text: "...", small: "..."}, mail: {...}, done: {...}}   our own words for a beat kind,
              merged over the words made from the data (who, lamp, name, text, small, lock)
     compare: ["calc", "reads"]   the systems in the compare strip, from the reply on (default: the six with a log;
              [] hides the strip)
     tab:     {table: "email"}    another open tab for a beat kind

   Score before feedback (plan rule 6): before the reply beat no state holds the right answer, no route of the
   empty trip, no stamp, no compare strip and no lamp colour. The self-test checks it for every email.
*/
var ARGO = window.ARGO || (window.ARGO = {});

ARGO.episode = (function () {
  'use strict';
  var D = ARGO.data, W = ARGO.world;
  var LOG = Object.keys(D.systems).filter(function (k) { return D.systems[k].log; });
  var MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
  var CARGO = { steel_scrap: 'scrap steel', raw_sugar: 'raw sugar', dap: 'fertiliser (DAP)', urea: 'fertiliser (urea)' };
  var NO_SHIP_FILTERS = { port_closed: 1, customer_blocked: 1 };
  var TAB = { mail: 'email', table: 'ships', filter: 'ships', answer: 'ships', reply: 'ships', note: 'notebook', done: 'ships' };

  // ---------- small helpers for words ----------
  function shipName(id) { return id === 'NO_SHIP' ? 'no ship' : D.vessels[id].name; }
  function day(iso) { var d = new Date(iso); return d.getUTCDate() + ' ' + MONTHS[d.getUTCMonth()]; }
  function shortDay(iso) { return W.fmtDay(iso).slice(4); }                     // "1 Oct"
  function and(words) { return words.length < 2 ? words.join('') : words.slice(0, -1).join(', ') + ' and ' + words[words.length - 1]; }
  function cargoWord(c) { return CARGO[c] || c.replace(/_/g, ' '); }
  function num(n) { return String(n).replace(/\B(?=(\d{3})+(?!\d))/g, ','); }
  function lineOf(r, id) {
    if (id === 'NO_SHIP') return 'X';
    for (var i = 0; i < r.table.length; i++) if (r.table[i][1] === id) return r.table[i][0];
    return '?';
  }
  function window2(w) {   // "18 to 23 October" or "28 October to 2 November"
    var a = new Date(w[0] + 'T00:00:00Z'), b = new Date(w[1] + 'T00:00:00Z');
    return a.getUTCMonth() === b.getUTCMonth() ? a.getUTCDate() + ' to ' + day(b) : day(a) + ' to ' + day(b);
  }
  function origin(e) {
    var src = e.source || '';
    if (/^REQ-/.test(src)) return 'correction on ' + shortDay(D.requests[src] ? D.requests[src].t : e.created);
    if (/^NEWS-/.test(src)) return 'news of ' + shortDay(e.created);
    if (/^DOC-/.test(src)) return 'memo of ' + shortDay(e.created);
    return src;
  }
  function decision(rid, sys) {
    var d = D.decisions[sys] && D.decisions[sys][rid];
    if (!d) throw new Error('no decision of ' + sys + ' for ' + rid);
    return d;
  }
  function freshNotes(rid, sys) {
    return D.systems[sys].notebook ? (D.notebook[sys] || []).filter(function (e) { return e.source === rid; }) : [];
  }

  function kinds(rid, sys) {
    var r = D.requests[rid], d = decision(rid, sys);
    if (r.automatic) return ['mail', 'table'];
    var k = ['mail', 'table'];
    if (d.fired && d.fired.length) k.push('filter');
    k.push('answer', 'reply');
    if (freshNotes(rid, sys).length) k.push('note');
    return k;
  }

  // the narrator, Argo and the person: their words for each beat, made from the data in simple English
  function voice(kind, rid, sys, removed) {
    var r = D.requests[rid], d = decision(rid, sys);
    var load = W.portName(r.cargo.load), to = and(r.cargo.discharge.map(W.portName));
    var answer = d.c === 'NO_SHIP' ? 'No ship. We decline.' : 'I suggest ' + shipName(d.c) + ', line ' + lineOf(r, d.c) + '.';
    var n = r.table.length;
    if (kind === 'mail') {
      return { who: 'narrator', text: day(r.t) + '. A new email for ' + r.customer + ': ' + cargoWord(r.cargo.commodity) + ' from ' + load + ' to ' + to + '.',
        small: num(r.cargo.qty) + ' tonnes. Loading window: ' + window2(r.cargo.window) + '.' };
    }
    if (kind === 'table' && r.automatic) {
      return { who: 'narrator', text: 'None of our ships can do this one. So the answer is "no ship", and Argo is not asked.',
        small: 'This is an automatic email. Nobody corrects it.' };
    }
    if (kind === 'table') {
      return { who: 'narrator', text: n === 1 ? 'Only one of our ships can do it: line A.' : n + ' of our ships can do it. They are sorted by money: line A is best.',
        small: r.money_kind === 'result' ? 'Money here: the result after hire, in USD. Higher is better.' : 'Money here: break-even in USD per tonne. Lower is better.' };
    }
    if (kind === 'filter') {
      var stop = d.fired.filter(function (f) { return NO_SHIP_FILTERS[f.filter]; })[0], text;
      if (stop && stop.filter === 'port_closed') {
        var shut = W.closedAt(rid).filter(function (c) { return c === r.cargo.load || r.cargo.discharge.indexOf(c) >= 0; });
        text = 'A note says ' + (shut.length ? and(shut.map(W.portName)) + ' is closed' : 'a port on this trip is closed') + '. So: no ship.';
      } else if (stop) {
        text = 'A note says we do not quote ' + r.customer + '. So: no ship.';
      } else {
        text = 'A note removes ' + and(Object.keys(removed).map(function (id) {
          var why = removed[id].map(function (f) { return f.filter; });
          return shipName(id) + (why.indexOf('max_age') >= 0 ? ' (built ' + D.vessels[id].built + ')' : '');
        })) + '.';
      }
      return { who: 'narrator', text: text, small: 'Simple code applies the notebook before the model answers.' };
    }
    if (kind === 'answer') return { who: 'argo', lamp: 'off', text: answer, small: '' };
    var rep = d.reply, fin = rep.final, took = fin === 'NO_SHIP' ? 'no ship' : shipName(fin);
    if (kind === 'reply') {
      return { who: 'person', text: rep.msg,
        small: rep.ok ? 'Accepted. ' + (fin === 'NO_SHIP' ? 'We decline.' : took + ' sails.') : 'Changed. The person takes ' + took + '.' };
    }
    if (kind === 'note') {
      var type = freshNotes(rid, sys)[0].type;
      return { who: 'narrator', small: 'Argo reads its notebook with every new email.',
        text: type === 'rule' ? 'Argo writes the rule into its notebook.' : type === 'fact' ? 'Argo writes the fact into its notebook.'
          : 'No reason given. Argo can only keep it as an example in its notebook.' };
    }
    // done: Argo's answer with its lamp, and the person's words below
    return { who: 'argo', lamp: rep.ok ? 'green' : 'red', text: answer, small: 'The person: "' + rep.msg + '"' };
  }

  // the state of one beat. Every beat shows everything of the beats before it.
  function at(rid, sys, kind, opts) {
    opts = opts || {};
    var r = D.requests[rid];
    if (!r) throw new Error('unknown email ' + rid);
    var d = decision(rid, sys), ks = kinds(rid, sys);
    var upto = kind === 'done' ? ks.length - 1 : ks.indexOf(kind);
    if (upto < 0) throw new Error(rid + ' has no beat "' + kind + '" for ' + sys);
    function has(k) { var i = ks.indexOf(k); return i >= 0 && i <= upto; }
    var replied = has('reply'), stops = [r.cargo.load].concat(r.cargo.discharge);

    // the map
    var ports = {}, free = {}, badges = {};
    ports[r.cargo.load] = 'load';
    r.cargo.discharge.forEach(function (c) { if (!ports[c]) ports[c] = 'discharge'; });
    r.table.forEach(function (row) { free[row[1]] = row[2]; badges[row[1]] = row[0]; if (!ports[row[2]]) ports[row[2]] = 'normal'; });
    var map = { camera: { fit: Object.keys(ports) }, at: rid, ports: ports, closed: W.closedAt(rid), routes: [], badges: {}, dim: [], crossed: [], cursors: [] };
    for (var i = 0; i + 1 < stops.length; i++) if (stops[i] !== stops[i + 1]) map.routes.push({ from: stops[i], to: stops[i + 1], kind: 'loaded' });
    if (has('table')) { map.badges = badges; map.dim = 'others'; }

    // which ship rows a note removed, and which note did it
    var removed = {}, noShip = null, notes = {};
    (d.fired || []).forEach(function (f) { notes[f.filter] = f.note; if (NO_SHIP_FILTERS[f.filter] && !noShip) noShip = f; });
    if (has('filter')) {
      Object.keys(d.removed || {}).forEach(function (id) {
        removed[id] = d.removed[id].map(function (f) { return { filter: f, note: notes[f] || null }; });
      });
      map.crossed = Object.keys(removed);
    }
    if (has('answer') && d.c !== 'NO_SHIP') map.cursors = [{ ship: d.c, system: sys }];

    // from the reply on: the right answer, the empty trip, the sailing ship
    var sail = null, fin = replied ? d.reply.final : null;
    if (fin && fin !== 'NO_SHIP' && free[fin]) {
      if (free[fin] !== r.cargo.load) map.routes.unshift({ from: free[fin], to: r.cargo.load, kind: 'empty' });
      sail = { ship: fin, stops: (free[fin] !== r.cargo.load ? [free[fin]] : []).concat(stops) };
    }
    var compare = null;
    if (replied) {
      compare = (opts.compare || LOG).map(function (s) { var c = decision(rid, s).c; return { system: s, choice: c, right: c === r.correct }; });
      if (!compare.length) compare = null;
    }

    var nb = D.systems[sys].notebook
      ? { system: sys, at: rid, fresh: has('note') ? freshNotes(rid, sys).map(function (e) { return e.id; }) : [],
        fired: has('filter') ? (d.fired || []).map(function (f) { return f.note; }) : [], showRetired: false }
      : { system: sys, none: true };
    var k = kind === 'done' ? 'done' : kind;
    var say = Object.assign({ lamp: 'off', small: '' }, voice(r.automatic && k === 'done' ? 'table' : k, rid, sys, removed), (opts.say || {})[k] || {});
    return {
      kind: k, rid: rid, system: sys,
      top: { week: r.week, day: W.fmtDay(r.t) + ' ' + r.t.slice(0, 4), system: r.automatic ? null : sys, automatic: !!r.automatic },
      map: map, sail: sail,
      panel: {
        tab: (opts.tab || {})[k] || TAB[k], rid: rid,
        table: { choice: has('answer') ? d.c : null, right: fin, removed: removed, noShip: has('filter') ? noShip : null,
          stamp: replied ? (d.reply.ok ? 'ACCEPTED' : 'CHANGED') : null, highlight: null },
        notebook: nb, compare: compare
      },
      say: say,
      dots: { i: kind === 'done' ? ks.length : upto, n: ks.length + 1 },
      card: null
    };
  }

  function beats(rid, sys, opts) { return kinds(rid, sys).map(function (k) { return at(rid, sys, k, opts); }); }
  function finished(rid, sys, opts) { return at(rid, sys, 'done', opts); }

  return { kinds: kinds, beats: beats, finished: finished, at: at, LOG: LOG, origin: origin, shipName: shipName, num: num };
})();
