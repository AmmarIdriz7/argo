/* charts.js: the two charts of the story, as HTML and SVG in the pixel style of the page (plan 5.4, 5.6).

   ARGO.charts.weeks(el, {systems: ["calc", "replay", "noreplay"], week: 6, scores})
       right answers per week, one line per system, the week `week` lit in gold.
   ARGO.charts.bars(el, {systems: ["calc", "filter", ...], ceiling: "ceiling", scores, where, focus: ["filter", "calc"]})
       right answers on the stream emails, one bar per system with its range; the ceiling as a dashed line.
       focus: these bars stay strong, the others go pale (the story lights the two it talks about).
   ARGO.charts.table(el, spec)   the same numbers as a plain table (the table view of a chart; the side panel)
   el is emptied and filled. `scores` defaults to ARGO.data.scores (the scores page may pass ARGO.data.world2.scores);
   `where` is the name of the world in the title (default "world 1").

   Every number comes from data.js and carries its n: in the title, under the axis, or in the tooltip of a
   mark (the dotted words of ui.js: class "term", data-tip). An extra system has the EXTRA tag next to its name.
   Identity never rests on colour alone: lines have their own marker shape and a name at their end.
   Colours (dataviz check on the paper surface): calculator ink (the neutral bar to beat), the others teal and
   orange (they pass the colour-blind separation check; their contrast is low, so names and values are text).
*/
var ARGO = window.ARGO || (window.ARGO = {});

