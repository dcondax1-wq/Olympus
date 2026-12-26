// ATLAS Research: the NQ 5-minute bars this site already has. nq/chartdata.js does the fetching and tells the truth about age (the owner's private link to
// his PC when this phone has it; the PC's public candles, never newer than 10 minutes; else the last recorded session). Nothing is invented: no bars = null.
//   feed.subscribe(fn)      fn(state): {mode:'live'|'delayed'|'last', words, day, bars:[{t,o,h,l,c,v}], last, levels...}   t = New York wall time (unix style)
//   feed.quote(state)       {last, chg, pct, high, low, mode, words, day}     change = against the close of the session before
//   feed.history(n)         the last n recorded sessions (max 24) as one list of 5-minute bars, oldest first
//   feed.days()  ·  feed.session(day)  ·  feed.resample(bars, minutes)  ·  feed.sessionNow()
const PUBLIC_PRICES = 'delayed';                  // 'delayed' = the PC's public candles, 10 minutes old or more · 'off' = recorded sessions only
const BASE = new URL('../../nq/', import.meta.url).href;
const subs = new Set(), files = new Map();
let D = null, state = null, prevClose = null;
const CD = () => window.ChartData || null;

function start() {
  if (D || !CD()) return; D = CD().create({ base: BASE, publicPrices: PUBLIC_PRICES });
  D.subscribe(async (s, why) => { const fresh = !state || state.day !== s.day; state = s; if (fresh) prevClose = await closeBefore(s.day); if (why === 'age' && !fresh && state !== s) return; subs.forEach((f) => { try { f(state, why); } catch (e) { console.error(e); } }); });
  D.start();
}
export function subscribe(fn) { subs.add(fn); if (state) fn(state, 'reset'); start(); if (!CD()) addEventListener('DOMContentLoaded', start, { once: true }); return () => subs.delete(fn); }
export const now = () => state;
async function json(name) { if (!files.has(name)) { const p = fetch(BASE + name, { cache: 'no-cache' }).then((r) => (r.ok ? r.json() : null)).catch(() => null); files.set(name, p); p.then((j) => { if (!j) files.delete(name); }); } return files.get(name); }
export async function days() { const j = await json('replay/index.json'); return ((j && j.days) || []).map((d) => d.day).sort(); }
export async function session(day) { const j = await json('replay/' + day + '.json'); return j && CD() ? CD().fromReplay(j) : []; }
async function closeBefore(day) { const d = (await days()).filter((x) => x < day).pop(); if (!d) return null; const gap = (Date.parse(day) - Date.parse(d)) / 864e5; if (gap > 5) return null; const b = await session(d); return b.length ? b[b.length - 1].c : null; }
export async function history(n = 24) {
  const d = (await days()).slice(-n), all = (await Promise.all(d.map(session))).flat(), cur = state ? state.bars : [];
  const m = new Map(all.map((b) => [b.t, b])); cur.forEach((b) => m.set(b.t, b)); return [...m.values()].sort((a, b) => a.t - b.t);
}
export function quote(s = state) {
  if (!s || !s.bars.length) return null; let hi = -Infinity, lo = Infinity; s.bars.forEach((b) => { hi = Math.max(hi, b.h); lo = Math.min(lo, b.l); });
  const chg = prevClose == null ? null : s.last - prevClose; return { last: s.last, chg, pct: chg == null ? null : chg / prevClose, high: hi, low: lo, open: s.bars[0].o, mode: s.mode, words: s.words, day: s.day, asOf: s.asOf };
}
/** 5-minute bars into longer ones, cut at the session's 18:00 ET start so a bar never spans two sessions */
export function resample(bars, min) {
  if (min <= 5) return bars; const out = []; let cur = null, key = null;
  bars.forEach((b) => { const s0 = Math.floor((b.t + 21600) / 86400) * 86400 - 21600, k = s0 + Math.floor((b.t - s0) / (min * 60)) * min * 60; if (k !== key) { key = k; cur = { t: k, o: b.o, h: b.h, l: b.l, c: b.c, v: b.v }; out.push(cur); } else { cur.h = Math.max(cur.h, b.h); cur.l = Math.min(cur.l, b.l); cur.c = b.c; cur.v = cur.v == null || b.v == null ? null : cur.v + b.v; } });
  return out;
}
/** which part of the trading day it is in New York, and whether the CME is open */
export function sessionNow(t = Date.now()) {
  const C = CD(); if (!C) return { open: false, name: 'New York' }; const w = C.wall(Math.floor(t / 1000)), m = Math.floor((((w % 86400) + 86400) % 86400) / 60);
  if (!C.marketOpen(w)) return { open: false, name: 'NQ closed', m };
  return { open: true, m, name: m >= 1080 || m < 120 ? 'Asia' : m < 510 ? 'London' : m < 570 ? 'Premarket' : m < 630 ? 'NY open' : m < 720 ? 'Late morning' : m < 810 ? 'Lunch' : m < 900 ? 'Afternoon' : m < 960 ? 'Power hour' : 'After the close' };
}
export default { subscribe, now, days, session, history, quote, resample, sessionNow };
