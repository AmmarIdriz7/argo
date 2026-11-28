/* app.js: the guided preview "Argo in your mail program".

   One path. At each step one thing pulses, a small coach bubble says what to click, and the page moves on
   only when the person clicks that thing.

   How it works:
     T          all texts of the path. Words in {curly brackets} are filled in from the data, so no number
                and no ship name is typed here.
     STEPS      the path: one entry per step = {id, target (the one thing to click), place (where the coach
                bubble sits next to the target), coach (the key of its text in T.coach)}
     stateAt(n) what the screen shows at step n. It depends only on n, so "#step=7" in the address opens step 7.
     render(s)  draws that state: the whole mail window is built again from the state.

   Data: window.ARGO_OUTLOOK from data.js (made by scripts/build_outlook_demo.py from the run logs).
   Score before feedback: right or wrong for an email is shown only in the phase "sent", after the person's reply.
*/
(function () {
  'use strict';
  var D = window.ARGO_OUTLOOK;

  // ---------------------------------------------------------------- 1. all texts
  var T = {
    mock: 'Preview: how Argo could look in your mail program',
    desk: '{company} cargo desk',
    start: {
      title: 'Argo in your mail program',
      what: 'Argo is an AI assistant for a shipping company. A customer asks by email for a ship. Argo drafts the reply and offers one of our ships. A person checks every draft, and Argo learns from the corrections.',
      how: 'This is a mock-up of a mail program, not a real product. The company, its emails and the person at the desk are simulated. Argo\'s answers, the replies and all numbers come from finished test runs. No model runs on this page.',
      hint: 'Click the thing that pulses to go on.',
      button: 'Start'
    },
    coach: {
      inbox: 'A new email came in. A customer wants cargo moved. Click the email to open it.',
      open: 'Which of our ships should take this cargo? Click here and Argo drafts the reply.',
      draft: 'Argo offers {argoShip}. You are the person at the desk, and you know something Argo does not know. Click "Change the ship".',
      pick: 'Choose the ship you want to offer. Click {rightShip}.',
      reason: 'You also tell Argo why. These are the exact words from the test run. KW is short for {rightShip}. Click "Send".',
      sent: 'Argo wrote your reason into its notebook. This is learning in the context: the text Argo reads with every email. Click the note to go on.',
      later: '{days} days later. The same customer, {customer}, asks for a ship again. Click the new email.',
      open2: 'Will Argo offer the old ship again? Click here and Argo drafts the reply.',
      draft2: '{oldShip} has the best money again, but it is too old for this customer. Argo offers {laterShip}, built {laterBuilt}. Your note was in its notebook. Click "Send".',
      sent2: 'Some things nobody says as a rule. Argo can only learn them from many replies. The week is over: click "Retrain".',
      retrained: 'This is learning in the weights. Did all of this help? Click to see the results.'
    },
    step: 'step {i} of {n}',
    back: 'Back',
    restart: 'Restart',
    folders: ['Inbox', 'Drafts', 'Sent', 'Archive', 'Deleted Items', 'Junk Email'],
    toolbar: ['Delete', 'Archive', 'Move', 'Flag', 'Mark Unread', 'Sync'],
    newMail: 'New Mail',
    search: 'Search',
    today: 'Today',
    earlier: 'Earlier',
    replied: 'replied',
    empty: 'Select an email to read it.',
    to: 'To:',
    strip: {
      name: 'Argo',
      ask: 'I can draft the reply for you.',
      done: 'Here is my draft. Send it, or change the ship.',
      pick: 'Choose a ship in the table.',
      sent: 'The reply is sent.',
      button: 'Draft a reply with Argo'
    },
    compose: {
      head: 'Reply to {address}',
      draft: 'DRAFT',
      sent: 'SENT',
      letter: 'Dear {first}, we can offer our ship {ship} for this cargo.',
      shipWords: '{name} (built {built})',
      template: 'The ship is Argo\'s real answer from the test run. The letter around it is a fixed text of ours.',
      tableTitle: 'The ships Argo saw for this cargo',
      tableHint: 'best money first',
      cols: ['ship', 'built', 'free at', 'empty trip', 'money'],
      legend: 'free at: where and when the ship has no cargo. empty trip: sea miles to the loading port, without cargo. money: what this trip earns after the cost of the ship, in USD. Higher is better.',
      now: 'now',
      argoPick: 'Argo\'s draft',
      yourPick: 'your choice',
      send: 'Send',
      change: 'Change the ship',
      reasonLabel: 'Your note for Argo: why this ship?',
      inNotebook: 'In Argo\'s notebook when it drafted:',
      quote: '{first} wrote:'
    },
    verdict: {
      wrong: 'Sent with {rightShip}. Argo\'s draft, {argoShip}, was not the right ship.',
      right: 'Sent as it is. Argo\'s draft, {laterShip}, was the right ship.',
      personSaid: 'The person replied:',
      without: 'Two other versions had no notebook: a trained model, and a calculator that always takes the ship with the best money. Both offered {oldShip} again.',
      rare: 'The notebook does not always work: on the emails where this rule decides, this version was right on {ruleScore}.'
    },
    notebook: {
      title: 'Argo\'s notebook',
      count: '{n} notes',
      hint: 'Argo reads these notes with every email.',
      fresh: 'NEW',
      from: 'from your correction on {day}',
      older: '{n} older note is not shown here.',
      more: '{n} more notes say the same rule. They come from later corrections for this customer ({days}).',
      honest: 'The run log does not say which note the model used. It only says the notes were there.'
    },
    retrain: {
      kicker: 'End of week {week}',
      title: 'Retraining',
      text: 'Every week the small model is trained again on the person\'s replies. Training changes its weights: the numbers inside the model.',
      week: 'This is another test run: a model without a notebook. Its week {week}: {replies} replies from the person, {corrected} of them corrections.',
      button: 'Retrain',
      running: 'Training on the replies of the week ...',
      done: 'Done. Trained again.',
      replay: 'A replay. Nothing trains in your browser.',
      results: 'See the results'
    },
    end: {
      title: 'What the test runs showed',
      intro: 'Right answers on the {n} test emails of {weeks} weeks. Right means: the ship Argo offered was the ship the person wanted.',
      rows: [
        ['base', 'The small model, not trained'],
        ['once', 'The model, trained once on old emails'],
        ['reads', 'The trained model that reads its notebook'],
        ['replay', 'The model, trained again every week'],
        ['both', 'Notebook and weekly training together'],
        ['calc', 'Calculator: always the ship with the best money']
      ],
      bar: 'the bar to beat',
      score: '{right} of {n} emails ({pct}%)',
      few: 'too few to trust',
      notes: [
        'Training helps a lot: from {baseRight} to {onceRight} right answers of {n}. The difference is far bigger than chance.',
        'The versions on this page do not beat the calculator yet.',
        'The notebook is not reliable yet. Some emails needed the age rule of this customer. There the model with the notebook was right on {ruleScore}.',
        'One made-up company. A small model ({model}) on a laptop.'
      ],
      again: 'Play again',
      full: 'The full demo (map)',
      fullUrl: 'https://argo-harbor.vercel.app',
      foot: 'A course project at UC Berkeley. Every answer you saw comes from a test run on a simulated company.'
    }
  };

  // ---------------------------------------------------------------- 2. the path
  var STEPS = [
    { id: 'start', target: '#start' },
    { id: 'inbox', target: '.row.new', place: 'right', coach: 'inbox' },
    { id: 'open', target: '#argo-go', place: 'bottom', coach: 'open' },
    { id: 'draft', target: '#change', place: 'bottom', coach: 'draft' },
    { id: 'pick', target: '.ship.want', place: 'bottom', coach: 'pick' },
    { id: 'reason', target: '#send', place: 'left', coach: 'reason' },
    { id: 'sent', target: '#note-new', place: 'bottom', coach: 'sent' },
    { id: 'later', target: '.row.new', place: 'right', coach: 'later' },
    { id: 'open2', target: '#argo-go', place: 'bottom', coach: 'open2' },
    { id: 'draft2', target: '#send', place: 'left', coach: 'draft2' },
    { id: 'sent2', target: '#retrain', place: 'left', coach: 'sent2' },
    { id: 'retrained', target: '#results', place: 'left', coach: 'retrained' },
    { id: 'end', target: '#again' }
  ];
  var LAST = STEPS.length - 1;

  /* What the screen shows at step n. Same n, same state.
     scene: which of the two emails ('first' or 'later').  open: the email is open in the reading pane.
     phase: none (only the email) > draft (Argo's draft) > pick (the person chooses a ship) >
            reason (the person's ship and words are in the draft) > sent (the reply is out: the verdict shows).
     side:  the column at the right. note: 'new' or 'old'; rule: the later day, with the later notes of the same rule;
            retrain: 'ask' or 'done'.
     card:  'start' or 'end', a card over the dimmed window. */
  function stateAt(n) {
    if (!(n >= 0 && n <= LAST)) throw new Error('no step ' + n);
    var id = STEPS[n].id, s = { n: n, id: id, scene: n >= 7 ? 'later' : 'first', open: false, phase: 'none', side: null, card: null };
    if (id === 'start' || id === 'end') s.card = id;
    if (n >= 2 && n <= 6) s.open = true;
    if (n >= 8) s.open = true;
    if (id === 'draft' || id === 'draft2') s.phase = 'draft';
    if (id === 'pick') s.phase = 'pick';
    if (id === 'reason') s.phase = 'reason';
    if (id === 'sent' || n >= 10) s.phase = 'sent';
    if (n >= 6) s.side = { note: id === 'sent' ? 'new' : 'old', rule: n >= 7, retrain: n >= 11 ? 'done' : n === 10 ? 'ask' : null };
    return s;
  }

  // ---------------------------------------------------------------- 3. small helpers
  var MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  var DAYS = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'];
  var LONG = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];

  function esc(x) { return String(x).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;'); }
  function fill(text, vars) { return text.replace(/\{(\w+)\}/g, function (m, k) { if (!(k in vars)) throw new Error('no value for {' + k + '}'); return vars[k]; }); }
  function num(x) { return Math.round(x).toLocaleString('en-US'); }
  function day(t) { var d = new Date(t); return d.getUTCDate() + ' ' + MONTHS[d.getUTCMonth()]; }
  function clock(t) { return t.slice(11, 16); }
  function longDay(t) { var d = new Date(t); return DAYS[d.getUTCDay()] + ', ' + d.getUTCDate() + ' ' + LONG[d.getUTCMonth()] + ' ' + d.getUTCFullYear(); }
  function firstName(address) { var a = address.split('@')[0]; return a.charAt(0).toUpperCase() + a.slice(1); }
  function ship(id) { return D.vessels[id]; }
  function shipWords(id) { return fill(T.compose.shipWords, ship(id)); }
  // a score is always shown with its n. Fewer than 20 emails: marked too few to trust.
  function rightOf(sc) {
    return fill(T.end.score, { right: sc.right, n: sc.n, pct: (100 * sc.right / sc.n).toFixed(1) }) + (sc.n < 20 ? ' (' + T.end.few + ')' : '');
  }

  // the values that the texts in T may use
  var V = {
    company: D.company,
    argoShip: ship(D.first.answer).name,
    rightShip: ship(D.first.reply.final).name,
    laterShip: ship(D.later.answer).name,
    laterBuilt: ship(D.later.answer).built,
    oldShip: ship(D.later.without_notebook[D.pick.no_notebook[0]]).name,
    days: D.days_later,
    customer: D.later.request.customer,
    week: D.week.week, replies: D.week.replies, corrected: D.week.corrected,
    n: D.meta.n, weeks: D.meta.stream.weeks, model: D.meta.model,
    baseRight: D.scores.base.right, onceRight: D.scores.once.right,
    ruleScore: rightOf(D.rule_group)
  };

  var ICONS = {
    mail: '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="M3 7l9 6 9-6"/>',
    calendar: '<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M3 10h18M8 3v4M16 3v4"/>',
    people: '<circle cx="9" cy="8" r="3.2"/><path d="M3 20c0-3.3 2.7-6 6-6s6 2.7 6 6M16 5.2a3.2 3.2 0 010 5.6M18 14.5c1.8.9 3 2.9 3 5.5"/>',
    trash: '<path d="M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13"/>',
    archive: '<rect x="3" y="4" width="18" height="5" rx="1"/><path d="M5 9v10h14V9M10 13h4"/>',
    folder: '<path d="M3 7a2 2 0 012-2h4l2 2h8a2 2 0 012 2v8a2 2 0 01-2 2H5a2 2 0 01-2-2z"/>',
    flag: '<path d="M5 21V4M5 4h12l-2 4 2 4H5"/>',
    sync: '<path d="M20 12a8 8 0 01-14 5M4 12a8 8 0 0114-5M18 3v4h-4M6 21v-4h4"/>',
    search: '<circle cx="11" cy="11" r="6"/><path d="M16 16l4 4"/>',
    compose: '<path d="M12 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-6"/><path d="M18 3l3 3-9 9H9v-3z"/>',
    reply: '<path d="M10 8l-5 4 5 4M5 12h9a5 5 0 015 5v1"/>',
    forward: '<path d="M14 8l5 4-5 4M19 12h-9a5 5 0 00-5 5v1"/>',
    inbox: '<path d="M3 13l3-8h12l3 8v6H3z"/><path d="M3 13h5l1 3h6l1-3h5"/>',
    send: '<path d="M21 3L10 14M21 3l-7 18-4-7-7-4z"/>',
    doc: '<path d="M6 3h8l4 4v14H6z"/><path d="M14 3v4h4"/>',
    junk: '<circle cx="12" cy="12" r="9"/><path d="M6 6l12 12"/>',
    unread: '<rect x="3" y="6" width="18" height="13" rx="2"/><path d="M3 8l9 6 9-6"/><circle cx="19" cy="6" r="2.5"/>',
    argo: '<path d="M12 3v13M12 4l6 10h-6M12 7l-5 7h5M4 17h16l-2.5 4h-11z"/>',
    book: '<path d="M5 4h12a2 2 0 012 2v14H7a2 2 0 01-2-2z"/><path d="M5 18a2 2 0 012-2h12M9 8h6"/>',
    menu: '<path d="M4 7h16M4 12h16M4 17h16"/>',
    more: '<circle cx="6" cy="12" r="1"/><circle cx="12" cy="12" r="1"/><circle cx="18" cy="12" r="1"/>',
    panel: '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="M15 5v14"/>',
    chevron: '<path d="M8 10l4 4 4-4"/>',
    check: '<path d="M5 12l5 5 9-10"/>',
    plus: '<path d="M12 5v14M5 12h14"/>'
  };
  var FOLDER_ICONS = ['inbox', 'doc', 'send', 'archive', 'trash', 'junk'];
  var TOOL_ICONS = ['trash', 'archive', 'folder', 'flag', 'unread', 'sync'];
  function ico(name, cls) { return '<svg class="ico ' + (cls || '') + '" viewBox="0 0 24 24" aria-hidden="true">' + ICONS[name] + '</svg>'; }

  var AVATAR = ['#5b2d9e', '#c83c3c', '#3a6ea5', '#9a6b1f', '#2f7d5b', '#8e6bc9', '#6e6e73'];
  function avatar(address, cls) {
    var sum = 0, i;
    for (i = 0; i < address.length; i++) sum += address.charCodeAt(i);
    return '<span class="avatar ' + (cls || '') + '" style="background:' + AVATAR[sum % AVATAR.length] + '">' + esc(address.charAt(0).toUpperCase()) + '</span>';
  }

  // ---------------------------------------------------------------- 4. drawing: state -> HTML
  function chrome(s) {
    var sc = D[s.scene], tools = '', i;
    for (i = 0; i < T.toolbar.length; i++) tools += '<span class="tool">' + ico(TOOL_ICONS[i]) + esc(T.toolbar[i]) + '</span>';
    return '<div class="titlebar">' +
        '<span class="lights"><i></i><i></i><i></i></span>' +
        '<span class="search">' + ico('search') + esc(T.search) + '</span>' +
        '<span class="mock">' + esc(T.mock) + '</span>' +
      '</div>' +
      '<div class="toolbar">' +
        '<span class="tool menu">' + ico('menu') + '</span>' +
        '<span class="newmail">' + ico('compose') + esc(T.newMail) + '</span>' +
        '<span class="tools">' + tools + '<span class="tool">' + ico('more') + '</span></span>' +
        '<span class="datechip" id="date">' + ico('calendar') + esc(longDay(sc.request.t)) + '</span>' +
        '<span class="tool round">' + ico('argo') + '</span><span class="tool">' + ico('panel') + '</span>' +
      '</div>';
  }

  function rail() {
    var names = ['mail', 'calendar', 'argo', 'people', 'more'], html = '<span class="railbtn plus">' + ico('plus') + '</span>', i;
    for (i = 0; i < names.length; i++) html += '<span class="railbtn' + (i === 0 ? ' on' : '') + '">' + ico(names[i]) + '</span>';
    return '<div class="rail">' + html + '</div>';
  }

  function folders(s) {
    var unread = !s.open && !s.card ? 1 : 0, html = '<div class="account">' + ico('chevron') + esc(fill(T.desk, V)) + '</div>', i;
    for (i = 0; i < T.folders.length; i++) {
      html += '<div class="folder' + (i === 0 ? ' on' : '') + '">' + ico(FOLDER_ICONS[i]) + '<span>' + esc(T.folders[i]) + '</span>' +
        (i === 0 && unread ? '<b>' + unread + '</b>' : '') + '</div>';
    }
    return '<div class="folders">' + html + '</div>';
  }

  // the message list: the email of the scene on top, the emails that came before it below. Never a right or wrong mark.
  function list(s) {
    var sc = D[s.scene], r = sc.request, today = r.t.slice(0, 10), html = '', group = null;
    function row(m, isNew) {
      var g = m.t.slice(0, 10) === today ? T.today : T.earlier, out = '';
      if (g !== group) { group = g; out += '<div class="group">' + ico('chevron') + esc(g) + '</div>'; }
      var cls = 'row' + (isNew ? ' new' : '') + (isNew && s.open ? ' sel' : '') + (isNew && !s.open ? ' unread' : '');
      var replied = isNew && s.phase === 'sent' ? '<span class="replied">' + ico('reply') + esc(T.replied) + '</span>' : '';
      return out + '<div class="' + cls + '">' + (isNew && !s.open ? '<span class="dot"></span>' : '') + avatar(m.sender) +
        '<div class="rowtext"><div class="l1"><span class="who">' + esc(firstName(m.sender)) + '</span>' + replied + '</div>' +
        '<div class="l2"><span class="subj">' + esc(m.subject) + '</span><span class="when">' + esc(g === T.today ? clock(m.t) : day(m.t)) + '</span></div>' +
        '<div class="l3">' + esc(m.preview) + '</div></div></div>';
    }
    if (!s.card || s.id === 'end') html += row({ sender: r.sender, subject: r.subject, t: r.t, preview: r.body.replace(/\s+/g, ' ').slice(0, 90) }, true);
    sc.before.forEach(function (m) { html += row(m, false); });
    return '<div class="list"><div class="listhead"><b>' + esc(T.folders[0]) + '</b><span>' + esc(day(r.t)) + '</span></div>' + html + '</div>';
  }

  // the ship table of the email, as Argo saw it. Marks: Argo's draft, and (after the person chose) the person's ship.
  function shipTable(s, sc) {
    var r = sc.request, final = sc.reply.final, changed = final !== sc.answer, html = '';
    var showFinal = changed && (s.phase === 'reason' || s.phase === 'sent');
    r.table.forEach(function (x) {
      var id = x[1], v = ship(id), cls = 'ship', tag = '';
      if (id === sc.answer) { cls += ' argo'; tag = '<em class="tag">' + esc(T.compose.argoPick) + '</em>'; }
      if (id === final && changed && s.phase === 'pick') cls += ' want';
      if (id === final && showFinal) { cls += ' yours'; tag = '<em class="tag you">' + esc(T.compose.yourPick) + '</em>'; }
      if (id === sc.answer && showFinal) cls += ' struck';
      var free = D.ports[x[2]] + ' ' + (new Date(x[3]) <= new Date(r.t) ? T.compose.now : day(x[3]));
      html += '<div class="' + cls + '" data-ship="' + esc(id) + '"><span class="c0"><b>' + esc(v.name) + '</b>' + tag + '</span><span>' + v.built +
        '</span><span>' + esc(free) + '</span><span class="r">' + num(x[4]) + ' nm</span><span class="r">' + num(x[7]) + '</span></div>';
    });
    var head = '';
    T.compose.cols.forEach(function (c, i) { head += '<span class="' + (i === 0 ? 'c0' : i > 2 ? 'r' : '') + '">' + esc(c) + '</span>'; });
    return '<div class="ships' + (s.phase === 'pick' ? ' choose' : '') + '"><div class="shiptitle"><b>' + esc(T.compose.tableTitle) + '</b><span>' +
      esc(T.compose.tableHint) + '</span></div><div class="ship head">' + head + '</div>' + html + (s.phase === 'sent' ? '' : '<p class="legend">' + esc(T.compose.legend) + '</p>') + '</div>';
  }

  function compose(s, sc) {
    var r = sc.request, final = sc.reply.final, changed = final !== sc.answer, sent = s.phase === 'sent';
    var showFinal = changed && (s.phase === 'reason' || sent);
    var words = showFinal ? '<s>' + esc(shipWords(sc.answer)) + '</s> <b>' + esc(shipWords(final)) + '</b>' : '<b>' + esc(shipWords(sc.answer)) + '</b>';
    var letter = esc(fill(T.compose.letter, { first: firstName(r.sender), ship: '{ship}' })).replace('{ship}', words);
    var html = '<div class="compose' + (sent ? ' issent' : '') + '">' +
      '<div class="chead"><span>' + esc(fill(T.compose.head, { address: r.sender })) + '</span><em class="state">' + esc(sent ? T.compose.sent : T.compose.draft) + '</em></div>' +
      '<p class="letter">' + letter + '</p>' + (s.id === 'draft' ? '<p class="template">' + esc(T.compose.template) + '</p>' : '');
    if (showFinal) html += '<div class="reason"><label>' + esc(T.compose.reasonLabel) + '</label><div class="field" id="reason">' + esc(sc.reply.msg) + '</div></div>';
    if (s.scene === 'later' && !sent) html += '<p class="innote">' + ico('book') + '<span><b>' + esc(T.compose.inNotebook) + '</b> ' + esc(D.note.text) + '</span></p>';
    html += shipTable(s, sc);
    if (!sent) {
      // only the button that is the step's target is alive. "Change the ship" shows only while the first draft is open.
      var canSend = s.id === 'reason' || s.id === 'draft2', canChange = s.id === 'draft';
      html += '<div class="cbuttons"><button class="btn' + (canSend ? ' main' : '') + '" id="send"' + (canSend ? '' : ' disabled') + '>' + ico('send') + esc(T.compose.send) + '</button>' +
        (s.scene === 'first' && s.phase !== 'reason' ? '<button class="btn" id="change"' + (canChange ? '' : ' disabled') + '>' + esc(T.compose.change) + '</button>' : '') + '</div>';
    }
    return html + '</div>';
  }

  // shown only after the person's reply (phase "sent")
  function verdict(s, sc) {
    var ok = sc.reply.ok, html = '<div class="verdict ' + (ok ? 'ok' : 'no') + '"><b>' + esc(fill(ok ? T.verdict.right : T.verdict.wrong, V)) + '</b>';
    if (ok) html += '<span>' + esc(T.verdict.personSaid) + ' "' + esc(sc.reply.msg) + '"</span>';
    if (s.scene === 'later') html += '<span class="quiet">' + esc(fill(T.verdict.without, V)) + '</span><span>' + esc(fill(T.verdict.rare, V)) + '</span>';
    return html + '</div>';
  }

  function reading(s) {
    var sc = D[s.scene], r = sc.request;
    if (!s.open) return '<div class="pane"><div class="nomail">' + ico('mail') + '<p>' + esc(T.empty) + '</p></div></div>';
    var line = s.phase === 'none' ? T.strip.ask : s.phase === 'pick' ? T.strip.pick : s.phase === 'sent' ? T.strip.sent : T.strip.done;
    var html = '<div class="strip"><span class="argoicon">' + ico('argo') + '</span><b>' + esc(T.strip.name) + '</b><span class="says">' + esc(line) + '</span>' +
      (s.phase === 'none' ? '<button class="btn link" id="argo-go">' + esc(T.strip.button) + '</button>' : '') + '</div>';
    html += '<div class="message"><div class="subject"><b>' + esc(r.subject) + '</b><span class="acts">' + ico('reply') + ico('forward') + '</span></div>' +
      '<div class="from">' + avatar(r.sender, 'big') + '<div><div class="name">' + esc(firstName(r.sender)) + ' <span>&lt;' + esc(r.sender) + '&gt;</span></div>' +
      '<div class="toline"><b>' + esc(T.to) + '</b> ' + esc(fill(T.desk, V)) + '</div></div><span class="date">' + esc(longDay(r.t) + ' at ' + clock(r.t)) + '</span></div>';
    if (s.phase === 'none') html += '<pre class="body">' + esc(r.body) + '</pre>';
    else {
      if (s.phase === 'sent') html += verdict(s, sc);
      html += compose(s, sc);
      if (r.table.length <= 4)   // a long ship table leaves no room for the email under the draft
        html += '<div class="quote"><b>' + esc(fill(T.compose.quote, { first: firstName(r.sender) })) + '</b><pre class="body">' + esc(r.body) + '</pre></div>';
    }
    return '<div class="pane">' + html + '</div></div>';
  }

  function side(s) {
    if (!s.side) return '';
    var fresh = s.side.note === 'new', n = s.side.rule ? D.later.notes : D.first.notes, html;
    html = '<div class="card notebook"><div class="cardhead">' + ico('book') + '<b>' + esc(T.notebook.title) + '</b><span>' + esc(fill(T.notebook.count, { n: n })) + '</span></div>' +
      '<p class="hint">' + esc(T.notebook.hint) + (!s.side.rule && n > 1 ? ' ' + esc(fill(T.notebook.older, { n: n - 1 })) : '') + '</p>' +
      '<div class="note' + (fresh ? ' fresh' : '') + '" id="' + (fresh ? 'note-new' : 'note') + '">' +
      '<div class="notemeta">' + esc(fill(T.notebook.from, { day: day(D.note.created) })) + (fresh ? '<em>' + esc(T.notebook.fresh) + '</em>' : '') + '</div>' +
      '<p>' + esc(D.note.text) + '</p></div>';
    if (s.side.rule) {
      var days = [];
      D.same_rule.slice(1).forEach(function (e) { if (days.indexOf(day(e.created)) < 0) days.push(day(e.created)); });
      html += '<p class="hint">' + esc(fill(T.notebook.more, { n: D.same_rule.length - 1, days: days.join(', ') })) + '</p>' +
        (s.side.retrain ? '' : '<p class="hint">' + esc(T.notebook.honest) + '</p>');
    }
    html += '</div>';
    if (s.side.retrain) {
      var done = s.side.retrain === 'done';
      html += '<div class="card retrain' + (done ? ' done' : '') + '"><div class="kicker">' + esc(fill(T.retrain.kicker, V)) + '</div>' +
        '<div class="cardhead"><b>' + esc(T.retrain.title) + '</b></div><p>' + esc(T.retrain.text) + '</p><p class="hint">' + esc(fill(T.retrain.week, V)) + '</p>';
      if (done) html += '<div class="progress"><i></i></div><p class="running">' + esc(T.retrain.running) + '</p>' +
        '<p class="donetext">' + ico('check') + esc(T.retrain.done) + '</p><button class="btn main" id="results">' + esc(T.retrain.results) + '</button>';
      else html += '<button class="btn main" id="retrain">' + esc(T.retrain.button) + '</button>';
      html += '<p class="hint">' + esc(T.retrain.replay) + '</p></div>';
    }
    return '<div class="side">' + html + '</div>';
  }

  function startCard() {
    return '<div class="veil"><div class="bigcard start"><span class="argoicon big">' + ico('argo') + '</span><h1>' + esc(T.start.title) + '</h1>' +
      '<p>' + esc(T.start.what) + '</p><p class="soft">' + esc(T.start.how) + '</p>' +
      '<button class="btn main large" id="start">' + esc(T.start.button) + '</button><p class="hint">' + esc(T.start.hint) + '</p></div></div>';
  }

  function endCard() {
    var rows = '', notes = '';
    T.end.rows.forEach(function (x) {
      var sc = D.scores[x[0]], bar = x[0] === 'calc';
      rows += '<div class="score' + (bar ? ' bar' : '') + '"><span class="label">' + esc(x[1]) + (bar ? ' <em>' + esc(T.end.bar) + '</em>' : '') + '</span>' +
        '<span class="track"><i style="width:' + (100 * sc.right / sc.n).toFixed(1) + '%"></i></span><span class="value">' + esc(rightOf(sc)) + '</span></div>';
    });
    T.end.notes.forEach(function (x) { notes += '<li>' + esc(fill(x, V)) + '</li>'; });
    return '<div class="veil"><div class="bigcard end"><h1>' + esc(T.end.title) + '</h1><p class="soft">' + esc(fill(T.end.intro, V)) + '</p>' +
      '<div class="scores">' + rows + '</div><ul>' + notes + '</ul>' +
      '<div class="endbuttons"><button class="btn main large" id="again">' + esc(T.end.again) + '</button>' +
      '<a class="btn large" href="' + esc(T.end.fullUrl) + '">' + esc(T.end.full) + '</a></div><p class="hint">' + esc(T.end.foot) + '</p></div></div>';
  }

  function html(s) {
    return '<div class="window' + (s.side ? ' hasside' : '') + '">' + chrome(s) +
      '<div class="cols">' + rail() + folders(s) + list(s) + reading(s) + side(s) + '</div></div>' +
      (s.card === 'start' ? startCard() : s.card === 'end' ? endCard() : '') +
      '<div class="corner"><button id="back">' + esc(T.back) + '</button><button id="restart">' + esc(T.restart) + '</button></div>' +
      '<div class="coach" id="coach"><i class="arrow"></i><p></p><span class="count"></span></div>';
  }

  if (typeof document === 'undefined') {   // loaded by a test in node: no screen
    module.exports = { T: T, STEPS: STEPS, stateAt: stateAt, html: html, fill: fill, V: V, rightOf: rightOf };
    return;
  }

  // ---------------------------------------------------------------- 5. the screen: pulse, coach, clicks
  var W = 1280, H = 720;   // the stage is drawn at this size and scaled to the browser window
  var stage = document.getElementById('stage'), at = 0, scale = 1, timers = [];
  var calm = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  function later(fn, ms) { timers.push(setTimeout(fn, ms)); }
  function stopTimers() { timers.forEach(clearTimeout); timers = []; }

  function fit() {
    scale = Math.min(window.innerWidth / W, window.innerHeight / H, 1.6);
    stage.style.transform = 'translate(' + Math.max(0, (window.innerWidth - W * scale) / 2) + 'px,' + Math.max(0, (window.innerHeight - H * scale) / 2) + 'px) scale(' + scale + ')';
  }

  // where an element is on the stage, in stage pixels
  function box(el) {
    var a = el.getBoundingClientRect(), b = stage.getBoundingClientRect();
    return { x: (a.left - b.left) / scale, y: (a.top - b.top) / scale, w: a.width / scale, h: a.height / scale };
  }

  function placeCoach(step, target) {
    var c = document.getElementById('coach'), arrow = c.querySelector('.arrow');
    if (!step.coach) { c.style.display = 'none'; return; }
    c.querySelector('p').textContent = fill(T.coach[step.coach], V);
    c.querySelector('.count').textContent = fill(T.step, { i: at, n: LAST - 1 });
    c.className = 'coach ' + step.place;
    var t = box(target), w = c.offsetWidth, h = c.offsetHeight, gap = 18, x, y;
    if (step.place === 'right') { x = t.x + t.w + gap; y = t.y + t.h / 2 - h / 2; }
    else if (step.place === 'left') { x = t.x - w - gap; y = t.y + t.h / 2 - h / 2; }
    else if (step.place === 'top') { x = t.x + t.w / 2 - w / 2; y = t.y - h - gap; }
    else { x = t.x + t.w / 2 - w / 2; y = t.y + t.h + gap; }
    x = Math.max(10, Math.min(W - w - 10, x));
    y = Math.max(10, Math.min(H - h - 20, y));   // stays inside the mail window
    c.style.left = x + 'px';
    c.style.top = y + 'px';
    if (step.place === 'left' || step.place === 'right') { arrow.style.top = Math.max(12, Math.min(h - 24, t.y + t.h / 2 - y - 6)) + 'px'; arrow.style.left = ''; }
    else { arrow.style.left = Math.max(12, Math.min(w - 24, t.x + t.w / 2 - x - 6)) + 'px'; arrow.style.top = ''; }
  }

  // the person's words appear letter by letter
  function typeReason() {
    var el = document.getElementById('reason'), text = el.textContent, i = 0;
    el.style.minHeight = el.offsetHeight + 'px';   // the field keeps its size, so the button below does not move
    el.textContent = '';
    el.classList.add('typing');
    (function tick() {
      el.textContent = text.slice(0, i);
      if (i++ < text.length) later(tick, 22); else { el.classList.remove('typing'); el.removeAttribute('style'); }
    })();
  }

  function render(s, animate) {
    stopTimers();
    animate = animate && !calm;
    stage.innerHTML = html(s);
    stage.className = 'step-' + s.id;
    var step = STEPS[s.n], target = stage.querySelector(step.target);
    if (!target) throw new Error('step ' + s.n + ': nothing to click (' + step.target + ')');
    target.classList.add('pulse');
    if (target.tagName !== 'BUTTON') { target.tabIndex = 0; target.setAttribute('role', 'button'); }   // the keyboard can reach it
    document.getElementById('back').disabled = s.n === 0;
    placeCoach(step, target);   // measured before the entry motion starts, so the bubble sits where the target comes to rest
    if (animate) stage.classList.add('animate');
    if (animate && s.id === 'reason') typeReason();
    if (animate && s.id === 'retrained') {   // the progress bar runs first, then the way forward shows
      var card = stage.querySelector('.retrain'), coach = document.getElementById('coach');
      card.classList.add('running');
      coach.style.visibility = 'hidden';
      later(function () { card.classList.remove('running'); coach.style.visibility = ''; placeCoach(step, target); }, 2400);
    }
  }

  function go(n, animate) {
    at = Math.max(0, Math.min(LAST, n));
    if (location.hash !== '#step=' + at) history.replaceState(null, '', '#step=' + at);
    render(stateAt(at), animate);
  }
  function next() { go(at === LAST ? 0 : at + 1, true); }

  function nudge() {   // a click somewhere else: the coach shakes once and the ring flashes
    var c = document.getElementById('coach'), t = stage.querySelector('.pulse');
    [c, t].forEach(function (el) { if (!el) return; el.classList.remove('nudge'); void el.offsetWidth; el.classList.add('nudge'); });
  }

  stage.addEventListener('click', function (e) {
    var el = e.target;
    if (el.closest('#back')) return go(at - 1, false);
    if (el.closest('#restart')) return go(0, false);
    if (el.closest('a')) return;
    if (el.closest('.pulse')) return next();
    nudge();
  });
  // keyboard: Enter works only on the thing that has the focus. Buttons do this alone; a row, ship or note needs this.
  stage.addEventListener('keydown', function (e) {
    if (e.key === 'Enter' && e.target.tagName !== 'BUTTON' && e.target.classList.contains('pulse')) next();
  });
  function fromHash() { var m = /step=(\d+)/.exec(location.hash); return m ? +m[1] : 0; }
  window.addEventListener('hashchange', function () { if (fromHash() !== at) go(fromHash(), false); });
  window.addEventListener('resize', function () { fit(); render(stateAt(at), false); });

  /* "?check=1": the page draws every step and looks for things that are broken. The result is written as JSON
     into <pre id="selfcheck"> (tests/test_demo_outlook.py reads it with headless Chrome). */
  function selfCheck() {
    var problems = [], spots = [], n;
    function cut(a, b) { return a.x < b.x + b.w && b.x < a.x + a.w && a.y < b.y + b.h && b.y < a.y + a.h; }
    for (n = 0; n <= LAST; n++) {
      at = n;
      render(stateAt(n), false);
      var win = box(stage.querySelector('.window')), targets = stage.querySelectorAll('.pulse'), coach = document.getElementById('coach');
      spots[n] = coach.style.left + ' ' + coach.style.top;
      if (targets.length !== 1) { problems.push('step ' + n + ': ' + targets.length + ' things pulse'); continue; }
      if (!stateAt(n).card) stage.querySelectorAll('button:not([disabled]):not(.pulse):not(#back):not(#restart)').forEach(function (b) { problems.push('step ' + n + ': the button #' + b.id + ' is alive but is not the target'); });
      var t = box(targets[0]);
      if (!t.w || !t.h || t.x < 0 || t.y < 0 || t.x + t.w > W || t.y + t.h > H) problems.push('step ' + n + ': the target is not on the screen');
      if (coach.style.display !== 'none' && cut(box(coach), t)) problems.push('step ' + n + ': the coach bubble covers its target');
      stage.querySelectorAll('.message, .list, .card, .bigcard, .compose, .verdict').forEach(function (el) {
        var b = box(el);
        if (b.y + b.h > win.y + win.h - 7 || b.x + b.w > win.x + win.w) problems.push('step ' + n + ': .' + el.className.split(' ')[0] + ' leaves the window');
      });
      var msg = stage.querySelector('.message');
      if (msg && !stage.querySelector('.quote') && msg.scrollHeight > msg.clientHeight + 1) problems.push('step ' + n + ': the email card is too full');
      if (stateAt(n).phase !== 'sent' && stage.querySelector('.verdict')) problems.push('step ' + n + ': right or wrong shows before the reply');
      if (document.documentElement.scrollWidth > window.innerWidth || document.documentElement.scrollHeight > window.innerHeight) problems.push('step ' + n + ': the page scrolls');
    }
    // the clicks: a click on the thing that pulses moves one step on, a click somewhere else does not
    go(0, false);
    for (n = 0; n < LAST; n++) {
      stage.querySelector('.titlebar').click();
      if (at !== n) problems.push('step ' + n + ': a click somewhere else moved the path');
      stage.querySelector('.pulse').click();
      if (at !== n + 1) problems.push('step ' + n + ': a click on the target did not move on');
      var c = document.getElementById('coach');   // after a click (with motion) the bubble is where "#step=n" puts it
      if (c.style.visibility !== 'hidden' && c.style.left + ' ' + c.style.top !== spots[n + 1]) problems.push('step ' + (n + 1) + ': after a click the coach bubble is in another place');
    }
    stopTimers();
    var pre = document.createElement('pre');
    pre.id = 'selfcheck';
    pre.textContent = JSON.stringify({ ok: problems.length === 0, steps: LAST + 1, problems: problems });
    document.body.appendChild(pre);
  }

  fit();
  if (/check=1/.test(location.search)) selfCheck();
  else go(fromHash(), false);
})();
