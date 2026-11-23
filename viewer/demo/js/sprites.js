/* sprites.js: every picture of the demo, drawn by us as small text grids (plan 6.4).

   One sprite is a list of strings. Each character is a palette key ('.' is empty).
   The palette names CSS colour variables from style.css, so all colours live in one place.
   Four keys are swapped when the sprite is made:
     S  stripe and funnel colour of a ship (orange for Argo Bulk "AB-", teal for Lindqvist "LQ-")
     F  funnel top (ink, or white for a ship with a scrubber)
     C  cursor colour (one per system)
     L  lamp colour of the lighthouse (green after a right answer, red after a wrong one)

   ARGO.sprites.get(name, opts)   -> a small canvas, made once and cached (opts: swap, flip, dim, frame)
   ARGO.sprites.ship(id, opts)    -> the canvas for one of our ships (size, owner, scrubber from data.js)
   ARGO.sprites.face(who, lamp)   -> a 24 x 24 face canvas for the dialogue box
   ARGO.sprites.big(canvas, k)    -> a new canvas k times larger, sharp (for HTML: legend, dialogue, sheet)
   ARGO.sprites.scene(w, h)       -> the picture behind the title cards, w x h game pixels (always the same)
   ARGO.sprites.color(name)       -> the hex colour of a CSS variable, e.g. color('--sea')
   ARGO.sprites.check()           -> a list of problems (empty when every grid is well formed)
   ARGO.sprites.sheet(el)         -> draws every sprite and frame, 4 times larger, into el (?sheet=1)
*/
var ARGO = window.ARGO || (window.ARGO = {});