ARGO.charts = (function () {
  'use strict';
  var D = ARGO.data;
  var NS = (function () { var d = document.createElement('div'); d.innerHTML = '<svg></svg>'; return d.firstChild.namespaceURI; })();   // the SVG namespace, read from the browser (no URL in our code)
  var TOO_FEW = 20;   // below this n a number gets "too few to trust" (the same rule as the builder)
  var LINE = { calc: '--ink', replay: '--teal', noreplay: '--orange', filter: '--gold', reads: '--sea-light', once: '--grey' };
  var SHAPE = ['square', 'circle', 'diamond', 'triangle'];

  function rightOf(r, n) { return r + ' of ' + n + (n < TOO_FEW ? ' (too few to trust)' : ''); }
  function pct(x) { return x.toFixed(1) + '%'; }
  function color(v) { return ARGO.sprites.color(v); }
  function el(tag, cls, text) { var e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; }
  function svg(tag, attrs, parent) {
    var e = document.createElementNS(NS, tag);
    Object.keys(attrs).forEach(function (k) { e.setAttribute(k, attrs[k]); });
    if (parent) parent.appendChild(e);
    return e;
  }
  function name(sys) { return D.systems[sys].name; }
  function nameWithTag(parent, sys) {
    parent.appendChild(el('span', 'nm', name(sys)));
    if (D.systems[sys].extra) parent.appendChild(el('span', 'tag-extra', 'EXTRA'));
  }
  function tip(node, text) { node.setAttribute('class', (node.getAttribute('class') || '') + ' term'); node.setAttribute('data-tip', text); }
  function head(box, title, sub) {
    var h = box.appendChild(el('div', 'chead'));
    h.appendChild(el('h3', null, title));
    if (sub) h.appendChild(el('div', 'hint', sub));
    return h;
  }

  // ---------- right answers per week: lines ----------
  function weeks(box, o) {
    var S = ARGO.S, sc = o.scores || D.scores, sys = o.systems;
    var wk = Object.keys(sc[sys[0]].by_week).sort(function (a, b) { return a - b; });
    var ns = wk.map(function (w) { return sc[sys[0]].by_week[w].n; });
    box.textContent = '';
    head(box, 'Right answers per week', 'Share of the emails of each week that got the right ship. n under each week.');
    var legend = box.appendChild(el('div', 'clegend'));
    var W = box.clientWidth - 12 * S, H = Math.round(W * 0.45);   // a fixed shape: it fits the map box at 1280 x 720 and up
    var g = svg('svg', { width: W, height: H, 'shape-rendering': 'crispEdges', class: 'cweeks' }, box);
    var L = 26 * S, R = 104 * S, T = 8 * S, B = 24 * S, pw = W - L - R, ph = H - T - B;
    function X(i) { return Math.round(L + pw * (i + 0.5) / wk.length); }
    function Y(v) { return Math.round(T + ph * (1 - v / 100)); }
    var colW = pw / wk.length;
    wk.forEach(function (w, i) {   // the lit week first, under everything
      if (+w === o.week) svg('rect', { x: Math.round(X(i) - colW / 2), y: T, width: Math.round(colW), height: ph, fill: color('--gold'), opacity: 0.35 }, g);
    });
    [0, 25, 50, 75, 100].forEach(function (v) {   // hairline grid, solid
      svg('rect', { x: L, y: Y(v), width: pw, height: 1, fill: v ? color('--paper-shade') : color('--ink') }, g);
      svg('text', { x: L - 3 * S, y: Y(v) + 3 * S, 'text-anchor': 'end', class: 'ax' }, g).textContent = v + '%';
    });
    wk.forEach(function (w, i) {
      var t = svg('text', { x: X(i), y: T + ph + 10 * S, 'text-anchor': 'middle', class: 'ax' + (+w === o.week ? ' lit' : '') }, g);
      t.textContent = 'week ' + w;
      svg('text', { x: X(i), y: T + ph + 19 * S, 'text-anchor': 'middle', class: 'ax small' }, g).textContent = 'n ' + ns[i];
    });
    var ends = [];
    sys.forEach(function (s, k) {
      var c = color(LINE[s] || '--grey'), pts = wk.map(function (w, i) { return [X(i), Y(sc[s].by_week[w].top1)]; });
      svg('polyline', { points: pts.map(function (p) { return p.join(','); }).join(' '), fill: 'none', stroke: c, 'stroke-width': S, 'shape-rendering': 'auto' }, g);
      pts.forEach(function (p, i) {
        var v = sc[s].by_week[wk[i]];
        marker(g, SHAPE[k % SHAPE.length], p[0], p[1], 3 * S, c);
        var hit = svg('rect', { x: p[0] - 6 * S, y: p[1] - 6 * S, width: 12 * S, height: 12 * S, fill: 'transparent' }, g);
        tip(hit, 'Week ' + wk[i] + ' · ' + name(s) + ': ' + pct(v.top1) + ' right (' + rightOf(v.right, v.n) + ')');
        if (+wk[i] === o.week) {   // the lit week: its value with the name; equal values share one label
          var same = ends.filter(function (e) { return e.lit && e.y === p[1]; })[0];
          if (same) same.text += ', ' + (SHORT[s] || name(s)); else ends.push({ x: p[0], y: p[1], text: rightOf(v.right, v.n) + ' · ' + (SHORT[s] || name(s)), lit: true });
        }
      });
      var last = pts[pts.length - 1], twin = ends.filter(function (e) { return !e.lit && e.y === last[1]; })[0];   // lines that end on one dot share a label
      if (twin) twin.text += ', ' + (SHORT[s] || name(s)); else ends.push({ x: last[0], y: last[1], text: SHORT[s] || name(s) });
      var item = legend.appendChild(el('span', 'it'));
      var sw = svg('svg', { width: 10 * S, height: 8 * S }, item);
      svg('rect', { x: 0, y: 4 * S - S / 2, width: 10 * S, height: S, fill: c }, sw);
      marker(sw, SHAPE[k % SHAPE.length], 5 * S, 4 * S, 3 * S, c);
      nameWithTag(item, s);
    });
    // labels: the values of the lit week next to their dot, the names at the line ends; never on top of each other
    var used = [];
    ends.forEach(function (e) {
      var y = e.y + 3 * S;
      while (used.some(function (u) { return Math.abs(u.y - y) < 9 * S && Math.abs(u.x - e.x) < 40 * S; })) y += 9 * S;
      used.push({ x: e.x, y: y });
      var t = svg('text', { x: e.x + 6 * S, y: y, class: 'lab' + (e.lit ? ' val' : '') }, g);
      t.textContent = e.text;
      if (e.lit) {   // a paper box behind the value, so the lines do not cross it
        var bb = t.getBBox();
        g.insertBefore(svg('rect', { x: bb.x - S, y: bb.y, width: bb.width + 2 * S, height: bb.height, fill: color('--paper') }), t);
      }
    });
  }
  var SHORT = { calc: 'Calculator', replay: 'with replay', noreplay: 'no replay', filter: 'Notebook + code', reads: 'Reads notebook', once: 'Trained once' };
  function marker(g, shape, x, y, r, c) {
    var ring = color('--paper');
    if (shape === 'square') { svg('rect', { x: x - r - 1, y: y - r - 1, width: 2 * r + 2, height: 2 * r + 2, fill: ring }, g); svg('rect', { x: x - r, y: y - r, width: 2 * r, height: 2 * r, fill: c }, g); return; }
    var pts = shape === 'diamond' ? [[0, -r - 1], [r + 1, 0], [0, r + 1], [-r - 1, 0]] : shape === 'triangle' ? [[0, -r - 1], [r + 1, r], [-r - 1, r]] : null;
    if (!pts) { svg('circle', { cx: x, cy: y, r: r + 1, fill: ring, 'shape-rendering': 'auto' }, g); svg('circle', { cx: x, cy: y, r: r, fill: c, 'shape-rendering': 'auto' }, g); return; }
    var p = function (k) { return pts.map(function (q) { return (x + q[0] * k) + ',' + (y + q[1] * k); }).join(' '); };
    svg('polygon', { points: p(1.3), fill: ring, 'shape-rendering': 'auto' }, g);
    svg('polygon', { points: p(1), fill: c, 'shape-rendering': 'auto' }, g);
  }

  // ---------- right answers on the stream: bars with ranges ----------
  function bars(box, o) {
    var sc = o.scores || D.scores, sys = o.systems, n = sc[sys[0]].stream.n;
    box.textContent = '';
    head(box, 'Right answers on the ' + n + ' stream emails of ' + (o.where || 'world 1'),
      'Bar: the share right. Thin line: its range. Point at a bar for the counts.');
    var grid = box.appendChild(el('div', 'cbars'));
    var axis = grid.appendChild(el('div', 'crow axis'));
    axis.appendChild(el('span', 'cl'));
    var scale = axis.appendChild(el('span', 'cplot'));
    [0, 25, 50, 75, 100].forEach(function (v) { var t = scale.appendChild(el('span', 'tick', v + '%')); t.style.left = v + '%'; });
    axis.appendChild(el('span', 'cv'));
    sys.forEach(function (s) {
      var st = sc[s].stream, pale = o.focus && o.focus.indexOf(s) < 0;
      var row = grid.appendChild(el('div', 'crow' + (D.systems[s].extra ? ' hero' : '') + (pale ? ' pale' : '')));
      nameWithTag(row.appendChild(el('span', 'cl')), s);
      var plot = row.appendChild(el('span', 'cplot'));
      [25, 50, 75].forEach(function (v) { plot.appendChild(el('span', 'grid')).style.left = v + '%'; });
      var bar = plot.appendChild(el('span', 'bar'));
      bar.style.width = st.top1 + '%';
      var rg = plot.appendChild(el('span', 'rng'));
      rg.style.left = st.range[0] + '%'; rg.style.width = (st.range[1] - st.range[0]) + '%';
      tip(plot, name(s) + ': ' + pct(st.top1) + ' right, ' + rightOf(st.right, st.n) + '. Range ' + st.range[0].toFixed(1) + ' to ' + st.range[1].toFixed(1) + '.');
      var v = row.appendChild(el('span', 'cv'));
      v.appendChild(el('b', null, pct(st.top1)));
      v.appendChild(el('span', 'hint', ' ' + rightOf(st.right, st.n)));
    });
    if (o.ceiling && sc[o.ceiling]) {   // the ceiling: a dashed line across all bars, its name at the foot
      var c = sc[o.ceiling].stream, line = grid.appendChild(el('span', 'ceil'));
      line.style.setProperty('--at', c.top1 / 100);
      var foot = grid.appendChild(el('div', 'crow foot'));
      foot.appendChild(el('span', 'cl'));
      var lab = foot.appendChild(el('span', 'cplot')).appendChild(el('span', 'ceillab', '┆ ceiling ' + pct(c.top1) + ' (' + rightOf(c.right, c.n) + ')'));
      lab.style.left = c.top1 + '%';
      tip(lab, D.systems[o.ceiling].name + '. Range ' + c.range[0].toFixed(1) + ' to ' + c.range[1].toFixed(1) + '.');
      foot.appendChild(el('span', 'cv'));
    }
  }

  // ---------- the table view: the numbers of a chart as rows ----------
  function table(box, o) {
    var sc = o.scores || D.scores, t = el('table', 'ctable');
    box.appendChild(el('div', 'hint', 'The numbers of the chart. Too few to trust: n below ' + TOO_FEW + '.'));
    box.appendChild(t);
    function row(cells, cls) {
      var tr = t.appendChild(el('tr', cls));
      cells.forEach(function (c) { var td = tr.appendChild(el(cls === 'th' ? 'th' : 'td')); if (typeof c === 'string') td.textContent = c; else nameWithTag(td, c.sys); });
    }
    if (o.type === 'bars') {
      row(['', 'right', 'share', 'range'], 'th');
      o.systems.concat(o.ceiling ? [o.ceiling] : []).forEach(function (s) {
        var st = sc[s].stream;
        row([{ sys: s }, rightOf(st.right, st.n), pct(st.top1), st.range[0].toFixed(1) + ' to ' + st.range[1].toFixed(1)], o.focus && o.focus.indexOf(s) >= 0 ? 'lit' : '');
      });
      return;
    }
    row(['week'].concat(o.systems.map(function (s) { return SHORT[s] || name(s); })), 'th');
    Object.keys(sc[o.systems[0]].by_week).sort(function (a, b) { return a - b; }).forEach(function (w) {
      row([w].concat(o.systems.map(function (s) { var v = sc[s].by_week[w]; return rightOf(v.right, v.n); })), +w === o.week ? 'lit' : '');
    });
  }

  return { weeks: weeks, bars: bars, table: table, rightOf: rightOf };
})();
