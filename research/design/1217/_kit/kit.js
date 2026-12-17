/* ==== OLYMPUS 1217 DESIGN KIT (paste verbatim into each direction's first <script>, at the end of <body>) ====
   Gives you: OLY (tonight's real numbers), OLY_STATE (from the URL), kit helpers (money format, theme, emblem, icons,
   status bar). Each direction then defines window.oly = { go(view), home(), alerts(on), theme(t) }.
   URL: ?view=home|trading|money|agency|planner|jarvis  &alerts=1 (example alerts on)  &theme=dark  &shot=1 (fake iOS status bar) */

/* ---------- tonight's real numbers (PC report 9:33 PM ET, Wed Dec 16 2026) ---------- */
const OLY = {
  report: { time: '9:33 PM', day: 'Wed Dec 16', label: 'PC report 9:33 PM' },
  now: { weekday: 'Wednesday', date: 'December 16', short: 'Wed Dec 16', clock: '10:30 PM' },
  bots: { armed: 5, total: 5, open: 0, line: 'All 5 bots armed and flat', next: '2:00 AM', nextName: 'London open', nextLine: 'First trading window 2:00 AM' },
  nq: { sym: 'NQ', price: '26,731.50' },
  simTotal: 2745,                    /* 1,553 + 631 + 441 + 231 − 111 : simulated profit, not cash */
  savedByBreakeven: 762,             /* break-even stops saved about this much this week (sim/eval accounts) */
  accounts: [
    { id: 'z50',   name: 'Zlarior 50K',      kind: 'Eval',   bot: 'Zlarior', pnl: 1553, target: 3000, toGo: 1447, room: 1474, armed: true,
      line: '$1,447 to pass', roomLine: '$1,474 above the loss limit' },
    { id: 'atlas', name: 'ATLAS 25K',        kind: 'Funded', bot: 'ATLAS',   pnl: 631,  target: 1350, toGo: 719,  room: 748,  armed: true,
      line: '$719 to first payout', roomLine: '$748 above the loss limit',
      payout: { first: 250, at: 1350, toGo: 719, next: 1000, nextAt: 2100, taken: 0, max: 5 },
      note: 'MFFU shows profit as the balance: $631 means $631 of profit.' },
    { id: 'z25',   name: 'Zlarior 25K #2',   kind: 'Eval',   bot: 'Zlarior', pnl: 441,  target: 1500, toGo: 1059, armed: true, line: '$1,059 to pass' },
    { id: 'r1',    name: 'Rapid EOD 25K #1', kind: 'Eval',   bot: 'Zlarior', pnl: 231,  target: 1500, toGo: 1269, armed: true, line: '$1,269 to pass' },
    { id: 'r2',    name: 'Rapid EOD 25K #2', kind: 'Eval',   bot: 'Zlarior', pnl: -111, target: 1500, toGo: 1611, armed: true, line: '$1,611 to pass' }
  ],
  evalPrices: [ { name: 'Builder 50K', price: '$91.80' }, { name: 'Builder 25K', price: '$63' }, { name: 'Rapid EOD 25K', price: '$97.20' } ],
  events: [
    { id: 'e1', when: '2:00 AM', day: 'Tonight', title: 'First trading window', sub: 'London open. The bots trade on their own.', area: 'trading' },
    { id: 'e2', when: '8:30 AM', day: 'Thu Dec 17', title: 'Jobless claims + Philly Fed', sub: 'High-impact news. Bots stay careful around it.', area: 'trading' },
    { id: 'e3', when: '10:00 AM', day: 'Fri Dec 18', title: 'UoM consumer sentiment', sub: 'Medium-impact news.', area: 'trading' },
    { id: 'e4', when: 'All day', day: 'Tue Dec 22', title: '7-day account check', sub: 'Keep every prop account active.', area: 'trading' }
  ],
  waiting: [
    { id: 'w1', title: 'Set up Obsidian on your phone', sub: 'Your notes and the brain, on the iPhone', area: 'planner' },
    { id: 'w2', title: 'Free 15 GB on the PC', sub: 'Needed before the NQ history test', area: 'planner' },
    { id: 'w3', title: 'Answer 4 yes/no questions', sub: 'About 2 minutes', area: 'planner' }
  ],
  agency: {
    sample: true, sampleLine: 'Sample data: invented businesses in an invented town',
    town: 'Maple Falls', goal: 5000, collected: 0, mrr: 0, clients: 0, leads: 8, noSite: 6, weakSite: 2,
    pipeline: { setup: 12000, monthly: 632, basis: 'if all 8 took the Starter site' },
    top: [
      { name: 'Maple Falls Plumbing',    trade: 'Plumber',      score: 100, why: 'No website' },
      { name: 'Sunrise Family Dental',   trade: 'Dentist',      score: 99,  why: 'No website' },
      { name: 'Green Thumb Landscaping', trade: 'Landscaper',   score: 98,  why: 'No website' },
      { name: 'Oak Street Barbers',      trade: 'Barbershop',   score: 96,  why: 'No website' },
      { name: 'Bloom Nail Studio',       trade: 'Beauty salon', score: 96,  why: 'No website' },
      { name: 'La Mesa Kitchen',         trade: 'Restaurant',   score: 95,  why: 'No website' },
      { name: 'Corner Auto Care',        trade: 'Auto repair',  score: 88,  why: 'Site not built for phones' },
      { name: 'Peak Fitness Club',       trade: 'Gym',          score: 81,  why: 'Site not built for phones' }
    ],
    offers: [
      { name: 'Starter site', setup: 1500, monthly: 79,  pitch: 'A fast, clean site for a business with none.' },
      { name: 'Call engine',  setup: 500,  monthly: 299, pitch: 'More calls from the map: site, Google profile, reviews.' },
      { name: '3D Signature', setup: 2500, monthly: 79,  pitch: 'A 3D tour of their space that people remember.' }
    ],
    steps: [
      { t: 'Pick the agency name', who: 'You' },
      { t: 'Swap the sample list for real local leads', who: 'Claude' },
      { t: 'First 10 calls with the script', who: 'You' },
      { t: 'Show the 5 demo sites', who: 'You' }
    ]
  },
  money: {
    privateLine: 'Private. Shows only on your own phone.',
    bank: null, bills: null, cashflow: null,          /* private: always placeholders in previews */
    paidToYou: null, payoutsTaken: 0, payoutsMax: 5
  },
  /* example alerts (shown with ?alerts=1 or the "Show example alerts" switch). Every one is marked Example. */
  alerts: [
    { id: 'bot',    level: 'critical',  area: 'trading', icon: 'i-power',   title: 'Bot stopped: Rapid EOD 25K #1', body: 'Stopped at 10:41 PM. It is not watching for trades.', action: 'See the fix' },
    { id: 'feed',   level: 'critical',  area: 'trading', icon: 'i-feedoff', title: 'Price feed stopped', body: 'NQ prices are 6 minutes old. The bots wait until the feed is back.', action: 'See the fix' },
    { id: 'payout', level: 'good',      area: 'money',   icon: 'i-coins',   title: 'Payout ready: ATLAS', body: 'Request $250 in MFFU. It reaches your bank in a few days.', action: 'How to request' },
    { id: 'tasks',  level: 'attention', area: 'planner', icon: 'i-list',    title: '3 things wait on you', body: 'Obsidian on the phone, 15 GB on the PC, 4 answers.', action: 'Open' }
  ],
  jarvis: {
    asks: [ 'Any trades today?', 'How close is ATLAS to payout?', "What's on this week?", 'How many hot leads?' ],
    sampleQ: 'How close is ATLAS to payout?',
    sampleA: 'ATLAS is at $631. The first payout ($250) unlocks at $1,350, so it needs $719 more. After that, $1,000 at $2,100.'
  }
};

