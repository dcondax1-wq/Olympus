// EVAL ECONOMICS page (day-evalroi 2026-11-27). Rules in roicore.js (pure, node-tested); this file fetches and draws.
// Reads ./roi.json (tools/roi_build.py) and the PC's public status post (../pc_feed.js) for the payouts paid so far. Text only through
// textContent. Sends nothing, stores nothing.
import * as C from './roicore.js?v=1e6';

const $ = (id) => document.getElementById(id);
const S = { roi: null, lite: null, ready: false };
const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = String(text); return e; };

async function getJSON(url) { try { const r = await fetch(url, { cache: 'no-cache' }); return r.ok ? await r.json() : null; } catch (_) { return null; } }
async function getPost() {
  const F = window.NQ_FEED;
  if (F && F.cached) { const c = F.cached(); if (c) return c; }
  const P = window.PC_FEED;
  if (!P || !P.fetchLatest) return null;
  try { return await Promise.race([P.fetchLatest({ feedUrl: new URL('../status_feed.json', import.meta.url).href }), new Promise((r) => setTimeout(() => r(null), 15000))]); } catch (_) { return null; }
}

// e6-walk (lead 12-03): accounts held + how many are FUNDED (an eval uses no sim-funded slot); neutral words, never "every slot is in use"
function holdText(M) {
  const n = M.held || (M.spent && M.spent.items.length) || 0;
  return n ? `You hold ${n} account${n === 1 ? '' : 's'}${M.funded != null ? ` (${M.funded} funded)` : ''}.` : 'You hold your accounts.';
}

function render() {
  const M = C.model(S.roi, S.lite);
  const best = $('best'); best.textContent = '';
  if (M.best && M.best.line) best.append(el('p', 'rb-k', 'Next eval'), el('p', 'rb-line', String(M.best.head || 'Buy no eval now')), el('p', 'rb-card', `${holdText(M)} ${M.best.line}`));
  else best.appendChild(el('p', 'rb-line', `${holdText(M)} Buy no eval now.`));
  const so = $('sofar'); so.textContent = '';
  const cell = (k, v, cls) => { const d = el('div', 'sf-cell'); d.append(el('span', null, k), el('b', cls || null, v)); return d; };
  so.append(cell(M.spent && M.spent.items.length ? `Spent on today's ${M.spent.items.length} account${M.spent.items.length === 1 ? '' : 's'}` : 'Spent on your accounts', M.spent ? M.spent.text : 'not recorded'), cell('Paid to you so far', M.earnedText, M.earned.usd > 0 ? 'ok' : ''),
    cell('Net so far', M.net ? `${C.usd(M.net.lo, true)}${M.net.hi !== M.net.lo ? ' to ' + C.usd(M.net.hi, true) : ''}` : '-', M.net && M.net.hi > 0 ? 'ok' : 'bad'));
  const list = $('plans'); list.textContent = '';
  for (const r of M.rows) {
    const a = el('article', 'rp ' + r.lvl); a.id = 'roi-' + r.key;
    const h = el('div', 'rp-head'); h.append(el('h2', null, r.name), el('b', 'rp-price', r.priceText));
    a.appendChild(h);
    const big = el('div', 'rp-big');
    const b1 = el('div', 'rp-per'); b1.append(el('b', null, r.oldText), el('span', null, 'back per $1, market like 2021-25'));
    const b2 = el('div', 'rp-per'); b2.append(el('b', null, r.mixText), el('span', null, 'back per $1, 1 week in 10 like 2026'));
    big.append(b1, b2); a.appendChild(big);
    const ul = el('ul', 'rp-lines'); for (const l of r.lines) ul.appendChild(el('li', null, l)); a.appendChild(ul);
    a.append(el('p', 'rp-slot' + (r.free ? ' free' : ''), r.slot), el('p', 'rp-verdict', r.verdict));
    list.appendChild(a);
  }
  $('caveat').textContent = M.caveat;
  $('src').textContent = `From ${M.src}, ${M.made}. Your real prices, never list prices. Simulated, not a promise.`;
  S.ready = true;
}

async function load() {
  const [roi, lite] = await Promise.all([getJSON('./roi.json'), getPost()]);
  S.roi = roi; S.lite = lite;
  render();
}
window.NQ_ROI = { S, ready: () => S.ready };
load().catch(() => { try { render(); } catch (_) { /* nothing */ } });