ARGO.sprites = (function () {
  'use strict';

  var PAL = {
    '.': null,
    k: '--ink', K: '--border', p: '--paper', P: '--paper-shade', w: '--white',
    n: '--deep', u: '--sea', l: '--sea-light', f: '--foam',
    g: '--land', G: '--land-dark', s: '--sand', d: '--dry',
    o: '--orange', t: '--teal', R: '--right', r: '--wrong', y: '--gold', a: '--grey',
    m: '--pink', M: '--pink-dark'
  };
  var SWAP_DEFAULT = { S: '--orange', F: '--ink', C: '--gold', L: '--gold' };
  var SHIP_W = { handy: 12, supra: 14, ultra: 16 };

  var GRIDS = {
    // ships face right; the bow (front) is on the right, the bridge on the left
    ship_handy: [
      '..FF........',
      '..SS........',
      '.pppp.......',
      '.pkkp.aa.aak',
      'kkkkkkkkkkkk',
      'kSSSSSSSSSSk',
      'kSSSSSSSSSk.',
      '.kkkkkkkkk..'
    ],
    ship_supra: [
      '..FF..........',
      '..SS..........',
      '.pppp.........',
      '.pkkp.aa.aa..k',
      'kkkkkkkkkkkkkk',
      'kSSSSSSSSSSSSk',
      'kSSSSSSSSSSSk.',
      '.kkkkkkkkkkk..'
    ],
    ship_ultra: [
      '..FF............',
      '..SS............',
      '.pppp...........',
      '.pkkp.aa.aa.aa.k',
      'kkkkkkkkkkkkkkkk',
      'kSSSSSSSSSSSSSSk',
      'kSSSSSSSSSSSSSk.',
      '.kkkkkkkkkkkkk..'
    ],
    // a port: a small office with a roof on a pier
    port: [
      '...kk...',
      '..kook..',
      '.kooook.',
      'kkkkkkkk',
      '.kpkkpk.',
      '.kpkkpk.',
      'kkkkkkkk',
      'kaaaaaak'
    ],
    // a port at whole-map zoom: only a dot
    dot: [
      '.kk.',
      'kppk',
      'kppk',
      '.kk.'
    ],
    flag_load: [
      'kkkkkkkkk',
      'kRRRRRRRk',
      'kRRpRRRRk',
      'kRRpRRRRk',
      'kRRpRRRRk',
      'kRRpRRRRk',
      'kRRpppRRk',
      'kRRRRRRRk',
      'kkkkkkkkk',
      'k........',
      'k........'
    ],
    // the discharge flag: a checked strip on the left and a bold D (its stem two pixels wide, so it reads at 2x)
    flag_discharge: [
      'kkkkkkkkk',
      'kkppppppk',
      'kppkkkppk',
      'kkpkkpkpk',
      'kppkkpkpk',
      'kkpkkpkpk',
      'kppkkkppk',
      'kkppppppk',
      'kkkkkkkkk',
      'k........',
      'k........'
    ],
    barrier: [
      'kkkkkkkkkkkk',
      'krrpprrpprrk',
      'krrpprrpprrk',
      'kkkkkkkkkkkk',
      '.kk......kk.',
      '.kk......kk.',
      '.kk......kk.'
    ],
    // the cursor points right; it is mirrored to point left
    cursor: [
      '....k...',
      '....kk..',
      'kkkkkCk.',
      'kCCCCCCk',
      'kCCCCCCk',
      'kkkkkCk.',
      '....kk..',
      '....k...'
    ],
    cross: [
      'kk.....kk',
      'krk...krk',
      '.krk.krk.',
      '..krkrk..',
      '...krk...',
      '..krkrk..',
      '.krk.krk.',
      'krk...krk',
      'kk.....kk'
    ],
    lock: [
      '..kkk..',
      '.k...k.',
      '.k...k.',
      'kkkkkkk',
      'kyyyyyk',
      'kyykyyk',
      'kyykyyk',
      'kkkkkkk'
    ],
    envelope: [
      'kkkkkkkkkkk',
      'kkpppppppkk',
      'kpkpppppkpk',
      'kppkpppkppk',
      'kpppkrkpppk',
      'kppppppppPk',
      'kPPPPPPPPPk',
      'kkkkkkkkkkk'
    ],
    newspaper: [
      'kkkkkkkkkkkkkk',
      'kppppppppppppk',
      'kpkkkkkkkkkkpk',
      'kppppppppppppk',
      'kpaaaappaaaapk',
      'kppppppppppppk',
      'kpaaaappaaaapk',
      'kppppppppppppk',
      'kpaaaappaaaapk',
      'kkkkkkkkkkkkkk'
    ],
    memo: [
      'kkkkkkkk..',
      'kppppppkk.',
      'kppppppkPk',
      'kppppppkkk',
      'kpaaaaaapk',
      'kppppppppk',
      'kpaaaaaapk',
      'kppppppppk',
      'kpaaaapppk',
      'kppppppppk',
      'kpaaaaaapk',
      'kkkkkkkkkk'
    ],

    // ---- faces for the dialogue box, 24 x 24 ----
    face_compass: [
      '.........kyyyyk.........',
      '........kykkkkyk........',
      '........kyk..kyk........',
      '.......kkyyyyyykk.......',
      '.....kkyyyyyyyyyykk.....',
      '....kyyyyppppppyyyyk....',
      '...kyyyppppkkppppyyyk...',
      '...kyyppppprrpppppyyk...',
      '..kyypppppprrppppppyyk..',
      '..kyyppppprrrrpppppyyk..',
      '.kyypppppprrrrppppppyyk.',
      '.kyypppppppkkpppppppyyk.',
      '.kyypppkkppkkppkkpppyyk.',
      '.kyypkpkkppaappkkpkpyyk.',
      '.kyypppppppaapppppppyyk.',
      '.kyyppmmppppppppmmppyyk.',
      '..kyyppppkppppkppppyyk..',
      '..kyypppppkkkkpppppyyk..',
      '...kyyppppppppppppyyk...',
      '...kyyyppppkkppppyyyk...',
      '....kyyyyppppppyyyyk....',
      '.....kkyyyyyyyyyykk.....',
      '.......kkyyyyyykk.......',
      '.........kkkkkk.........'
    ],
    face_lighthouse: [
      '..........krrk..........',
      '.........krrrrk.........',
      '...L....krrrrrrk....L...',
      '....L...kkkkkkkk...L....',
      '.......kLLkLLkLLk.......',
      '..LLL..kLLkLLkLLk..LLL..',
      '.......kLLkLLkLLk.......',
      '....L.kkkkkkkkkkkk.L....',
      '...L...krrrrrrrrk...L...',
      '.......krrrrrrrrk.......',
      '.......kppppppppk.......',
      '.......kpkkppkkpk.......',
      '.......kpkkppkkpk.......',
      '......kppppppppppk......',
      '......kpmmkppkmmpk......',
      '......kppppkkppppk......',
      '......kppppppppppk......',
      '......krrrrrrrrrrk......',
      '.....krrrrrrrrrrrrk.....',
      '.....krrrrrrrrrrrrk.....',
      '.....kpppppkkpppppk.....',
      '....kkpppppkkpppppkk....',
      '...kaaaaaaaaaaaaaaaak...',
      '...kaaaaaaaaaaaaaaaak...'
    ],
    face_person: [
      '........................',
      '.....kkkkkkkkkkkkkk.....',
      '....kaaaaaaaaaaaaaak....',
      '...kakkkkkkkkkkkkkkak...',
      '...kak.kkkkkkkkkk.kak...',
      '...kakkkkkkkkkkkkkkak...',
      '...kkkkkddddddddkkkkk...',
      '..kaaaddddddddddddaaak..',
      '..kaaaddddddddddddaaak..',
      '..kaaadddkkdddkkddaaak..',
      '..kaaadddkkdddkkddaaak..',
      '..kaaaddddddddddddaaak..',
      '...kkkddddkddkddddakk...',
      '......kddddkkddddkakkk..',
      '.......kdddddoodkkaaaak.',
      '........kddddddk..kkkk..',
      '.....kkkkkkkkkkkkkk.....',
      '....kuuuuuppppuuuuuk....',
      '....kuuuuuppppuuuuuk....',
      '....kuuuuuuuuuuuuuuk....',
      '....kuuuuuuuuuuPPPPPk...',
      'kkkkkuuuuuuuuuuPPPPPkkkk',
      'KKKKKKKKKKKKKKKKKKKKKKKK',
      'KKKKKKKKKKKKKKKKKKKKKKKK'
    ],
    face_calculator: [
      '....kkkkkkkkkkkkkkkk....',
      '...kaaaaaaaaaaaaaaaak...',
      '...kaaaaaaaaaaaaaaaak...',
      '...kaaffkkffffkkffaak...',
      '...kaaffkkffffkkffaak...',
      '...kaaffffffffffffaak...',
      '...kaafffkffffkfffaak...',
      '...kaaffffkkkkffffaak...',
      '...kaaffffffffffffaak...',
      '...kaaaaaaaaaaaaaaaak...',
      '...kaaaaaaaaaaaaaaaak...',
      '...kaappappappappaaak...',
      '...kaappappappappaaak...',
      '...kaaaaaaaaaaaaaaaak...',
      '...kaappappappappaaak...',
      '...kaappappappappaaak...',
      '...kaaaaaaaaaaaaaaaak...',
      '...kaappappappappaaak...',
      '...kaappappappappaaak...',
      '...kaaaaaaaaaaaaaaaak...',
      '...kaappappappaooaaak...',
      '...kaappappappaooaaak...',
      '...kaaaaaaaaaaaaaaaak...',
      '....kkkkkkkkkkkkkkkk....'
    ],
    face_robot: [
      '...........kk...........',
      '..........kyyk..........',
      '..........kyyk..........',
      '...........kk...........',
      '....kkkkkkkkkkkkkkkk....',
      '...kaaaaaaaaaaaaaaaak...',
      '...kaaakkkkaakkkkaaak...',
      '..kkaakffffkkffffkaakk..',
      '.kyyaakfkkfkkfkkfkaayyk.',
      '.kyyaakffffkkffffkaayyk.',
      '.kyyaaakkkkaakkkkaaayyk.',
      '.kyyaaaaaaaaaaaaaaaayyk.',
      '..kkaaaaaaaaaaaaaaaakk..',
      '...kaaaaakpkpkkaaaaak...',
      '...kaaaaaaaaaaaaaaaak...',
      '...kaaaaaaaaaaaaaaaak...',
      '....kkkkkkkkkkkkkkkk....',
      '......kaaaaaaaaaak......',
      '......kaaaaaaaaaak......',
      '......kaaaooooaaak......',
      '......kaaaooooaaak......',
      '......kaaaaaaaaaak......',
      '......kaaaaaaaaaak......',
      '......kaaaaaaaaaak......'
    ],
    face_notebook: [
      '......kkkkkkkkkkkkkk....',
      '.....kttttttttttttttk...',
      '....kpktttttttttttttk...',
      '.....kttttttttttttttk...',
      '.....ktttpppppppppttk...',
      '....kpkttpaaaaaaapttk...',
      '.....ktttpppppppppttk...',
      '.....ktttpaaaaapppttk...',
      '....kpkttpppppppppttk...',
      '.....kttttttttttttttk...',
      '.....kttttttttttttttk...',
      '....kpktttttttttttttk...',
      '.....kttttkktttkktttk...',
      '.....kttttkktttkktttk...',
      '....kpktttttttttttttk...',
      '.....kttttkttttkttttk...',
      '.....ktttttkkkktttttk...',
      '....kpktttttttttttttk...',
      '.....kttttttttttttttk...',
      '.....kttttttttttttttk...',
      '....kpktttttttttttttk...',
      '.....kttttttttttttttk...',
      '.....kttttttttttrrttk...',
      '......kkkkkkkkkkrrkk....'
    ],
    face_brain: [
      '......kkkkkkkkkkkk......',
      '.....kaaaaaaaaaaaak.....',
      '.....kaaaaaaaaaaaak.....',
      '.....kaaaaaaaaaaaak.....',
      '....kffffffffffffffk....',
      '...kffffffffffffffffk...',
      '...kffffffmmmmffwfffk...',
      '...kffwfmmMmmMmmffffk...',
      '...kffwmmMmmMmmMmfffk...',
      '...kffmmmmmMmmmmmmffk...',
      '...kffwmmmmmmmmmmmffk...',
      '...kffmmmkkmmmkkmmffk...',
      '...kffmmmkkmmmkkmmffk...',
      '...kffmmmmmmmmmmmmffk...',
      '...kffmmmmmmmmmmmmffk...',
      '...kffmmmmkmmkmmmmffk...',
      '...kfffmmmmkkmmmmfffk...',
      '...kffffmmmmmmmmfwffk...',
      '...kffffffmmmmffffffk...',
      '...kfffffffMMfffffffk...',
      '...kfffffffMMfffffffk...',
      '...kffffffffffffffffk...',
      '..kKKKKKKKKKKKKKKKKKKk..',
      '..kKKKKKKKKKKKKKKKKKKk..'
    ]
  };

  // letters for the 7 x 7 badges (3 x 5 each): a gold letter on an ink tile with round corners
  var GLYPHS = {
    A: ['.x.', 'x.x', 'xxx', 'x.x', 'x.x'], B: ['xx.', 'x.x', 'xx.', 'x.x', 'xx.'],
    C: ['.xx', 'x..', 'x..', 'x..', '.xx'], D: ['xx.', 'x.x', 'x.x', 'x.x', 'xx.'],
    E: ['xxx', 'x..', 'xx.', 'x..', 'xxx'], F: ['xxx', 'x..', 'xx.', 'x..', 'x..'],
    G: ['.xx', 'x..', 'x.x', 'x.x', '.xx'], H: ['x.x', 'x.x', 'xxx', 'x.x', 'x.x'],
    X: ['x.x', 'x.x', '.x.', 'x.x', 'x.x']
  };
  Object.keys(GLYPHS).forEach(function (ch) {
    var rows = ['.kkkkk.'];
    GLYPHS[ch].forEach(function (g) { rows.push('kk' + g.replace(/x/g, 'y').replace(/\./g, 'k') + 'kk'); });
    rows.push('.kkkkk.');
    GRIDS['badge_' + ch] = rows;
  });

  // ---- checking ----
  function check() {
    var problems = [];
    Object.keys(GRIDS).forEach(function (name) {
      var rows = GRIDS[name];
      if (!rows.length) problems.push(name + ': no rows');
      rows.forEach(function (row, i) {
        if (row.length !== rows[0].length) problems.push(name + ': row ' + i + ' has ' + row.length + ' characters, row 0 has ' + rows[0].length);
        for (var j = 0; j < row.length; j++) {
          var c = row[j];
          if (!(c in PAL) && !(c in SWAP_DEFAULT)) problems.push(name + ': unknown key "' + c + '" in row ' + i);
        }
      });
      if (/^face_/.test(name) && (rows.length !== 24 || rows[0].length !== 24)) problems.push(name + ': a face must be 24 x 24');
    });
    Object.keys(SHIP_W).forEach(function (size) {
      var rows = GRIDS['ship_' + size];
      if (rows[0].length !== SHIP_W[size] || rows.length !== 8) problems.push('ship_' + size + ': must be ' + SHIP_W[size] + ' x 8');
    });
    return problems;
  }

  // ---- colours (read from the CSS variables once) ----
  var hexCache = {};
  function color(varName) {
    if (!(varName in hexCache)) {
      hexCache[varName] = getComputedStyle(document.documentElement).getPropertyValue(varName).trim() || '#ff00ff';
    }
    return hexCache[varName];
  }
  function rgb(hex) {
    var n = parseInt(hex.slice(1), 16);
    return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
  }

  // ---- making canvases ----
  var cache = {};
  function canvas(w, h) {
    var c = document.createElement('canvas');
    c.width = w; c.height = h;
    return c;
  }

  // opts: swap {S: '--teal', ...}, flip (mirror left-right), dim (mixed with the deep sea), frame (1 = one pixel lower)
  function get(name, opts) {
    opts = opts || {};
    var key = name + '|' + JSON.stringify(opts);
    if (cache[key]) return cache[key];
    var rows = GRIDS[name];
    if (!rows) throw new Error('no sprite ' + name);
    var w = rows[0].length, h = rows.length, extra = opts.frame !== undefined ? 1 : 0;
    var c = canvas(w, h + extra), ctx = c.getContext('2d');
    var swap = Object.assign({}, SWAP_DEFAULT, opts.swap || {});
    var dimTo = rgb(color('--deep'));
    var img = ctx.createImageData(w, h + extra), dy = opts.frame === 1 ? 1 : 0;
    for (var y = 0; y < h; y++) {
      for (var x = 0; x < w; x++) {
        var k = rows[y][opts.flip ? w - 1 - x : x];
        var v = k in swap ? swap[k] : PAL[k];
        if (!v) continue;
        var col = rgb(color(v)), i = ((y + dy) * w + x) * 4;
        if (opts.dim) col = col.map(function (ch, j) { return Math.round(ch * 0.45 + dimTo[j] * 0.55); });
        img.data[i] = col[0]; img.data[i + 1] = col[1]; img.data[i + 2] = col[2]; img.data[i + 3] = 255;
      }
    }
    ctx.putImageData(img, 0, 0);
    cache[key] = c;
    return c;
  }

  // the canvas for one ship of data.js: size, owner colour and scrubber are read from the vessel
  function ship(id, opts) {
    opts = opts || {};
    var v = (ARGO.data && ARGO.data.vessels[id]) || { size: 'handy', scrubber: false };
    return get('ship_' + v.size, {
      swap: { S: id.indexOf('LQ-') === 0 ? '--teal' : '--orange', F: v.scrubber ? '--white' : '--ink' },
      flip: !!opts.flip, dim: !!opts.dim, frame: opts.frame ? 1 : 0
    });
  }

  var LAMPS = { green: '--right', red: '--wrong', off: '--grey' };   // off is grey: no colour before the reply
  // who: compass, lighthouse, person, calculator, robot, notebook, brain. lamp: green, red or off (lighthouse only)
  function face(who, lamp) {
    return get('face_' + who, who === 'lighthouse' ? { swap: { L: LAMPS[lamp] || LAMPS.off } } : {});
  }

  // a k times larger copy for HTML; pixels stay sharp (no smoothing, whole-number scale)
  function big(src, k) {
    var c = canvas(src.width * k, src.height * k), ctx = c.getContext('2d');
    ctx.imageSmoothingEnabled = false;
    ctx.drawImage(src, 0, 0, c.width, c.height);
    c.style.width = c.width + 'px';
    c.style.height = c.height + 'px';
    return c;
  }

  // the picture behind the title cards: night sky, sea, Argo the lighthouse on a rock, three of our ships and the
  // compass. Drawn from the sprites above at whole-number sizes. Stars and waves come from a fixed seed.
  function scene(gw, gh) {
    var c = canvas(gw, gh), g = c.getContext('2d'), sea = Math.round(gh * 0.68), seed = 7;
    function rnd(n) { seed = (seed * 1103515245 + 12345) & 0x7fffffff; return seed % n; }
    function box(v, x, y, w, h) { g.fillStyle = color(v); g.fillRect(x, y, w, h); }
    function put(spr, x, y, k) { g.imageSmoothingEnabled = false; g.drawImage(spr, Math.round(x), Math.round(y), spr.width * k, spr.height * k); }
    box('--deep', 0, 0, gw, gh);
    for (var i = 0; i < 70; i++) box(i % 6 ? '--sea-light' : '--foam', rnd(gw), rnd(sea - 10), 1, 1);   // stars
    box('--sea', 0, sea, gw, gh - sea);
    box('--sea-light', 0, sea, gw, 1);
    for (var y = sea + 7; y < gh - 2; y += 9) {   // wave marks, the same shape as on the map
      for (var x = rnd(40); x < gw; x += 30 + rnd(40)) { box('--sea-light', x, y + 1, 1, 1); box('--sea-light', x + 1, y, 2, 1); box('--sea-light', x + 3, y + 1, 1, 1); }
    }
    var lx = Math.round(gw * 0.06);   // the rock, then Argo on it
    box('--land-dark', lx - 10, sea - 4, 92, 12); box('--land', lx - 4, sea - 10, 80, 7); box('--sand', lx, sea - 12, 72, 3);
    put(get('face_lighthouse'), lx, sea - 12 - 72, 3);
    function ship(size, sw, x, y, k) {
      put(get('ship_' + size, { swap: sw }), x, y, k);
      box('--foam', x - 4 * k, y + 7 * k, 3 * k, 1); box('--foam', x - 9 * k, y + 7 * k + 1, 2 * k, 1);   // the wake
    }
    ship('handy', { S: '--orange', F: '--white' }, gw * 0.84, sea + 3, 2);
    ship('ultra', { S: '--orange' }, gw * 0.40, sea + 14, 3);
    ship('supra', { S: '--teal' }, gw * 0.64, sea + 44, 3);
    put(get('face_compass'), gw - 72, 18, 2);
    return c;
  }

  // ---- the sprite sheet (?sheet=1): every sprite and frame, 4 times larger, with its name ----
  function sheet(el) {
    var K = 4;
    function section(title, items) {
      var h = document.createElement('h2'); h.textContent = title; el.appendChild(h);
      var grid = document.createElement('div'); grid.className = 'grid'; el.appendChild(grid);
      items.forEach(function (it) {
        var f = document.createElement('figure');
        f.appendChild(it[1] instanceof HTMLElement && it[1].tagName !== 'CANVAS' ? it[1] : big(it[1], it[2] || K));
        var cap = document.createElement('figcaption'); cap.textContent = it[0]; f.appendChild(cap);
        grid.appendChild(f);
      });
    }
    var problems = check();
    var p = document.createElement('div'); p.className = problems.length ? 'problems' : 'hint';
    p.textContent = problems.length ? 'check: ' + problems.join('; ') : 'check: all ' + Object.keys(GRIDS).length + ' grids well formed';
    el.appendChild(p);

    var ships = [];
    ['handy', 'supra', 'ultra'].forEach(function (size) {
      [['AB', '--orange'], ['LQ', '--teal']].forEach(function (o) {
        [false, true].forEach(function (scr) {
          var sw = { S: o[1], F: scr ? '--white' : '--ink' }, tag = size + ' ' + o[0] + (scr ? ' scrubber' : '');
          ships.push([tag + ' f0', get('ship_' + size, { swap: sw, frame: 0 })]);
          ships.push([tag + ' f1', get('ship_' + size, { swap: sw, frame: 1 })]);
        });
      });
      ships.push([size + ' left', get('ship_' + size, { flip: true, frame: 0 })]);
      ships.push([size + ' busy (dim)', get('ship_' + size, { dim: true, frame: 0 })]);
    });
    section('Ships (frame 0 and 1, owner colour, white funnel top = scrubber)', ships);
    section('Ports', [['port', get('port')], ['dot', get('dot')], ['flag_load', get('flag_load')],
      ['flag_discharge', get('flag_discharge')], ['barrier', get('barrier')]]);
    var marks = [['cursor', get('cursor')], ['cursor left', get('cursor', { flip: true })],
      ['cursor teal', get('cursor', { swap: { C: '--teal' } })], ['cursor orange', get('cursor', { swap: { C: '--orange' } })],
      ['cross', get('cross')]];
    'ABCDEFGHX'.split('').forEach(function (ch) { marks.push(['badge ' + ch, get('badge_' + ch)]); });
    section('Marks', marks);
    section('Icons', [['envelope', get('envelope')], ['newspaper', get('newspaper')], ['memo', get('memo')], ['lock', get('lock')]]);
    var faces = [];
    ['compass', 'lighthouse', 'person', 'calculator', 'robot', 'notebook', 'brain'].forEach(function (who) {
      faces.push([who + ' x4', face(who)]);
    });
    faces.push(['lighthouse green', face('lighthouse', 'green')], ['lighthouse red', face('lighthouse', 'red')]);
    section('Faces (24 x 24)', faces);
    section('Faces at 2x and 3x', ['compass', 'lighthouse', 'person', 'calculator', 'robot', 'notebook', 'brain'].reduce(function (a, who) {
      return a.concat([[who + ' x2', face(who, 'green'), 2], [who + ' x3', face(who, 'green'), 3]]);
    }, []));
    function tag(cls, text) { var s = document.createElement('span'); s.className = cls; s.textContent = text; return s; }
    section('HTML tags and stamps (text, not sprites)', [['EXTRA tag', tag('tag-extra', 'EXTRA')], ['NEW badge', tag('badge-new', 'NEW')],
      ['stamp ok', tag('stamp ok', 'ACCEPTED')], ['stamp changed', tag('stamp changed', 'CHANGED')], ['stamp none', tag('stamp none', 'NO SHIP')]]);
  }

  return { SHIP_W: SHIP_W, check: check, color: color, get: get, ship: ship, face: face, big: big, scene: scene, sheet: sheet };
})();
