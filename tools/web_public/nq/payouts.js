// PAYOUT TRACKER page (h6-payouts 2026-12-02). Model in payoutscore.js (pure, node-tested); this file fetches (GET) and draws.
// Text only through textContent. Sends nothing, stores nothing. day-1218-themes: with no PC post at all (a fresh phone while the PC is off past
// ntfy's 12 h), the page is built from the last PC report the site published (../board/board.json, payoutscore.js fromBoard), labelled with its time.
import * as C from './payoutscore.js?v=5';
import { idleText } from './payready.js?v=10';   // find-site-tradeby: the same 7-day words as the payout card

const $ = (id) => document.getElementById(id);
const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = String(text); return e; };
const AT = (() => { try { const q = new URLSearchParams(location.search).get('at'), t = q ? Date.parse(q) : NaN; return Number.isFinite(t) ? t : null; } catch (_) { return null; } })();
const today = () => { try { return new Date(AT != null ? AT : Date.now()).toLocaleDateString('en-CA', { timeZone: 'America/New_York' }); } catch (_) { return new Date().toISOString().slice(0, 10); } };
const nice = (d) => { const t = Date.parse((d || '') + 'T12:00:00Z'); return Number.isNaN(t) ? '–' : new Date(t).toLocaleDateString('en-US', { timeZone: 'UTC', weekday: 'short', month: 'short', day: 'numeric' }); };
const S = { post: null, board: null, review: null, moved: false, lite: null, biz: null, key: '', snap: null };
// the time of the last PC report, as the owner reads it (New York time): 'Dec 17, 7:56 PM'
const when = (t) => { try { return new Date(t * 1000).toLocaleString('en-US', { timeZone: 'America/New_York', month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit' }); } catch (_) { return new Date(t * 1000).toISOString().slice(0, 16).replace('T', ' '); } };
const VERDICT = { ready: ['REQUEST NOW', 'ok'], allowed: ['ALLOWED (plan waits)', 'warn'], not_yet: ['NOT YET', 'wait'], lost: ['LOST', 'bad'], graduated: ['5 DONE: LIVE', 'ok'], no_data: ['NO DATA', 'bad'], no_coach: ['NO COACH', 'bad'], check: ['CHECK ON MFFU', 'warn'] };

function stat(box, k, v, cls) { const d = el('div', 'po-st'); d.append(el('span', null, k), el('b', cls || '', v)); box.append(d); }
function bar(frac, label) {
  const w = el('div', 'po-bar'); w.setAttribute('role', 'progressbar'); w.setAttribute('aria-valuemin', '0'); w.setAttribute('aria-valuemax', '100');
  const pct = frac == null ? 0 : Math.round(frac * 100); w.setAttribute('aria-valuenow', String(pct)); w.setAttribute('aria-label', label);
  const f = el('i'); f.style.width = pct + '%'; w.append(f); return w;
}

// t-accounts 12-25: the same gauge and the same numbers as the MFFU center (../renaissance/hqcore.js); the details sit under it
const HQ = window.HQ_CORE, GA = window.ACCT_GAUGE;
let hq = null, mv = false;
function gauge(id, i) { const a = hq && hq.accounts.find((x) => x.slug === HQ.slugOf(id)); return a ? GA.card(a, hq.now, { bare: true, move: mv, i }) : null; }
const open = new Set();
function fold(id, title) { const d = el('details', 'ac-all'); d.append(el('summary', null, title)); d.open = open.has(id); d.addEventListener('toggle', () => { if (d.open) open.add(id); else open.delete(id); }); return d; }

function fundedCard(f, i) {
  const card = el('article', 'po-card'); card.id = 'f-' + f.id;
  const [vw, vl] = VERDICT[f.verdict] || ['–', 'wait'];
  const head = el('div', 'po-head'); head.append(el('h3', null, f.name), el('span', 'po-pill ' + vl, vw)); card.append(head);
  card.append(el('p', 'po-sub', `${f.plan}${f.src === 'nt' ? ' · NT numbers' : ''}`));
  if (f.profit == null && !f.why) { card.append(el('p', 'po-why', 'The PC has not sent this account yet.')); return card; }
  const box = el('div', 'po-stats');
  stat(box, 'Profit (MFFU)', C.usd(f.profit), f.profit > 0 ? 'up' : f.profit < 0 ? 'dn' : '');
  stat(box, 'Buffer', C.usd(f.buffer));
  stat(box, f.first_at_min ? 'Payout line (1st, min)' : 'Payout line', C.usd(f.line));
  stat(box, 'Can ask now', C.usd(f.request || 0), f.request > 0 ? 'up' : '');
  stat(box, 'To you', f.request > 0 ? `${C.usd(f.to_you)} (${Math.round(f.split * 100)}%)` : '–');
  stat(box, 'Earliest request', f.earliest ? nice(f.earliest) : f.snap ? '–' : 'after the 1st trade');
  stat(box, 'Best day / cycle', f.cons == null ? (f.cons_rule === 'no consistency rule' ? 'no rule' : '–') : `${f.cons}%`, f.cons == null ? '' : f.cons_ok ? 'up' : 'dn');
  stat(box, 'Days this cycle', f.days == null ? '–' : f.days_need ? f.days_min ? `${f.days}+ (${f.days_need} needed)` : `${f.days} of ${f.days_need}` : String(f.days), f.days_need && f.days >= f.days_need ? 'up' : '');
  stat(box, 'Payouts left', f.payouts_left == null ? '–' : `${f.payouts_left} of 5`);
  const g = gauge(f.id, i), more = fold(card.id, 'Every number'); if (g) card.append(g);
  if (f.sentence) (g && f.verdict === 'not_yet' ? more : card).append(el('p', 'po-say', f.sentence));   // the gauge already says how much more
  card.append(more); more.append(box);
  if (f.profit != null && f.line) more.append(bar(Math.max(0, Math.min(1, f.profit / f.line)), `Profit toward the payout line: ${C.usd(f.profit)} of ${C.usd(f.line)}`),
    el('p', 'po-barl', `${C.usd(f.profit)} of the ${C.usd(f.line)} line${f.profit < f.line ? ` · ${C.usd(f.line - f.profit)} to go` : ' · over the line'}`));
  if (f.why && f.why.length) { const ul = el('ul', 'po-why'); f.why.slice(0, 4).forEach((w) => ul.append(el('li', null, w))); more.append(ul); }
  const it = idleText(f.trade_by, f.idle_days, nice); if (it) more.append(el('p', 'po-sub' + (it.warn ? ' warn' : ''), it.text));   // find-site-tradeby
  if (f.note) more.append(el('p', 'po-sub', f.note));
  if (f.missing && f.missing.length) more.append(el('p', 'po-sub warn', (f.snap ? 'Not in the last PC report: ' : 'The PC has not sent: ') + f.missing.join(', ')));
  const h = f.history || { n: 0, list: [] };
  const hb = el('div', 'po-hist'); hb.append(el('h4', null, 'Payout history'));
  hb.append(el('p', 'po-sub', h.n ? `${h.n} payout${h.n === 1 ? '' : 's'} taken${h.paid ? ` · ${C.usd(h.paid)} paid to you` : ''}` : 'No payout requested yet.'));
  for (const x of h.list) { const r = el('div', 'po-hrow'); r.append(el('span', null, nice(x.day)), el('span', 'po-sub', x.note), el('b', 'up', C.usd(x.usd))); hb.append(r); }
  more.append(hb);
  return card;
}

function evalCard(v, i) {
  const card = el('article', 'po-card'); card.id = 'e-' + v.id;
  const g = gauge(v.id, i), pct = g && !v.passed && v.to_pass != null;
  const head = el('div', 'po-head'); head.append(el('h3', null, v.name), pct ? el('span', 'po-pill wait', `${Math.round((v.progress || 0) * 100)}%`) : el('span', 'po-pill ' + (v.passed ? 'ok' : 'wait'), v.passed ? 'TARGET HIT' : v.to_pass == null ? 'NO DATA' : `${C.usd(v.to_pass)} to pass`)); card.append(head);
  card.append(el('p', 'po-sub', `${v.plan} eval${v.src === 'nt' ? ' · NT numbers' : ''}`));
  const more = fold(card.id, 'Every number'); if (g) card.append(g);
  card.append(more);
  more.append(bar(v.progress, `Progress to the pass: ${v.progress == null ? 'unknown' : Math.round(v.progress * 100) + '%'}`));
  more.append(el('p', 'po-barl', v.profit == null ? 'The PC has not sent the balance yet.' : `${C.usd(v.profit)} of ${C.usd(v.target_profit)} (${Math.round((v.progress || 0) * 100)}%)`));
  const box = el('div', 'po-stats');
  stat(box, 'Days traded', v.days == null ? '–' : `${v.days} (min ${v.days_need})`, v.days != null && v.days >= v.days_need ? 'up' : '');
  if (v.cons) stat(box, 'Best day (max 30%)', `${v.cons.pct}%`, v.cons.ok ? 'up' : 'dn');
  if (v.cons) stat(box, 'Biggest day allowed', C.usd(v.cons.cap));
  more.append(box);
  return card;
}

function render() {
  const coach = window.PAYOUT_COACH;
  const now = (AT != null ? AT : Date.now()) / 1000;
  hq = HQ ? HQ.context({ lite: S.post, board: S.board, review: S.review }, now) : null;
  const M = C.model(S.lite, S.biz, coach, today());
  mv = !!(!S.moved && hq && hq.accounts.length && M.funded.length + M.evals.length && GA.mayMove('payouts')); if (mv) S.moved = true;
  const chip = $('src'), app = $('app');
  const any = M.funded.length + M.evals.length;
  chip.textContent = S.snap ? 'Last PC report ' + when(S.snap) : S.lite ? (any ? 'PC post read' : 'PC post: no accounts') : 'Waiting for the PC';
  chip.dataset.level = S.lite && any && !S.snap ? 'ok' : 'warn';
  app.dataset.state = S.lite ? (any ? (S.snap ? 'snap' : 'ready') : 'empty') : app.dataset.state;
  const hero = $('hero'); hero.textContent = '';
  // the one thing first: how far the next payout is, and what of it lands
  const nx = M.funded.filter((f) => f.profit != null && f.line).sort((a, b) => (a.line - a.profit) - (b.line - b.profit))[0];
  if (nx) {
    const go = Math.max(0, nx.line - nx.profit), ask = nx.request > 0 ? nx.request : nx.line - nx.buffer, w = el('div', 'ag-lead po-next');
    w.append(el('b', null, nx.request > 0 ? `${C.usd(ask)} to ask for now` : go > 0 ? `${C.usd(go)} to the next payout` : 'Over the payout line'),
      el('span', null, `${nx.name}: ${C.usd(ask)} at ${C.usd(nx.line)} of profit, ${C.usd(ask * nx.split)} of it yours`));
    hero.append(w);
  }
  const box = el('div', 'po-stats');
  stat(box, 'Ask for now', S.snap && M.funded.some((f) => f.verdict === 'check') ? '–' : C.usd(M.ready_usd), M.ready_usd > 0 ? 'up' : '');
  stat(box, 'Paid to you', M.paid ? C.usd(M.paid) : '$0');
  { const e = M.evals[0], ok = e && e.to_pass != null; stat(box, ok ? `Closest pass, ${e.name}` : 'Closest pass', ok ? C.usd(e.to_pass) : '–'); }
  hero.append(box);
  if (S.snap) hero.append(el('p', 'po-sub warn', `The bot is off: last PC report, ${when(S.snap)}. ${fileLine(M)}`));
  const F = $('funded'), V = $('evals'); F.textContent = ''; V.textContent = '';
  if (!M.funded.length) F.append(el('p', 'po-sub', S.lite ? `No funded account in the ${S.snap ? 'last PC report' : 'PC post'}.` : 'Waiting for the PC post…'));
  M.funded.forEach((f, i) => F.append(fundedCard(withFile(f), i)));
  if (!M.evals.length) V.append(el('p', 'po-sub', S.lite ? `No eval in the ${S.snap ? 'last PC report' : 'PC post'}.` : 'Waiting for the PC post…'));
  M.evals.forEach((v, i) => V.append(evalCard(v, i + M.funded.length)));
}

/** the last report carries no days and no best day: the trades on file do (ATLAS, trading/trades.json) */
function withFile(f) {
  const a = S.biz && (S.biz.accounts || []).find((x) => x.key === 'atlas' && x.funded && x.funded.as_of), t = a && f.snap && f.name === a.name ? C.onFile(S.trades, a.funded.as_of) : null;
  if (!t || !(f.profit > 0)) return f;
  const cons = Math.round(100 * t.best_day / f.profit);
  return { ...f, days: t.days, days_min: true, cons, cons_ok: cons <= 50, missing: (f.missing || []).filter((x) => x !== 'days traded this cycle' && x !== 'the best day') };
}
/** the 50% rule from the trades on file while the PC is silent: the one fact that can move the payout line */
function fileLine(M) {
  const a = S.biz && (S.biz.accounts || []).find((x) => x.key === 'atlas' && x.funded && x.funded.as_of), f = a && M.funded.length ? C.onFile(S.trades, a.funded.as_of) : null;
  if (!f) return 'Days this cycle and the best day come with its next post.';
  const line = M.funded[0].line_min;
  return `${M.funded[0].name}: at least ${f.days} days traded since it was funded, so the 2-day and 48-hour rules are met. Best day ${C.usd(f.best_day)} (${nice(f.best_on)}): MFFU wants it at half the profit or less, so the first payout opens at ${C.usd(Math.max(line, f.need))}, not before.`;
}
function onPost(p) {
  if (!p || typeof p !== 'object') return;
  const key = JSON.stringify([p.t, p.mf && p.mf.t, p.nt && p.nt.t]);
  if (key === S.key) return;
  S.key = key; S.post = p;
  // a stopped bot posts its PAPER twin's balance ($50,012 while the 50K held $51,238): then the last real report is shown, never the paper one
  if (HQ && HQ.paperPost(p)) { snapNow(); return; }
  S.lite = p; S.snap = null; render();
}
function snapNow() {
  const snap = S.board ? C.fromBoard(S.board, (AT != null ? AT : Date.now()) / 1000) : null;
  if (snap) { S.lite = snap; S.snap = snap.t; }
  render();
}

async function start() {
  render();
  const get = async (u) => { try { const r = await fetch(u, { cache: 'no-cache' }); return r.ok ? await r.json() : null; } catch (_) { return null; } };
  [S.biz, S.board, S.review, S.trades] = await Promise.all([get('../business/accounts.json'), get('../board/board.json'), get('./week_review.json'), get('../trading/trades.json')]);
  render();
  const F = window.NQ_FEED;
  try { if (F && F.on) F.on(onPost); if (F && F.latest) onPost(await F.latest()); } catch (_) { /* keeps the waiting line */ }
  if (!S.lite) snapNow();            // no post kept or in the feed: the last PC report the site published, if it holds real numbers
  if (!S.lite) $('app').dataset.state = 'empty';
  render();
}
start();
