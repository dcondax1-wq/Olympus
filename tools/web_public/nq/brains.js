// THE FOUR BRAINS page (nq/brains.html, day-brains 2026-11-27): LIT, ATLAS, BLITZ, POSEIDON side by side (wide) or one at a time with
// chips (phone). One read of the PC's post (../pc_feed.js PC_FEED.fetchLatest) shared by the four brainview mounts (getState), every 60 s.
import { mount, STRATS } from './brainview.js?v=7';
import { path, mount as mountPath, offDays, tradingState } from '../renaissance/bots-path.js?v=2';

const $ = (id) => document.getElementById(id);
const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = String(text); return e; };
const S = { lite: null, pick: 'lit', views: [], off: [], path: null };
const q = new URLSearchParams(location.search).get('s');
if (q && STRATS.some((x) => x.s === q)) S.pick = q;

async function read() {
  try {
    const F = window.PC_FEED;
    if (!F || !F.fetchLatest) return null;
    return await Promise.race([F.fetchLatest({ feedUrl: new URL('../status_feed.json', import.meta.url).href }), new Promise((r) => setTimeout(() => r(null), 12000))]);
  } catch (_) { return null; }
}
/** the picked bot's decision path: every check open on this page */
function drawPath() {
  if (!S.path) S.path = mountPath($('brainPath'), { fold: false });
  S.path.update(path(S.pick, S.lite, Date.now() / 1000, S.off, S.ts));
}
function pick(s) {
  S.pick = s;
  for (const b of document.querySelectorAll('#brainChips button')) b.setAttribute('aria-pressed', b.dataset.s === s ? 'true' : 'false');
  for (const a of document.querySelectorAll('#brainGrid > article')) a.dataset.on = a.dataset.s === s ? '1' : '0';
  drawPath();
  try { const q = new URLSearchParams(location.search); q.set('s', s); history.replaceState(null, '', '?' + q + location.hash); } catch (_) { /* file:// */ }
}
function build() {
  const chips = $('brainChips'), grid = $('brainGrid');
  for (const x of STRATS) {
    const b = el('button', 'bz-chip', x.name); b.type = 'button'; b.dataset.s = x.s; b.setAttribute('aria-pressed', 'false');
    b.addEventListener('click', () => pick(x.s)); chips.appendChild(b);
    const a = el('article', 'bz-card'); a.dataset.s = x.s; a.setAttribute('aria-label', `${x.name} brain`); grid.appendChild(a);
    S.views.push(mount(a, { s: x.s, getState: () => (S.lite ? { lite: S.lite } : null) }));
  }
  pick(S.pick);
}
build();
try { const O = window.OLYMPUS; if (O && O.ready) O.ready(); } catch (_) { /* the veil lifts by itself */ }
const ET = (t) => { try { return new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', hour: 'numeric', minute: '2-digit' }).format(new Date(t * 1000)) + ' ET'; } catch (_) { return ''; } };
const agoW = (s) => (s < 90 ? 'just now' : s < 5400 ? Math.round(s / 60) + ' min ago' : s < 172800 ? Math.round(s / 3600) + ' h ago' : Math.round(s / 86400) + ' days ago');
// polish 2026-12-10: the stamp says WHEN the PC reported (green < 20 min, gold < 1 h, red older), not just "live"
fetch('../board/board.json', { cache: 'no-cache' }).then((r) => (r.ok ? r.json() : null)).then((b) => { for (const a of (b && b.accounts) || []) if (/last report/i.test(a.src || '') && +a.src_t > (S.lastT || 0)) S.lastT = +a.src_t; stamp(); }).catch(() => {});
function stamp() {
  const st = $('brainAge'); if (!st) return;
  const t = S.lite && ((S.lite.reporter && Number(S.lite.reporter.t)) || Number(S.lite.t)) || 0;
  if (!S.lite && path(S.pick, null, Date.now() / 1000, S.off, S.ts).tone === 'rest') { st.textContent = S.lastT ? 'Last report ' + new Date(S.lastT * 1000).toLocaleDateString('en-US', { timeZone: 'America/New_York', weekday: 'short', month: 'short', day: 'numeric' }).replace(',', '') + ', ' + ET(S.lastT) + '. The steps below fill in when the PC is on.' : 'The steps below fill in when the PC is on.'; st.className = 'bz-age'; return; }
  if (!S.lite) { st.textContent = 'Waiting for the PC\'s report...'; st.className = 'bz-age'; return; }
  if (!t) { st.textContent = 'PC report: time unknown, treat the numbers as old'; st.className = 'bz-age warn'; return; }
  const age = Math.max(0, Date.now() / 1000 - t);
  if (age >= 1200 && path(S.pick, S.lite, Date.now() / 1000, S.off, S.ts).tone === 'rest') { st.textContent = 'Last report ' + ET(t) + ' (' + agoW(age) + ')'; st.className = 'bz-age'; return; }   // off by the owner's choice: no alarm
  st.textContent = (age < 1200 ? 'Live from the PC' : 'OLD, the PC went quiet') + ' \u00b7 report ' + ET(t) + ' (' + agoW(age) + ')';
  st.className = 'bz-age ' + (age < 1200 ? 'ok' : age < 3600 ? 'warn' : 'old');
}
const refresh = async () => { const got = await Promise.all([read(), offDays(), tradingState()]); if (got[0]) S.lite = got[0]; S.off = got[1]; if (got[2]) S.ts = got[2]; stamp(); drawPath(); for (const v of S.views) v.update(); };
refresh(); setInterval(refresh, 60000);