/* ---------- state from the URL ---------- */
const OLY_STATE = (function () {
  const q = new URLSearchParams(location.search);
  const views = ['home', 'trading', 'money', 'agency', 'planner', 'jarvis'];
  const v = (q.get('view') || 'home').toLowerCase();
  return {
    view: views.includes(v) ? v : 'home',
    alerts: q.get('alerts') === '1',
    theme: q.get('theme') === 'dark' ? 'dark' : 'light',
    shot: q.get('shot') === '1',
    reduced: matchMedia('(prefers-reduced-motion: reduce)').matches
  };
})();

/* ---------- helpers ---------- */
const kit = {
  /* money: kit.usd(1553) "$1,553"; kit.usd(1553,{sign:true}) "+$1,553"; kit.usd(-111,{sign:true}) "−$111" (true minus sign) */
  usd(n, o) {
    o = o || {};
    const a = Math.abs(n), s = a.toLocaleString('en-US', { minimumFractionDigits: o.cents ? 2 : 0, maximumFractionDigits: o.cents ? 2 : 0 });
    const sign = n < 0 ? '\u2212' : (o.sign && n > 0 ? '+' : '');
    return sign + '$' + s;
  },
  pct(part, whole) { return Math.max(0, Math.min(100, Math.round(part / whole * 100))); },
  /* an account's profit as MFFU shows it: funded accounts show profit as the balance, no plus sign ("$631");
     evals keep the sign ("+$1,553", "−$111") */
  pnl(a) { return a.kind === 'Funded' ? kit.usd(a.pnl) : kit.usd(a.pnl, { sign: true }); },
  icon(id, cls) { return '<svg class="ico ' + (cls || '') + '" aria-hidden="true" focusable="false"><use href="#' + id + '"/></svg>'; },
  setTheme(t) {
    document.documentElement.dataset.theme = t === 'dark' ? 'dark' : 'light';
    const m = document.querySelector('meta[name="theme-color"]');
    if (m) m.setAttribute('content', getComputedStyle(document.documentElement).getPropertyValue('--canvas').trim() || '#F2F3F5');
  },
  framed() { return matchMedia('(min-width:600px)').matches; },
  reduced() { return matchMedia('(prefers-reduced-motion: reduce)').matches; },
  /* the emblem: put <span class="oe-tile" style="--t:40px"><span class="oe" data-emblem></span></span> anywhere */
  EMBLEM: {
    base: '../../../tools/web_public/renaissance/assets/emblem-base.webp',
    core: '../../../tools/web_public/renaissance/assets/emblem-core.webp',
    r0:   '../../../tools/web_public/renaissance/assets/emblem-r0.webp',
    r1:   '../../../tools/web_public/renaissance/assets/emblem-r1.webp'
  },
  fillEmblems(root) {
    (root || document).querySelectorAll('.oe[data-emblem]:not([data-done])').forEach(function (el) {
      el.setAttribute('data-done', '1');
      ['base', 'core', 'r0', 'r1'].forEach(function (k) {
        const i = document.createElement('img');
        i.className = 'oe-' + k; i.alt = ''; i.decoding = 'async'; i.setAttribute('aria-hidden', 'true'); i.src = kit.EMBLEM[k];
        el.appendChild(i);
      });
    });
  },
  /* one calm orbit turn on first open (not in screenshots, not with reduced motion) */
  turnEmblems() {
    if (OLY_STATE.shot || kit.reduced() || navigator.webdriver) return;
    document.querySelectorAll('.oe[data-emblem]').forEach(function (el) { el.classList.add('oe-turn'); });
  },
  statusBar(device) {
    if (!device || device.querySelector('.statusbar')) return;
    const sb = document.createElement('div');
    sb.className = 'statusbar'; sb.setAttribute('aria-hidden', 'true');
    sb.innerHTML = '<span>10:30</span><span class="sb-r">' +
      '<svg width="18" height="12" viewBox="0 0 18 12" fill="currentColor"><rect x="0" y="8" width="3" height="4" rx="1"/><rect x="5" y="5.5" width="3" height="6.5" rx="1"/><rect x="10" y="3" width="3" height="9" rx="1"/><rect x="15" y="0" width="3" height="12" rx="1"/></svg>' +
      '<svg width="16" height="12" viewBox="0 0 16 12" fill="currentColor"><path d="M8 2.2c2.3 0 4.4.9 6 2.4l1.1-1.2A10.3 10.3 0 0 0 8 .5 10.3 10.3 0 0 0 .9 3.4L2 4.6a8.6 8.6 0 0 1 6-2.4Zm0 3.4c1.4 0 2.7.5 3.7 1.4l1.1-1.2A7.2 7.2 0 0 0 8 3.9 7.2 7.2 0 0 0 3.2 5.8L4.3 7A5.5 5.5 0 0 1 8 5.6Zm0 3.3c.6 0 1.1.2 1.5.6L8 11.2 6.5 9.5c.4-.4.9-.6 1.5-.6Z"/></svg>' +
      '<svg width="27" height="13" viewBox="0 0 27 13" fill="none"><rect x=".5" y=".5" width="23" height="12" rx="3.5" stroke="currentColor" opacity=".4"/><rect x="2" y="2" width="18" height="9" rx="2" fill="currentColor"/><path d="M25 4.5v4c.8-.3 1.3-1.1 1.3-2s-.5-1.7-1.3-2Z" fill="currentColor" opacity=".45"/></svg>' +
      '</span>';
    device.appendChild(sb);
    const hb = document.createElement('div'); hb.className = 'homebar'; hb.setAttribute('aria-hidden', 'true'); device.appendChild(hb);
  },
  /* call once after your markup exists */
  boot(device) {
    const H = document.documentElement;
    kit.setTheme(OLY_STATE.theme);
    function frameCheck() { H.classList.toggle('has-statusbar', OLY_STATE.shot || kit.framed()); }
    frameCheck(); addEventListener('resize', frameCheck);
    kit.statusBar(device);
    kit.fillEmblems();
    setTimeout(kit.turnEmblems, 250);
  }
};

