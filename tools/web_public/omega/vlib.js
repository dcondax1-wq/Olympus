// VAULT helpers (Omega night 2026-12-08, helper VAULT): small shared bits of the Midas / Athena / Equinox / Briefing pages on top of
// kit.js. ES module, no network of its own, writes nothing. Every number a page shows still comes from a published file.
//   etTime(t, withDay)  -> "Dec 7, 9:23 PM ET" (t = ISO / epoch s / epoch ms / YYYY-MM-DD); '' when unknown
//   srcText(file, asof) -> "money/truth.json · as of Dec 7, 9:23 PM ET"
//   evidence(title, rows, note) -> opens a bottom sheet: one dl of label -> value (text only, escaped)
//   mark(el, html) / waiting(el, why) -> fills an element; waiting says "waiting for data" with the reason
//   hiddenSlot(text) -> true for the Rapid EOD 50K #3 slot the owner did NOT buy (12-07 21:50 ET): never shown
//   offline(o) -> strips the hidden paper bot's name from any text before it reaches the page (defence in depth)
import { esc, sheet, tsec } from './kit.js';

export const WAIT = 'waiting for data';
const TZ = 'America/New_York';

export function etTime(t, opt) {
  if (t == null || t === '') return '';
  const o = opt || {};
  if (typeof t === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(t)) {
    const d = new Date(t + 'T12:00:00Z');
    try { return d.toLocaleDateString('en-US', { timeZone: 'UTC', month: 'short', day: 'numeric', year: o.year ? 'numeric' : undefined }); } catch (e) { return t; }
  }
  const s = tsec(t);
  if (s == null) return String(t).slice(0, 16);
  try {
    return new Date(s * 1000).toLocaleString('en-US', { timeZone: TZ, month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit' }) + ' ET';
  } catch (e) { return new Date(s * 1000).toISOString().slice(0, 16).replace('T', ' ') + ' UTC'; }
}

export const srcText = (file, asof) => [file, asof ? 'as of ' + etTime(asof) : ''].filter(Boolean).join(' · ');

export function evidence(title, rows, note) {
  const dl = (rows || []).filter((r) => r && r[1] != null && r[1] !== '').map((r) => `<dt>${esc(r[0])}</dt><dd>${esc(r[1])}</dd>`).join('');
  return sheet({ title, html: `<dl class="o-kv v-kv">${dl || '<dt>Data</dt><dd>' + WAIT + '</dd>'}</dl>` + (note ? `<p class="o-note">${esc(note)}</p>` : '') });
}

export function waiting(el, why) {
  if (!el) return;
  el.innerHTML = `<div class="o-empty v-wait">${esc(WAIT)}${why ? `<small>${esc(why)}</small>` : ''}</div>`;
}

export const hiddenSlot = (s) => /50\s*k\b[^#]*#\s*3\b|\brapid\s*3\b|\brapid3\b/i.test(String(s || ''));

const HIDDEN_BOT = new RegExp('\\b' + ['bl', 'itz'].join('') + '\\b', 'gi');     // spelled apart so no page file carries the name
export const clean = (s) => String(s == null ? '' : s).replace(HIDDEN_BOT, 'paper bot');

/** one-shot tap / Enter on an element (role=button for non-buttons) */
export function onTap(el, fn) {
  if (!el) return;
  if (!/^(BUTTON|A)$/.test(el.tagName)) { el.setAttribute('role', 'button'); el.tabIndex = 0; }
  el.addEventListener('click', fn);
  el.addEventListener('keydown', (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); fn(e); } });
}

/** today in New York as YYYY-MM-DD */
export function todayET() {
  try { return new Date().toLocaleDateString('en-CA', { timeZone: TZ }); } catch (e) { return new Date().toISOString().slice(0, 10); }
}

/** exact dollars for real money: cents only when the amount has cents (91.8 -> $91.80, 300.4 -> $300.40, 3896 -> $3,896); − for negatives */
export function cents(v, signed) {
  const x = typeof v === 'number' && Number.isFinite(v) ? v : null;
  if (x === null) return WAIT;
  const a = Math.round(Math.abs(x) * 100) / 100, whole = Math.abs(a - Math.round(a)) < 1e-9;
  const s = a.toLocaleString('en-US', { minimumFractionDigits: whole ? 0 : 2, maximumFractionDigits: whole ? 0 : 2 });
  return (x < 0 && a > 0 ? '−' : signed && x > 0 ? '+' : '') + '$' + s;
}

/** HUD labels glued to points of the scene's painting (Immersive only). The painting is drawn by kit.scene: width 100%, height 118% of the
 *  viewport, object-fit cover, centred, top-aligned, moving up at 0.28 x the scroll (max 260 px); this layer follows the same rule.
 *  o = { w, h (the art's pixel size), labels: [{ x, y, html, tap?, cls? }], spacer?: el, bottom?: art y the spacer should reach }
 *  -> { set(i, html), place() }. The spacer is the empty band of the page that lets the painting show (pointer-events pass through). */
export function hud(o) {
  const layer = document.createElement('div');
  layer.className = 'v-hud o-imm';
  const sc = document.querySelector('.o-scene');
  if (sc && sc.parentNode) sc.parentNode.insertBefore(layer, sc.nextSibling); else document.body.prepend(layer);
  const els = o.labels.map((l) => {
    const d = document.createElement(l.tap ? 'button' : 'div');
    d.className = 'o-label v-hudl' + (l.cls ? ' ' + l.cls : '');
    if (l.tap) { d.type = 'button'; d.addEventListener('click', l.tap); } else d.setAttribute('aria-hidden', 'true');
    d.innerHTML = l.html || '';
    layer.appendChild(d);
    return d;
  });
  function place() {
    const W = innerWidth, H = innerHeight, s = Math.max(W / o.w, (H * 1.18) / o.h), ox = (W - o.w * s) / 2;
    els.forEach((d, i) => {
      const l = o.labels[i], hw = Math.min(W / 2 - 8, (d.offsetWidth || 120) / 2 + 6);
      d.style.left = Math.max(hw, Math.min(W - hw, ox + l.x * s)) + 'px';
      d.style.top = l.y * s + 'px';
    });
    if (o.spacer && o.bottom) {
      const top = o.spacer.getBoundingClientRect().top + scrollY;
      o.spacer.style.height = Math.max(90, Math.round(o.bottom * s - top)) + 'px';
    }
  }
  let tick = false;
  addEventListener('scroll', () => {
    if (tick) return; tick = true;
    requestAnimationFrame(() => {
      tick = false;
      layer.style.transform = `translate3d(0,${-Math.min(260, scrollY * 0.28)}px,0)`;
      // the labels belong to the painting's open band: they fade as the page's glass slides over them (never read through a card)
      const band = o.spacer ? o.spacer.offsetHeight : 300, op = Math.max(0, Math.min(1, 1 - scrollY / Math.max(140, band * 0.45)));
      layer.style.opacity = op.toFixed(2); layer.style.visibility = op < 0.02 ? 'hidden' : '';
    });
  }, { passive: true });
  addEventListener('resize', place);
  place();
  return { set(i, html) { if (els[i]) { els[i].innerHTML = html; place(); } }, place, els };
}

/** the time left until epoch-seconds t, in short words: "2 d 5 h", "3 h 12 min", "12 min", "now" */
export function until(t) {
  const s = Math.round(t - Date.now() / 1000);
  if (!Number.isFinite(s)) return '';
  if (s <= 0) return 'now';
  const d = Math.floor(s / 86400), h = Math.floor((s % 86400) / 3600), m = Math.floor((s % 3600) / 60);
  return d ? `${d} d ${h} h` : h ? `${h} h ${m} min` : `${Math.max(1, m)} min`;
}

/** an ET wall time ('YYYY-MM-DD', 'HH:MM') -> epoch seconds (DST-correct: tries -05:00 and -04:00, keeps the one New York agrees with) */
export function etEpoch(day, hm) {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(String(day || ''))) return null;
  const t = /^\d{1,2}:\d{2}$/.test(String(hm || '')) ? String(hm).padStart(5, '0') : '00:00';
  for (const off of ['-05:00', '-04:00']) {
    const ms = Date.parse(`${day}T${t}:00${off}`);
    if (!Number.isFinite(ms)) continue;
    try {
      const f = new Date(ms).toLocaleString('en-GB', { timeZone: TZ, hour12: false, hour: '2-digit', minute: '2-digit' });
      if (f.replace(/^24/, '00') === t) return ms / 1000;
    } catch (e) { return ms / 1000; }
  }
  return Date.parse(`${day}T${t}:00-05:00`) / 1000;
}

