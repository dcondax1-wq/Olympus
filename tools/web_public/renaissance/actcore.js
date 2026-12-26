/* OBSIDIAN 2.0 Activity Center core (PROJECT ASCEND 2026-12-09): ONE feed of meaningful events, built only from files the site already
 * publishes, never invented:
 *   trades     trading/trades.json rows with src "live" (the PC's real MFFU trades; backtest + paper rows are left out) + the PC's newest
 *              trades from its live report (ren-live.js model.trades). Their $ are on MFFU sim / eval accounts: labeled, never cash.
 *   money      money/truth.json: payouts that reached the bank, confirmed eval purchases, draft expenses waiting for the owner.
 *   decisions  business/decisions.json: open questions (waiting on the owner) and answered ones.
 *   research   research/hub.json: live / waiting for a decision / lead / tested and rejected.
 *   watch      nq/updates.json: Claude's watch problems ("warn") and fixes ("fixed:*"); site-file freshness lines (feed:*) are technical
 *              and stay in diagnostics (nq/pchealth.html), like the account status lines that are not events.
 *   calendar   ren-live.js model.events (high-impact news, the 7-day rule deadlines) and the PC verdict (bot down = a problem now).
 * build() is pure (node tests); filter() applies the page's four filters. Text only: the page writes it with textContent. */

const isObj = (x) => !!x && typeof x === 'object' && !Array.isArray(x);
const arr = (x) => (Array.isArray(x) ? x : []);
const num = (v) => (typeof v === 'number' && Number.isFinite(v) ? v : null);
export const DEPTS = { home: 'Home', nq: 'Trading', planner: 'Planner', mercury: 'Agency', jarvis: 'JARVIS' };
export const STATUS = { done: 'Done', waiting: 'Waiting on you', upcoming: 'Coming up', problem: 'Problem' };