/* ---------- icon sprite (24px, 1.75 stroke). Use: kit.icon('i-trading') or <svg class="ico"><use href="#i-trading"/></svg> ---------- */
(function () {
  const P = {
    'i-home': '<path d="M3.5 10.5 12 3.5l8.5 7"/><path d="M5.5 9v10.5a1 1 0 0 0 1 1H10v-6h4v6h3.5a1 1 0 0 0 1-1V9"/>',
    'i-board': '<rect x="3.5" y="3.5" width="7.5" height="7.5" rx="2"/><rect x="13" y="3.5" width="7.5" height="7.5" rx="2"/><rect x="3.5" y="13" width="7.5" height="7.5" rx="2"/><rect x="13" y="13" width="7.5" height="7.5" rx="2"/>',
    'i-trading': '<path d="M7 3v3.5M7 15.5V21"/><rect x="4.75" y="6.5" width="4.5" height="9" rx="1.2"/><path d="M17 3v5M17 17v4"/><rect x="14.75" y="8" width="4.5" height="9" rx="1.2"/>',
    'i-money': '<path d="M19 7.5V6a1.5 1.5 0 0 0-1.5-1.5h-12A1.5 1.5 0 0 0 4 6v12.5A1.5 1.5 0 0 0 5.5 20h12a1.5 1.5 0 0 0 1.5-1.5V17"/><path d="M14.5 9.5h6a.5.5 0 0 1 .5.5v4.5a.5.5 0 0 1-.5.5h-6a2.75 2.75 0 0 1 0-5.5Z"/>',
    'i-agency': '<path d="M4.5 10.5v8.5a1 1 0 0 0 1 1h13a1 1 0 0 0 1-1v-8.5"/><path d="M3 10.2 4.8 4h14.4L21 10.2"/><path d="M3 10.2a3 3 0 0 0 6 0 3 3 0 0 0 6 0 3 3 0 0 0 6 0"/><path d="M10 20v-4.5h4V20"/>',
    'i-planner': '<rect x="3.5" y="5" width="17" height="15.5" rx="2.5"/><path d="M3.5 10h17M8 3v4M16 3v4"/>',
    'i-jarvis': '<path d="M11 3.5c.6 3.8 2.5 5.7 6.3 6.3-3.8.6-5.7 2.5-6.3 6.3-.6-3.8-2.5-5.7-6.3-6.3 3.8-.6 5.7-2.5 6.3-6.3Z"/><path d="M18.5 14.5c.3 1.6 1.1 2.4 2.7 2.7-1.6.3-2.4 1.1-2.7 2.7-.3-1.6-1.1-2.4-2.7-2.7 1.6-.3 2.4-1.1 2.7-2.7Z"/>',
    'i-bell': '<path d="M6 16v-5a6 6 0 1 1 12 0v5l1.5 2h-15Z"/><path d="M10 20.5a2 2 0 0 0 4 0"/>',
    'i-alert': '<path d="M10.3 4.2 2.8 17.5a2 2 0 0 0 1.7 3h15a2 2 0 0 0 1.7-3L13.7 4.2a2 2 0 0 0-3.4 0Z"/><path d="M12 9.5V14"/><path d="M12 17.2v.1"/>',
    'i-check': '<path d="m5 12.5 4.5 4.5L19 7.5"/>',
    'i-check-circle': '<circle cx="12" cy="12" r="9"/><path d="m8 12.3 2.8 2.8L16 9.6"/>',
    'i-chev-right': '<path d="m9.5 5.5 6.5 6.5-6.5 6.5"/>',
    'i-chev-left': '<path d="m14.5 5.5-6.5 6.5 6.5 6.5"/>',
    'i-chev-down': '<path d="m5.5 9.5 6.5 6.5 6.5-6.5"/>',
    'i-close': '<path d="M6.5 6.5l11 11M17.5 6.5l-11 11"/>',
    'i-search': '<circle cx="11" cy="11" r="6.5"/><path d="m20 20-4.2-4.2"/>',
    'i-mic': '<rect x="9" y="3" width="6" height="11" rx="3"/><path d="M5.5 11a6.5 6.5 0 0 0 13 0M12 17.5V21"/>',
    'i-arrow-up-right': '<path d="M7 17 17 7M8.5 7H17v8.5"/>',
    'i-clock': '<circle cx="12" cy="12" r="8.5"/><path d="M12 7.5V12l3 2"/>',
    'i-pc': '<rect x="3" y="4" width="18" height="12" rx="2"/><path d="M8.5 20h7M12 16v4"/>',
    'i-pulse': '<path d="M3 12h4l2.5-6 5 12 2.5-6h4"/>',
    'i-sliders': '<path d="M4 6.5h9M18 6.5h2M4 12h3M11 12h9M4 17.5h11M19 17.5h1"/><circle cx="15.5" cy="6.5" r="2"/><circle cx="9" cy="12" r="2"/><circle cx="17" cy="17.5" r="2"/>',
    'i-sun': '<circle cx="12" cy="12" r="4"/><path d="M12 2.5v2M12 19.5v2M4.6 4.6 6 6M18 18l1.4 1.4M2.5 12h2M19.5 12h2M4.6 19.4 6 18M18 6l1.4-1.4"/>',
    'i-moon': '<path d="M20 14.5A8 8 0 1 1 9.5 4a6.5 6.5 0 0 0 10.5 10.5Z"/>',
    'i-phone': '<path d="M5.5 4h3l1.5 4-2 1.3a11 11 0 0 0 6.7 6.7l1.3-2 4 1.5v3a1 1 0 0 1-1 1A15.5 15.5 0 0 1 4.5 5a1 1 0 0 1 1-1Z"/>',
    'i-plus': '<path d="M12 5v14M5 12h14"/>',
    'i-shield': '<path d="M12 3 4.5 6v5.5c0 4.5 3.2 8.2 7.5 9.5 4.3-1.3 7.5-5 7.5-9.5V6Z"/><path d="m9 12 2 2 4-4"/>',
    'i-power': '<path d="M12 3.5V11"/><path d="M6.6 6.8a7.5 7.5 0 1 0 10.8 0"/>',
    'i-feedoff': '<path d="M3 12h3.5l2-4.5M11.2 7.3 14.5 18l2.5-6h4"/><path d="M3.5 3.5l17 17"/>',
    'i-coins': '<ellipse cx="9" cy="7" rx="5.5" ry="2.75"/><path d="M3.5 7v4.5c0 1.5 2.5 2.75 5.5 2.75s5.5-1.25 5.5-2.75V7"/><path d="M9.5 16.8c.9.3 2 .45 3.2.45 3 0 5.5-1.25 5.5-2.75V10c0-1.4-2.1-2.5-4.8-2.7"/>',
    'i-list': '<path d="M10 6.5h10M10 12h10M10 17.5h10"/><path d="m3.8 6.5 1.2 1.2 2.2-2.4M3.8 12l1.2 1.2 2.2-2.4M3.8 17.5l1.2 1.2 2.2-2.4"/>',
    'i-info': '<circle cx="12" cy="12" r="8.5"/><path d="M12 11v5.5"/><path d="M12 7.7v.1"/>',
    'i-external': '<path d="M14 4h6v6M20 4l-8.5 8.5M18 14v4.5a1.5 1.5 0 0 1-1.5 1.5h-11A1.5 1.5 0 0 1 4 18.5v-11A1.5 1.5 0 0 1 5.5 6H10"/>',
    'i-user': '<circle cx="12" cy="8.5" r="4"/><path d="M4.5 20.5a7.5 7.5 0 0 1 15 0"/>',
    'i-chart': '<path d="M3.5 3.5v17h17"/><path d="m7.5 14.5 4-4 3 3 5.5-6.5"/>',
    'i-book': '<path d="M5 5a1.5 1.5 0 0 1 1.5-1.5H19v14H6.5A1.5 1.5 0 0 0 5 19Z"/><path d="M5 19a1.5 1.5 0 0 0 1.5 1.5H19v-3"/>',
    'i-layers': '<path d="m12 3.5 8.5 4.5-8.5 4.5L3.5 8Z"/><path d="m3.5 12.5 8.5 4.5 8.5-4.5"/>',
    'i-receipt': '<path d="M6 3.5h12v17l-3-2-3 2-3-2-3 2Z"/><path d="M9 8.5h6M9 12.5h6"/>',
    'i-bank': '<path d="M3 9.5 12 4l9 5.5"/><path d="M5.5 10v7.5M10 10v7.5M14 10v7.5M18.5 10v7.5M3.5 20h17"/>',
    'i-lock': '<rect x="5" y="10.5" width="14" height="10" rx="2"/><path d="M8.5 10.5V7.5a3.5 3.5 0 0 1 7 0v3"/>',
    'i-target': '<circle cx="12" cy="12" r="8.5"/><circle cx="12" cy="12" r="4.5"/><circle cx="12" cy="12" r=".8"/>',
    'i-flag': '<path d="M5.5 21V4M5.5 4h11l-2 4 2 4h-11"/>',
    'i-swap': '<path d="M7 4 3.5 7.5 7 11M3.5 7.5h13M17 13l3.5 3.5L17 20M20.5 16.5h-13"/>',
    'i-bolt': '<path d="M13 2.5 4.5 13.5H12l-1 8 8.5-11H12l1-8Z"/>',
    'i-send': '<path d="M5 12h13M13 6l6 6-6 6"/>'
  };
  let s = '<svg xmlns="http://www.w3.org/2000/svg" style="position:absolute;width:0;height:0;overflow:hidden" aria-hidden="true">';
  for (const k in P) s += '<symbol id="' + k + '" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">' + P[k] + '</symbol>';
  s += '</svg>';
  document.body.insertAdjacentHTML('afterbegin', s);
})();