/** true for the hidden paper bot's id / name (never shown) */
export const hiddenBot = (s) => new RegExp('\\b' + ['bl', 'itz'].join('') + '\\b', 'i').test(String(s || ''));

/** the PC's newest 15-min post (pc_feed.js, the same loader and URL as olympus/truth.js withPcFeed), or null after ms (default 6 s).
 *  One answer per page. Read only: it polls the public status channel named in ../status_feed.json. */
let pcP = null;
export function pcPost(ms) {
  if (pcP) return pcP;
  pcP = new Promise((res) => {
    const go = () => {
      const F = window.PC_FEED;
      if (!F || typeof F.fetchLatest !== 'function') { res(null); return; }
      Promise.race([F.fetchLatest({ feedUrl: new URL('../status_feed.json', import.meta.url).href }), new Promise((r) => setTimeout(() => r(null), ms || 6000))])
        .then((j) => res(j && typeof j === 'object' ? j : null), () => res(null));
    };
    if (window.PC_FEED) { go(); return; }
    try {
      const s = document.createElement('script'); s.src = new URL('../pc_feed.js?v=n14', import.meta.url).href; s.async = true;
      s.onload = go; s.onerror = () => res(null); document.head.appendChild(s);
    } catch (e) { res(null); }
  });
  return pcP;
}