const tOfDay = (d, hhmm) => { const m = /^(\d{4})-(\d\d)-(\d\d)/.exec(String(d || '')); if (!m) return null; const [h, mi] = String(hhmm || '12:00').split(':').map(Number); return Date.UTC(+m[1], +m[2] - 1, +m[3], (h || 12) + 5, mi || 0) / 1000; };   // ET ~ UTC-5
const usd = (v, sign) => { const n = num(v); if (n == null) return ''; const a = Math.abs(n); return (n < 0 ? '−' : sign && n > 0 ? '+' : '') + '$' + (Math.round(a) === a || a >= 1000 ? Math.round(a).toLocaleString('en-US') : a.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })); };
const EXIT = { TARGET: 'target hit', STOP: 'stopped out', BE: 'break-even', EOD: 'flat by the close', FLAT: 'flat by the close', TIME: 'time exit', MANUAL: 'closed by hand', HAND: 'closed by hand' };
/** a long question ends at a word, with the dots, never in the middle of one */
const cutW = (s, n) => { const t = String(s || ''); return t.length > n ? t.slice(0, n - 1).replace(/\s+\S*$/, '').replace(/[\s,;:(]+$/, '') + '…' : t; };
/** a published account label, never an account id: "Account acctb25k_2x" -> "an account" */
const acctName = (s) => { const n = String(s || ''); return !n || /^account\b/i.test(n) || /\d{4,}/.test(n) || /_/.test(n) ? '' : n; };

/** how most of a signal's accounts closed (one stop moved by hand and four hand closes = "closed by hand") */
const kind = (L) => { const n = {}; for (const r of L) { const k = /MOVED/i.test(r.k) ? 'HAND' : String(r.k || '').toUpperCase().replace(/ .*$/, ''); n[k] = (n[k] || 0) + 1; } return Object.keys(n).sort((a, b) => n[b] - n[a])[0]; };

export function build(src, M, nowS) {
  const S = isObj(src) ? src : {}, m = isObj(M) ? M : {}, now = num(nowS) || Date.now() / 1000, out = [];
  const add = (x) => { if (x && x.t && x.title) out.push(x); };
  /* trades: the published live rows + the PC's newest (deduped by day + $) */
  const seen = new Set();
  const tr = arr(isObj(S.trades) ? S.trades.trades : null).filter((x) => isObj(x) && x.src === 'live' && num(x.usd) != null), sig = new Map();
  // one signal copied to several accounts = one line with its real total ("-$297 on 3 accounts"), never one account's share as the whole
  for (const x of tr) {
    const t = num(x.t) || num(x.xt); if (!t) continue; const k = `${x.bot}|${x.side}|${Math.floor(t / 60)}`; seen.add(`${String(x.day)}|${Math.round(num(x.usd))}`);
    if (!sig.has(k)) sig.set(k, []); sig.get(k).push(x);
  }
  for (const L of sig.values()) {
    const x = L[0], t = num(x.xt) || num(x.t), u = Math.round(L.reduce((a, r) => a + num(r.usd), 0) * 100) / 100;
    const who = String(x.bot || '') === 'LIT' ? 'Zlarior' : String(x.bot || 'Bot'), acct = acctName(x.an);
    add({ t, dept: 'nq', kind: 'trade', status: 'done', imp: 2, win: u > 0, sim: true, usd: u,
      title: `${who} ${String(x.side || '').toLowerCase()} · ${EXIT[kind(L)] || 'closed'}`,
      sub: `${Math.abs(u) < 0.5 ? '$0' : usd(u, true)} on ${L.length > 1 ? L.length + ' MFFU sim / eval accounts' : `${acct ? 'the ' + acct : 'an'} MFFU sim / eval account`} · not cash`, href: '../journal/' });
  }
  for (const x of arr(m.trades)) {
    if (!isObj(x) || x.open || num(x.usd) == null || !num(x.t)) continue;
    const day = new Intl.DateTimeFormat('en-CA', { timeZone: 'America/New_York' }).format(new Date(x.t * 1000)), k = `${day}|${Math.round(x.usd)}`;
    if (seen.has(k)) continue; seen.add(k);
    add({ t: x.t, dept: 'nq', kind: 'trade', status: 'done', imp: 2, win: x.usd > 0, sim: true, usd: x.usd,
      title: `${x.bot === 'lit' ? 'Zlarior' : x.who || 'Bot'} ${x.side || ''} · ${x.how || 'closed'}`.replace(/\s+/g, ' '), sub: `${usd(x.usd, true)} on an MFFU sim / eval account · not cash`, href: 'trading.html' });
  }
  /* money (real) */
  const T = isObj(m.src) && isObj(m.src.money) ? m.src.money : isObj(S.money) ? S.money : {};
  for (const p of arr(isObj(T.realized) ? T.realized.items : null)) if (isObj(p)) {
    const v = num(p.received_usd) ?? num(p.usd); add({ t: tOfDay(p.date || p.received), dept: 'home', kind: 'payout', status: 'done', imp: 3, win: true, usd: v, title: `Payout reached your bank: ${usd(v)}`, sub: String(p.note || p.firm || 'MFFU payout').slice(0, 90), href: 'money.html' });
  }
  for (const e of arr(isObj(T.spent) ? T.spent.items : null)) if (isObj(e)) add({ t: tOfDay(e.date), dept: 'home', kind: 'expense', status: 'done', imp: 1, usd: num(e.usd), title: `Business cost: ${String(e.what || 'purchase')}`, sub: `${usd(e.usd)} · invested in the business (confirmed)`, href: 'money.html' });
  for (const e of arr(isObj(T.spent) ? T.spent.drafts : null)) if (isObj(e)) add({ t: tOfDay(e.date), dept: 'home', kind: 'expense', status: 'waiting', imp: 2, usd: num(e.usd), title: `Confirm this expense: ${String(e.what || 'purchase')}`, sub: `${usd(e.usd)} · draft, not in any total until you say yes`, href: '../ledger/' });
  /* decisions */
  const D = isObj(m.src) && isObj(m.src.dec) ? m.src.dec : isObj(S.dec) ? S.dec : {};
  for (const d of arr(D.items)) {
    if (!isObj(d) || !d.question) continue; const st = String(d.status || 'open');
    if (st === 'open') add({ t: tOfDay(d.added) || tOfDay(D.updated), dept: 'jarvis', kind: 'decision', status: 'waiting', imp: (num(d.usd_month) || 0) >= 100 ? 3 : 2, title: cutW(d.question, 140),
      sub: d.recommend ? `Claude's research says ${String(d.recommend).toUpperCase()}${num(d.usd_month) != null ? ` · about ${usd(d.usd_month)} a month (estimate)` : ''}` : 'Waiting for your yes / no', href: '../business/plan.html#decide' });
    else if (/^(yes|no|done)$/.test(st) && d.answered) add({ t: tOfDay(String(d.answered).slice(0, 10)), dept: 'jarvis', kind: 'decision', status: 'done', imp: 1, title: `Decided (${st}): ${cutW(d.question, 110)}`, sub: 'From the Decide cards', href: '../business/plan.html#decide' });
  }
  /* research */
  const RW = { live: ['Live now', 3, 'done'], decide: ['Research finished, needs your decision', 2, 'waiting'], lead: ['Research lead', 1, 'done'], rejected: ['Tested and rejected', 1, 'done'] };
  for (const r of arr(isObj(S.hub) ? S.hub.items : null)) {
    if (!isObj(r) || !RW[r.status]) continue; const w = RW[r.status];
    add({ t: tOfDay(r.date), dept: r.family === 'kalshi' ? 'jarvis' : 'nq', kind: 'research', status: w[2], imp: w[1], title: `${w[0]}: ${cutW(r.title, 110)}`, sub: cutW(r.summary, 140),
      /* 12-18 (owner: no way into an old screen): a decision opens Decide, the rest the Research galaxy (Data's research hub), never ../world/ or the retired lab */
      href: r.status === 'decide' ? '../business/plan.html#decide' : 'hubs/brain.html' });
  }
  /* Claude's watch: problems and fixes (technical freshness lines stay in diagnostics) */
  for (const u of arr(isObj(S.updates) ? S.updates.items : null)) {
    if (!isObj(u) || !num(u.t)) continue; const k = String(u.k || '');
    if (/^(fixed:)?feed:|^pc$|^acct:|^watch$|^k7$/.test(k)) continue;   // k7: the calendar below carries the 7-day deadlines, dated by the deadline
    if (/^fixed:/.test(k)) add({ t: u.t, dept: 'nq', kind: 'fix', status: 'done', imp: 2, title: cutW(u.txt, 140), sub: 'Claude fixed it', href: '../nq/pchealth.html' });
    else if (u.lvl === 'warn' || u.lvl === 'bad') add({ t: u.t, dept: 'nq', kind: 'error', status: 'problem', imp: 3, title: cutW(u.txt, 140), sub: "Claude's watch", href: '../nq/pchealth.html' });
  }
  /* the PC right now + the calendar */
  if (isObj(m.pc) && m.pc.state === 'down' && !m.pc.planned) add({ t: now, dept: 'nq', kind: 'error', status: 'problem', imp: 3, title: m.pc.label || 'Bot down', sub: m.pc.sub || '', href: 'trading.html' });
  for (const e of arr(m.events)) if (isObj(e)) add({ t: tOfDay(e.date, e.time), dept: e.kind === 'own' ? 'nq' : 'planner', kind: e.kind === 'own' ? 'deadline' : 'event', status: 'upcoming', imp: e.kind === 'own' ? 3 : 2, title: e.title, sub: `${e.dayWord || ''} · ${e.at || ''}${e.kind === 'own' ? '' : ' · high-impact news'}`.replace(/^ · /, ''), href: 'planner.html' });
  return out.sort((a, b) => b.t - a.t);
}

/** f = { dept: 'all'|id, imp: 'all'|'high'|'normal', when: 'all'|'today'|'7d'|'30d', status: 'all'|id } */
export function filter(items, f, nowS) {
  const F = isObj(f) ? f : {}, now = num(nowS) || Date.now() / 1000, span = { today: 86400, '7d': 7 * 86400, '30d': 30 * 86400 }[F.when];
  return arr(items).filter((x) => (!F.dept || F.dept === 'all' || x.dept === F.dept)
    && (!F.imp || F.imp === 'all' || (F.imp === 'high' ? x.imp >= 3 : x.imp >= 2))
    && (!F.status || F.status === 'all' || x.status === F.status)
    && (!span || (x.status === 'upcoming' ? x.t - now <= span : now - x.t <= span)));
}

/** real wins only: payouts, winning live trades (sim, labeled), strategies that went live; newest first */
export function wins(items, nowS, days) {
  const now = num(nowS) || Date.now() / 1000;
  return arr(items).filter((x) => x.status !== 'upcoming' && now - x.t <= (days || 30) * 86400 && (x.kind === 'payout' || (x.kind === 'trade' && x.win) || (x.kind === 'research' && /^Live now/.test(x.title))));
}

/* ------------------------------------------------------------------ network (never throws) */
const ROOT = typeof import.meta !== 'undefined' && import.meta.url ? new URL('../', import.meta.url).href : '../';
async function getJSON(path) {
  try { const r = await fetch(ROOT + path + '?t=' + Math.floor(Date.now() / 60000), { cache: 'no-store' }); return r.ok ? await r.json() : null; } catch (e) { return null; }
}
export async function load() {
  const [trades, updates, hub] = await Promise.all([getJSON('trading/trades.json'), getJSON('nq/updates.json'), getJSON('research/hub.json')]);
  return { trades, updates, hub };
}

const etDay = (t) => new Intl.DateTimeFormat('en-CA', { timeZone: 'America/New_York' }).format(new Date(t * 1000));
const dayGap = (a, b) => Math.round((Date.parse(etDay(b) + 'T12:00:00Z') - Date.parse(etDay(a) + 'T12:00:00Z')) / 864e5);   // calendar days in New York, as the day headings count them
const ago = (s) => (s < 3600 ? `${Math.max(1, Math.round(s / 60))} min ago` : s < 86400 ? `${Math.round(s / 3600)} h ago` : `${Math.round(s / 86400)} d ago`);
export function when(t, nowS) {
  const now = num(nowS) || Date.now() / 1000, d = t - now;
  if (d > 3600) return d < 86400 ? `in ${Math.round(d / 3600)} h` : `in ${dayGap(now, t)} d`;
  if (d > -60) return 'now';
  return -d < 86400 ? ago(-d) : `${Math.max(1, dayGap(t, now))} d ago`;
}
