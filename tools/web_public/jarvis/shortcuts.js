/* SIRI AS THE DOOR (jarvis/shortcuts.html). One shortcut for anything ("Hey Siri, JARVIS") in three pictures; what only Shortcuts can do (apps60/recipes.js), one picture each;
 * what an iPhone page cannot do; folded below: lights and music (anywhere-house.js), twelve ready sentences, Siri without a page.
 * Addresses used: shortcuts://create-shortcut and shortcuts://run-shortcut?name=...&input=text&text=... (Apple's Shortcuts guide), and this site's own pages.
 * Siri opens the page in Safari, whose storage is not the installed app's: that is said on the page.
 * Read only: nothing here can trade, send, pay or change anything. No account ids. Classic script, textContent only. window.SHORTCUTS for tests. */
(function () {
  'use strict';
  const DOOR = 'renaissance/more.html#say=';          // the one place for the address his shortcut opens: his words come behind it. What stands after # never leaves the phone
  const $ = (id) => document.getElementById(id);
  const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = String(text); return e; };
  const SITE = new URL('../', location.href).href, page = (p) => new URL(p, SITE).href, old = window.SHORTCUTS && window.SHORTCUTS.ask;
  const state = { topic: '', ntfy: 'https://ntfy.sh', ready: false, ask: old || page(DOOR) };
  window.SHORTCUTS = state;
  // [what he says to Siri, what comes back, the question (or a page)]
  const TWELVE = [
    ['How are my accounts', 'Each account: its money, what is left to pass or to the payout, and the room.', 'How are my accounts?'],
    ['How did we do today', 'The day in dollars, account by account.', 'How did we do today?'],
    ['Is a bot in a trade', 'Yes or no, and which one.', 'Is a bot in a trade?'],
    ['How close is a payout', 'Dollars left to the next payout, and what holds it up.', 'How close is each account to a payout?'],
    ['When must accounts trade', 'The account with the fewest days left, and its last day.', 'When must each account trade?'],
    ['Brief me', 'What is due first, what is coming, and what waits for your yes or no.', 'Brief me'],
    ['When is the next big news', 'The next two releases that move NQ, with the day and the time in New York.', 'When is the next big news?'],
    ['What to expect in NQ', 'The likely size of the day, and how often the overnight high and low get reached.', 'What to expect in NQ today?'],
    ['How is Kalshi doing', 'The paper bets: won, lost, and the money.', 'How is Kalshi doing?'],
    ['How are my leads', 'How many leads, how many are hot, how many you called.', 'How are my leads?'],
    ['What did Claude change', 'What is new since you last looked.', 'What did Claude change?'],
    ['Open NQ', 'The NQ page, with the chart. He does not speak here.', null, 'nq/'],
  ];
  const say = (t) => { $('said').textContent = t; };
  function copy(label, text, box) {
    const b = el('button', 'b', label); b.type = 'button'; b.dataset.copy = text;
    b.addEventListener('click', async () => {
      let done = 'Copied';
      try { await navigator.clipboard.writeText(text); } catch (_) { done = 'Hold the link to copy'; box.hidden = false; const r = document.createRange(); r.selectNodeContents(box); const s = getSelection(); s.removeAllRanges(); s.addRange(r); }
      b.textContent = done; say(done); setTimeout(() => { b.textContent = label; }, 1800);
    });
    return b;
  }
  const go = (label, href, cls) => { const a = el('a', cls || 'b', label); a.href = href; return a; };
  const NEW = (label) => go(label || 'New shortcut', 'shortcuts://create-shortcut');
  const link = (u, open) => { const c = el('code', 'url', u); c.hidden = !open; return c; };
  const steps = (list) => { const ol = el('ol', 'plain'); for (const s of list) ol.append(el('li', '', s)); return ol; };
  const btns = (...x) => { const d = el('div', 'btns'); d.append(...x); return d; };
  const head = (box, id, title, sub) => { const h = el('h2', '', title); h.id = id; box.append(h); if (sub) box.append(el('p', 'sub', sub)); };
  const fold = (title, small) => { const d = el('details'), i = el('div', 'in'), s = el('summary'), t = el('span', 't', title); if (small) t.append(el('small', '', small)); s.append(t); d.append(s, i); return [d, i]; };
  const text = (...x) => { const p = el('p'); for (const y of x) p.append(Array.isArray(y) ? el('b', '', y[0]) : document.createTextNode(y)); return p; };

  /* ---- the pictures: his Shortcuts screen, drawn in lines. Words in violet are the ones he sets himself */
  const NS = 'http://www.w3.org/2000/svg';
  function pen(name, h) {
    const v = document.createElementNS(NS, 'svg'), put = (tag, at, t) => { const e = document.createElementNS(NS, tag); for (const k in at) e.setAttribute(k, at[k]); if (t != null) e.textContent = t; v.append(e); return e; };
    v.setAttribute('viewBox', `0 0 300 ${h}`); v.setAttribute('class', 'pic'); v.setAttribute('aria-hidden', 'true'); v.dataset.pic = name;
    return { v, put, box: (x, y, w, hh, r, c) => put('rect', { x, y, width: w, height: hh, rx: r, class: c || 'l' }), word: (x, y, t, c) => put('text', { x, y, class: c || 't' }, t), line: (d, c) => put('path', { d, class: c || 'l' }) };
  }
  let rule = null; const wide = (s) => { if (!rule) { const c = document.createElement('canvas').getContext('2d'); if (c) c.font = '600 16px -apple-system, "SF Pro Text", Inter, system-ui, sans-serif'; rule = c || { measureText: (x) => ({ width: x.length * 9 }) }; } return rule.measureText(s).width; };
  /** "Turn Low Power Mode [On]" -> lines of [words, violet]: what stands in [ ] is violet, a line is as wide as its card */
  function wrap(s, max) {
    const words = [[]]; let on = false; for (const c of s) { if (c === '[') on = true; else if (c === ']') on = false; else if (c === ' ') words.push([]); else { const w = words[words.length - 1], l = w[w.length - 1]; if (l && l[1] === on) l[0] += c; else w.push([c, on]); } }
    const out = [[]]; let n = 0; for (const w of words) { const x = wide(w.map((p) => p[0]).join('')); if (n && n + x + 5 > max) { out.push([]); n = 0; } else if (n) { out[out.length - 1].push([' ', false]); n += 5; } out[out.length - 1].push(...w); n += x; } return out;
  }
  /** the editor: the shortcut's name on top, the cards below. cards = [{ lines: [..], n?, on?, dim? }] */
  function editor(name, title, cards, o) {
    const opt = o || {}, L = cards.map((c) => c.lines.flatMap((s) => wrap(s, 236))), hs = L.map((l) => 24 + l.length * 22), top = 62, H = top + hs.reduce((a, b) => a + b + 10, 0) + (opt.find ? 54 : 6);
    const { v, put, box, word, line } = pen(name, H + 4); box(2, 2, 296, H, 26, 'l'); let nm = title; while (wide(nm) > 160 && nm.length > 4) nm = nm.replace(/(?:\.{3})?$/, '').slice(0, -1).trim() + '...'; const tw = Math.max(96, wide(nm) + 50);          // a long name ends in dots, as on the phone: the words under the picture have it whole
    box(18, 15, tw, 34, 17, opt.title ? 'a' : 'l'); word(32, 38, nm); line(`M${18 + tw - 24} 29l5 5 5-5`, opt.title ? 'a' : 'l'); word(280, 38, 'Done', opt.title ? 'e on' : 'e');
    let y = top;
    cards.forEach((c, k) => {
      box(14, y, 272, hs[k], 14, c.on ? 'a' : 'k'); if (c.n) { put('circle', { cx: 36, cy: y + 23, r: 11, class: 'f' }); word(36, y + 28.5, String(c.n), 'n'); } const x = c.n ? 58 : 30;
      L[k].forEach((row, i) => { const t = word(x, y + 29 + i * 22, '', c.dim ? 't dim' : 't'); row.forEach(([w, on]) => { const s = document.createElementNS(NS, 'tspan'); if (on) s.setAttribute('class', 'v'); s.textContent = w; t.append(s); }); });
      y += hs[k] + 10;
    });
    if (opt.find) { box(14, y, 272, 40, 20, 'a'); put('circle', { cx: 35, cy: y + 19, r: 6, class: 'a' }); line(`M39.5 ${y + 23.5}l5 5`, 'a'); word(54, y + 26, 'Search Actions', 't dim'); }
    return v;
  }
  const PICS = {
    add: () => editor('add', 'New Shortcut', [{ n: 1, lines: ['Dictate Text'] }, { n: 2, lines: ['URL Encode'] }, { n: 3, lines: ['Open URLs'] }], { find: true }),
    paste() {
      const { v, box, word, line } = pen('paste', 288); box(2, 2, 296, 284, 26); box(14, 18, 272, 46, 14, 'k'); word(30, 47, 'Dictate text', 't dim'); box(14, 74, 272, 46, 14, 'k'); word(30, 103, 'URL encode Dictated Text', 't dim');
      box(14, 130, 272, 142, 14, 'a'); word(30, 160, 'Open'); const tail = /&say=$/.test(state.ask) ? 'https...&say=' : '...more.html#say=', w = wide(tail); word(30, 196, tail); line(`M30 203h${Math.round(w)}`, 'a'); word(42 + w, 196, 'your link', 'u'); box(28, 220, 160, 34, 17, 'a'); word(108, 242, 'URL Encoded Text', 'c'); return v;
    },
    name() {
      const { v, box, word, line } = pen('name', 288); box(2, 2, 296, 284, 26); box(18, 18, 126, 38, 19, 'a'); word(34, 43, 'JARVIS'); line('M118 34l5 5 5-5', 'a'); word(280, 43, 'Done', 'e on');
      box(18, 66, 190, 92, 16, 'a'); word(36, 97, 'Rename', 'v'); line('M18 112h190'); word(36, 141, 'Choose Icon', 't dim'); ['Dictate text', 'Open URLs'].forEach((s, k) => { box(14, 170 + k * 54, 272, 44, 14, 'k'); word(30, 198 + k * 54, s, 't dim'); }); return v;
    },
  };

  /* ---- "Hey Siri, JARVIS": three pictures */
  function drawMain() {
    const box = $('main'), u = link(state.ask, false), ol = el('ol', 'three'); box.replaceChildren();
    head(box, 'h-main', 'Hey Siri, JARVIS', 'One shortcut, made once, in about two minutes. Look at the three pictures first. To come back to them from Shortcuts, tap the small name at the top left of your screen.');
    const first = copy('Copy the link', state.ask, u); first.classList.add('go');
    const step = (title, words, pic, ...rest) => { const li = el('li'), d = el('div', 'w'); d.append(el('h3', '', title), el('p', '', words), ...rest); li.append(d, PICS[pic]()); ol.append(li); };
    step('Copy, then add three actions', 'Copy the link and open a new shortcut. Search for Dictate Text, URL Encode and Open URLs, and tap each one, in this order.', 'add', btns(first, NEW()), u);
    step('Paste the link into Open URLs', 'Tap in front of the violet words and paste. URL Encoded Text has to stand right behind the link, with no space.', 'paste');
    step('Name it JARVIS', 'Tap the name on top, then Rename, and type JARVIS. Tap Done, or the check mark.', 'name');
    const end = el('div', 'end'); end.append(text('Then say ', ['"Hey Siri, JARVIS"'], ', wait for the microphone, and ask. The first time, your phone asks if the shortcut may open this page: allow it.'), btns(go('Try it', 'shortcuts://run-shortcut?name=JARVIS')));
    const [d1, i1] = fold('One press instead of Siri'); i1.append(text('In Settings, tap Action Button, swipe to Shortcut and choose JARVIS. From then on one long press on the side of the phone, and he listens.'));
    const [d2, i2] = fold('My phone wants me to describe the shortcut'); i2.append(text('That is iOS 27. Type this, and paste the link at the end:'), el('p', 'quote', 'Dictate text, URL encode it, then open this link with the encoded text right behind it:'), text('Compare what it made with picture 2, then name it JARVIS.'));
    const f = el('div', 'folds'); f.append(d1, d2); box.append(ol, end, f);
  }

  /* ---- what only Shortcuts can do. "Made it" is kept where JARVIS looks (apps60/phone.js, 'jarvis.phone.v1'), so the words alone are enough next time */
  const KEEP = 'jarvis.phone.v1';
  const kept = () => { let x = {}; try { x = JSON.parse(localStorage.getItem(KEEP) || '{}') || {}; } catch (_) { /* a broken note is an empty one */ } if (!x.made || typeof x.made !== 'object') x.made = {}; return x; };
  const isMade = (n) => !!kept().made[n], setMade = (n, on) => { const x = kept(); if (on) x.made[n] = 1; else delete x.made[n]; try { localStorage.setItem(KEEP, JSON.stringify(x)); return true; } catch (_) { return false; } };
  /** the lines of a recipe -> the cards of the picture: a line with a colon belongs to the card above it */
  const cardsOf = (r, who) => { const out = []; for (const s of r.lines) { const t = who ? s.replace('Mom', who) : s; if (/^[A-Z][\w ]*: /.test(t) && out.length) out[out.length - 1].lines.push(t); else out.push({ lines: [t], on: true }); } return out; };
  function card(r, all, recipe, recount) {
    const other = all.find((x) => x.id === r.pair), [d, i] = fold(r.what), done = el('span', 'ok', 'Made'), body = el('div', 'bd'); d.className = 'rc'; d.id = 'r-' + r.id; d.dataset.need = r.need; d.querySelector('summary').append(done);
    let now = r, who = '', first = null;
    const mark = () => { const n = [r, other].filter(Boolean).filter((x) => isMade(x.called ? 'FaceTime ' + (who || 'Mom') : x.name)).length; done.hidden = !n; };
    function paint() {
      const name = now.called ? 'FaceTime ' + (who || 'Mom') : now.name, words = now.called ? name : now.say[0], x = recipe(words) || recipe(now.say[0]), made = el('button', 'b'), run = go('Run it', x.href); made.type = 'button';
      const face = () => { const m = isMade(name); made.textContent = m ? 'Made' : 'Made it'; made.setAttribute('aria-pressed', String(m)); first.forEach((x, k) => x.classList.toggle('go', k === +m)); mark(); };
      made.addEventListener('click', () => { const on = !isMade(name); if (!setMade(name, on)) { made.textContent = 'Not kept here'; return; } face(); recount(); say(on ? `JARVIS knows. Say "${words}".` : 'Forgotten.'); });
      const q = el('p', 'quote', `"${words}"`), more = now.say.slice(1, 4).map((s) => `"${s}"`).join(', ');
      const tx = el('div'), make = NEW('Make it'); tx.append(text(now.steps + ' Name it ', [name], ', exactly.'), el('p', 'lab', 'Then say to JARVIS'), q);
      if (more && !now.called) tx.append(el('p', '', 'Or: ' + more + '.')); if (now.limit) tx.append(el('p', 'lim', now.limit)); tx.append(btns(make, made, run)); body.replaceChildren(editor(now.id, name, cardsOf(now, who), { title: true }), tx); first = [make, run]; face();
    }
    if (other) { const seg = el('div', 'seg'), lab = (x) => (/-on$/.test(x.id) ? 'On' : /-off$/.test(x.id) ? (x.id === 'speaker-off' ? 'Back' : 'Off') : 'Speaker'); seg.setAttribute('role', 'group'); seg.setAttribute('aria-label', 'Two shortcuts'); for (const x of [r, other]) { const b = el('button', '', lab(x)); b.type = 'button'; if (x !== r) b.id = 'r-' + x.id; b.setAttribute('aria-pressed', String(x === r)); b.addEventListener('click', () => { now = x; for (const c of seg.children) c.setAttribute('aria-pressed', String(c === b)); paint(); }); seg.append(b); } i.append(el('p', '', 'Two shortcuts. Make the one you need, or both.'), seg); }
    if (r.called) { const l = el('label', 'who', 'Who do you call'), f = el('input'); f.type = 'text'; f.autocomplete = 'off'; f.spellcheck = false; f.placeholder = 'Mom'; f.maxLength = 24; f.addEventListener('input', () => { who = f.value.replace(/[^A-Za-z ]/g, '').replace(/\s+/g, ' ').trim().split(' ').slice(0, 2).join(' ').replace(/\b[a-z]/g, (c) => c.toUpperCase()); paint(); }); l.append(f); i.append(l); }
    i.append(body); paint(); return d;
  }
  async function drawRecipes() {
    const box = $('recipes'); box.replaceChildren();
    head(box, 'h-recipes', 'What only your iPhone can do', 'Pick one and make it once: one to four actions. Tap "Made it", and from then on the words are enough.');
    try {
      const { RECIPES, recipe } = await import('./apps60/recipes.js?v=1'), shown = RECIPES.filter((r, k) => !RECIPES.slice(0, k).some((x) => x.id === r.pair)), needs = [...new Set(shown.map((r) => r.need))], pills = el('div', 'pills'), list = el('div', 'list cards'), count = el('p', 'sub count');
      const recount = () => { const n = RECIPES.filter((r) => isMade(r.name)).length; count.textContent = n ? `${n} made on this phone.` : ''; count.hidden = !n; };
      const cards = shown.map((r) => card(r, RECIPES, recipe, recount)); list.append(...cards); pills.setAttribute('role', 'group'); pills.setAttribute('aria-label', 'What you need');
      const pick = (need) => { for (const b of pills.children) b.setAttribute('aria-pressed', String(b.textContent === need)); for (const c of cards) c.hidden = c.dataset.need !== need; }; state.need = pick;
      for (const n of needs) { const b = el('button', 'pill', n); b.type = 'button'; b.addEventListener('click', () => pick(n)); pills.append(b); }
      pick(needs[0]); recount(); box.append(pills, list, count);
    } catch (_) { box.append(el('p', 'sub', 'The list did not load. Check the signal and open this page again.')); }
  }

  /* ---- the folds: the house, twelve ready sentences, Siri without a page */
  function drawTwelve() {
    const box = $('ready'), [d0, i0] = fold('Twelve ready sentences', 'No dictating: the question is in the link'), list = el('div', 'list'); box.replaceChildren(); d0.querySelector('.t').id = 'h-ready';
    i0.append(text('One step each: copy the link, make a new shortcut, add Open URLs and paste, then name it with the sentence.'));
    for (const [name, back, q, path] of TWELVE) {
      const href = q ? state.ask + encodeURIComponent(q) : page(path), [d, i] = fold(name), u = link(href); d.className = 'sc-card'; d.dataset.link = href;
      i.append(text('Name it: ', [name]), el('p', '', back), u, btns(copy('Copy link', href, u), NEW(), go('Try it', href))); list.append(d);
    }
    i0.append(list); box.append(d0);
  }
  async function drawHouse() {
    const box = $('house'), [d, i] = fold('Lights, music, alarms', 'And warmth, scenes, the way home'); box.replaceChildren(); d.querySelector('.t').id = 'h-house'; box.append(d);
    i.append(text('Make the ones you want, once. Then say the words to JARVIS, or the name to Siri.'));
    try {
      const { ROWS, parse } = await import('./anywhere-house.js?v=2'), ul = el('ul', 'rows');
      for (const r of ROWS) { const c = parse(r.say, {}); if (!c) continue; const li = el('li'), n = el('span', '', 'Name it '); li.id = 'r-' + r.id; n.append(el('span', 'nm', c.name), document.createTextNode(`. Add ${c.make}.`)); li.append(el('b', '', r.say), n); ul.append(li); }
      i.append(ul, btns(NEW()));
    } catch (_) { i.append(el('p', '', 'The table did not load. Check the signal and open this page again.')); }
    i.append(el('p', '', 'Your own words work too. Tell JARVIS: "when I say movie night, run Dim".'));
  }
  function drawTruth() {
    const box = $('truth'), ul = el('ul', 'rows'); box.replaceChildren(); head(box, 'h-truth', 'What an iPhone page cannot do');
    for (const [a, b] of [
      ['Listen while it is closed', 'JARVIS hears you only when he is open. "Hey Siri, JARVIS" is the way in, and a locked phone wants to be unlocked first.'],
      ['Flip a setting by himself', 'Low power, Wi-Fi, volume: only through a shortcut you made. Your iPhone asks before it opens Shortcuts.'],
      ['Know if it worked', 'The phone does not tell him. So he says "asking your phone", never "done".'],
      ['Press send', 'He writes the message, you read it and send it. The same for a call, a ride or an order.'],
      ['Carry his memory into Safari', 'Siri opens JARVIS in Safari, not in the app on your Home Screen. Accounts, news and leads work there. Your key and your notes stay in the app.'],
      ['Speak before you touch', 'If he stays silent in Safari, tap once. The answer is on the screen either way.'],
    ]) { const li = el('li'); li.append(el('b', '', a), document.createTextNode(b)); ul.append(li); }
    box.append(ul, el('p', 'sub', 'Nothing on this page can trade, send or pay.'));
  }
  function drawQuiet() {
    const box = $('quiet'), feed = state.topic ? `${state.ntfy.replace(/\/+$/, '')}/${encodeURIComponent(state.topic)}/json?poll=1&since=latest` : ''; box.replaceChildren();
    const [d, i] = fold('Siri answers without opening a page', 'Longer to make, about ten minutes each'); d.id = 'sc-quiet'; box.append(d);
    if (!feed) { i.append(el('p', '', 'The status link is not available on this copy of the site. Use the twelve sentences above.')); return; }
    const u = link(feed, true);
    i.append(el('p', '', 'Siri reads the PC\'s last status post. If the PC is off, that post is old and Siri does not know it.'), u, btns(copy('Copy the status link', feed, u), NEW()),
      steps(['Add Get Contents of URL and paste the status link.', 'Add Get Dictionary Value, key: message.', 'Add Get Dictionary from Input.',
        'For the accounts: add Get Dictionary Value for board.lit.balance, board.lit.room and board.lit.today_pnl. The same with board.atlas for ATLAS, which counts from zero once funded, so take 25 thousand off its balance.',
        'For a trade: add Get Dictionary Value for board.atlas.position.side and board.lit.position.side. No value means flat.',
        'Add Text with your sentence and the values in it, then Speak Text. Name it with the words you want to say.']),
      el('p', '', 'If Siri reads blanks, the last post was not the accounts. Use the ready sentence instead.'));
  }

  /** #house, #sc-quiet, #r-omw ...: open what is folded and go there. JARVIS's own answers link here */
  function jump() {
    const h = decodeURIComponent(location.hash.slice(1)), at = /^(?:main|recipes|ready|house|truth|quiet|sc-quiet|r-[a-z-]{2,20})$/.test(h) && $(h); if (!at) return;
    const half = at.matches('button'), e = half ? at.closest('details') : at; if (half) at.click(); if (e.dataset.need && state.need) state.need(e.dataset.need);          // #r-lowpower-off is the other half of a card
    const d = e.matches('details') ? e : e.matches('#house li') ? e.closest('details') : /^(?:ready|house|quiet)$/.test(h) ? e.querySelector('details') : null; if (d) d.open = true; e.scrollIntoView();
  }
  async function start() {
    if (/Windows|Android|Linux|CrOS/.test(navigator.userAgent)) { const w = $('where'); w.textContent = 'These buttons work on an iPhone, iPad or Mac. Open this page there.'; w.hidden = false; }
    if (!old) try {          /* his first touch writes the code down; a page that is only read (jarvis/dash) leaves nothing in his storage */
      const { draft } = await import('./apps60/siri.js?v=2'), d = draft(localStorage); if (/^[\w-]{6,40}$/.test(d.code)) state.ask = page(DOOR.replace('#say=', `#k=${d.code}&say=`));
      for (const e of ['pointerdown', 'keydown', 'copy', 'contextmenu']) window.addEventListener(e, () => d.keep(), { capture: true, once: true }); } catch (_) { /* without the code JARVIS lays the words in his field and waits for a tap */ }
    drawMain(); drawTwelve(); drawTruth(); await Promise.all([drawRecipes(), drawHouse()]);
    try { const r = await fetch(page('status_feed.json'), { cache: 'no-cache' }); if (r.ok) { const j = await r.json(); if (j && typeof j.topic === 'string' && /^[A-Za-z0-9_-]{1,64}$/.test(j.topic)) { state.topic = j.topic; if (typeof j.ntfy === 'string' && /^https:\/\/[A-Za-z0-9.-]+$/.test(j.ntfy)) state.ntfy = j.ntfy; } } } catch (_) { /* offline: the ready sentences are still here */ }
    drawQuiet(); jump(); window.addEventListener('hashchange', jump); state.ready = true;
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start, { once: true }); else start();
})();
