/* SIRI AS THE DOOR (jarvis/shortcuts.html). One shortcut for anything ("Hey Siri, JARVIS"), twelve ready sentences, and the house table.
 * Addresses used: shortcuts://create-shortcut and shortcuts://run-shortcut?name= (Apple's Shortcuts guide), and this site's own pages. renaissance/more.html?ask=
 * asks once, cleans the address and answers. Siri opens it in Safari, whose storage is not the installed app's: that is said on the page.
 * Read only: nothing here can trade, send, pay or change anything. No account ids. Classic script, textContent only. window.SHORTCUTS for tests. */
(function () {
  'use strict';
  const $ = (id) => document.getElementById(id);
  const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = String(text); return e; };
  const SITE = new URL('../', location.href).href, ASK = new URL('renaissance/more.html?ask=', SITE).href, page = (p) => new URL(p, SITE).href;
  const state = { topic: '', ntfy: 'https://ntfy.sh', ready: false, ask: ASK };
  window.SHORTCUTS = state;
  // [what he says to Siri, what comes back, the question (or a page)]
  const TWELVE = [
    ['How are my accounts', 'Each account: its money, what is left to pass or to the payout, and the room.', 'How are my accounts?'],
    ['How did we do today', 'The day in dollars, account by account.', 'How did we do today?'],
    ['Is a bot in a trade', 'Yes or no, and which one.', 'Is a bot in a trade?'],
    ['How close is a payout', 'Dollars left to the next payout, and what holds it up.', 'How close is each account to a payout?'],
    ['When must accounts trade', 'The account with the fewest days left, and its last day.', 'When must each account trade?'],
    ['What needs me today', 'The decisions waiting for you, most urgent first.', 'What needs me today?'],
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
  const NEW = () => go('New shortcut', 'shortcuts://create-shortcut');
  const link = (u, open) => { const c = el('code', 'url', u); c.hidden = !open; return c; };
  const steps = (list) => { const ol = el('ol'); for (const s of list) { const li = el('li'); li.append(...[].concat(s)); ol.append(li); } return ol; };
  const btns = (...x) => { const d = el('div', 'btns'); d.append(...x); return d; };
  const head = (box, id, title, sub) => { const h = el('h2', '', title); h.id = id; box.append(h); if (sub) box.append(el('p', 'sub', sub)); };
  const fold = (title) => { const d = el('details'), i = el('div', 'in'); d.append(el('summary', '', title), i); return [d, i]; };

  function drawMain() {
    const box = $('main'), u = link(ASK, true); box.replaceChildren();
    head(box, 'h-main', 'Hey Siri, JARVIS', 'One shortcut, then ask him anything out loud. About two minutes, once.');
    const first = copy('Copy the link', ASK, u); first.classList.add('go');
    box.append(steps([
      ['Copy this link.', u, btns(first)],
      ['Make a new shortcut.', btns(NEW())],
      'Search for Dictate Text and tap it.',
      'Search for URL Encode and tap it.',
      'Search for Open URLs and tap it. Hold the URL field, paste, then pick URL Encoded Text above the keyboard so it stands right after the link.',
      'Tap the name on top, Rename, and type JARVIS. Tap Done.',
    ]), btns(go('Try it', 'shortcuts://run-shortcut?name=JARVIS')), el('p', 'sub', 'Then say "Hey Siri, JARVIS", wait for the microphone, and ask. The first time, your phone asks if the shortcut may open this page: allow it.'));
  }
  function drawTwelve() {
    const box = $('ready'), list = el('div', 'list'); box.replaceChildren();
    head(box, 'h-ready', 'Twelve ready sentences', 'One step each: copy the link, make a new shortcut, add Open URLs and paste, then name it with the sentence.');
    for (const [name, back, q, path] of TWELVE) {
      const href = q ? ASK + encodeURIComponent(q) : page(path), [d, i] = fold(name), u = link(href), p = el('p', '', back); d.className = 'sc-card'; d.dataset.link = href;
      const n = el('p', '', 'Name it: '); n.append(el('b', '', name)); i.append(p, n, u, btns(copy('Copy link', href, u), NEW(), go('Try it', href))); list.append(d);
    }
    box.append(list);
  }
  async function drawHouse() {
    const box = $('house'); box.replaceChildren();
    head(box, 'h-house', 'Lights, music, alarms', 'Make the ones you want, once. Then say the words to JARVIS, or the name to Siri.');
    try {
      const { ROWS, parse } = await import('./anywhere-house.js?v=1'), ul = el('ul', 'rows');
      for (const r of ROWS) { const c = parse(r.say, {}); if (!c) continue; const li = el('li'), n = el('span', '', 'Name it '); n.append(el('span', 'nm', c.name), document.createTextNode(`. Add ${c.make}.`)); li.append(el('b', '', r.say), n); ul.append(li); }
      box.append(ul, btns(NEW()));
    } catch (_) { box.append(el('p', 'sub', 'The table did not load. Check the signal and open this page again.')); }
    box.append(el('p', 'sub', 'Your own words work too. Tell JARVIS: "when I say movie night, run Dim". A web page is not told whether the shortcut worked, so he says he is asking your phone, not that it is done.'));
  }
  function drawTruth() {
    const box = $('truth'), ul = el('ul', 'rows'); box.replaceChildren(); head(box, 'h-truth', 'What to know');
    for (const [a, b] of [
      ['It opens in Safari', 'Safari does not share storage with the JARVIS app on your Home Screen. Accounts, news, Kalshi and leads work. Your key, your notes and what he remembers stay in the app.'],
      ['If he stays silent, tap once', 'Safari lets a page speak only after a touch. The answer is on the screen either way.'],
      ['A locked phone asks first', 'Siri wants the phone unlocked before it opens a page.'],
      ['He cannot listen while closed', 'An iPhone page hears nothing when it is not open. Siri is the way in.'],
      ['Read only', 'None of these can trade, send, pay or change anything.'],
    ]) { const li = el('li'); li.append(el('b', '', a), document.createTextNode(b)); ul.append(li); }
    box.append(ul);
  }
  function drawQuiet() {
    const box = $('quiet'), feed = state.topic ? `${state.ntfy.replace(/\/+$/, '')}/${encodeURIComponent(state.topic)}/json?poll=1&since=latest` : ''; box.replaceChildren();
    const [d, i] = fold('Siri answers without opening a page'); d.id = 'sc-quiet'; box.append(d);
    if (!feed) { i.append(el('p', '', 'The status link is not available on this copy of the site. Use the twelve sentences above.')); return; }
    const u = link(feed, true);
    i.append(el('p', '', 'Longer to make, about ten minutes each. Siri reads the PC\'s last status post. If the PC is off, that post is old and Siri does not know it.'), u, btns(copy('Copy the status link', feed, u), NEW()),
      steps(['Add Get Contents of URL and paste the status link.', 'Add Get Dictionary Value, key: message.', 'Add Get Dictionary from Input.',
        'For the accounts: add Get Dictionary Value for board.lit.balance, board.lit.room and board.lit.today_pnl. The same with board.atlas for ATLAS, which counts from zero once funded, so take 25 thousand off its balance.',
        'For a trade: add Get Dictionary Value for board.atlas.position.side and board.lit.position.side. No value means flat.',
        'Add Text with your sentence and the values in it, then Speak Text. Name it with the words you want to say.']),
      el('p', 'sub', 'If Siri reads blanks, the last post was not the accounts. Use the ready sentence instead.'));
  }
  async function start() {
    if (/Windows|Android|Linux|CrOS/.test(navigator.userAgent)) { const w = $('where'); w.textContent = 'These buttons work on an iPhone, iPad or Mac. Open this page there.'; w.hidden = false; }
    drawMain(); drawTwelve(); drawTruth(); await drawHouse();
    try { const r = await fetch(page('status_feed.json'), { cache: 'no-cache' }); if (r.ok) { const j = await r.json(); if (j && typeof j.topic === 'string' && /^[A-Za-z0-9_-]{1,64}$/.test(j.topic)) { state.topic = j.topic; if (typeof j.ntfy === 'string' && /^https:\/\/[A-Za-z0-9.-]+$/.test(j.ntfy)) state.ntfy = j.ntfy; } } } catch (_) { /* offline: the ready sentences are still here */ }
    drawQuiet(); if (/^#(main|ready|house|truth)$/.test(location.hash)) $(location.hash.slice(1)).scrollIntoView(); state.ready = true;
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start, { once: true }); else start();
})();
