// OMEGA kit (2026-12-08, lead): the shared runtime of the Olympus worlds. ES module, no dependencies, never throws into the page.
//   boot({ nav, back, art, glows, motes })  -> sets the mode (Immersive / Terminal, remembered), paints the scene, draws the bottom nav
//   fmt.usd / fmt.int / fmt.pct / fmt.ago   -> numbers the same way everywhere (tabular, $ with sign when asked)
//   fresh(el, tSec, slaS)                   -> a freshness chip: "PC 3 min ago" (mint), aging (gold), stale (red), none (grey)
//   sheet({ title, html })                  -> a bottom-sheet dossier; returns close()
//   getJSON(rel)                            -> GET a published file relative to the site root (no-store); null on any failure
// Data rule: every number comes from a published file; a missing source says "waiting for data". Nothing here writes anything.
export const ROOT = new URL('../', import.meta.url).href;
export const ART = new URL('art/', import.meta.url).href;

const ICON = {
  home: '<path d="M3 10.5 12 3l9 7.5V20a1 1 0 0 1-1 1h-5v-6H9v6H4a1 1 0 0 1-1-1z" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round"/>',
  trading: '<path d="M4 20V10M9 20V4M14 20v-7M19 20V8" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/><path d="M3 20.5h18" stroke="currentColor" stroke-width="1.2" opacity=".5"/>',
  accounts: '<path d="M5 21V8l4-3v16M10 21V3l5 3v15M15 21v-9l4 2v7" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round"/><path d="M3 21h18" stroke="currentColor" stroke-width="1.4"/>',
  intel: '<circle cx="12" cy="12" r="3.2" fill="none" stroke="currentColor" stroke-width="1.6"/><path d="M12 3v3M12 18v3M3 12h3M18 12h3M5.6 5.6l2.1 2.1M16.3 16.3l2.1 2.1M5.6 18.4l2.1-2.1M16.3 7.7l2.1-2.1" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/>',
  more: '<rect x="4" y="4" width="6.5" height="6.5" rx="1.6" fill="none" stroke="currentColor" stroke-width="1.6"/><rect x="13.5" y="4" width="6.5" height="6.5" rx="1.6" fill="none" stroke="currentColor" stroke-width="1.6"/><rect x="4" y="13.5" width="6.5" height="6.5" rx="1.6" fill="none" stroke="currentColor" stroke-width="1.6"/><rect x="13.5" y="13.5" width="6.5" height="6.5" rx="1.6" fill="none" stroke="currentColor" stroke-width="1.6"/>',
  back: '<path d="M15 5l-7 7 7 7" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>',
  chev: '<path d="M9 5l7 7-7 7" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>',
};
export const svg = (name, cls) => `<svg viewBox="0 0 24 24" aria-hidden="true"${cls ? ` class="${cls}"` : ''}>${ICON[name] || ''}</svg>`;

/** the one global navigation (owner's directive: Home, Trading, Accounts, Intelligence, More) */
export const NAV = [
  { id: 'home', label: 'Home', href: 'gate/' },
  { id: 'trading', label: 'Trading', href: 'omega/titan.html' },
  { id: 'accounts', label: 'Accounts', href: 'omega/capital.html' },
  { id: 'intel', label: 'Intelligence', href: 'omega/prometheus.html' },
  { id: 'more', label: 'More', href: 'omega/gateway.html' },
];

const store = {
  get(k) { try { return localStorage.getItem(k); } catch (e) { return null; } },
  set(k, v) { try { localStorage.setItem(k, v); } catch (e) { /* private mode: fine */ } },
};

/** Immersive (default) or Terminal; ?mode=terminal|immersive forces and remembers */
export function mode() {
  let m = null;
  try { m = new URLSearchParams(location.search).get('mode'); } catch (e) { m = null; }
  if (m === 'terminal' || m === 'immersive') store.set('omega.mode', m); else m = store.get('omega.mode');
  return m === 'terminal' ? 'terminal' : 'immersive';
}
export function setMode(m) {
  const v = m === 'terminal' ? 'terminal' : 'immersive';
  store.set('omega.mode', v);
  document.documentElement.setAttribute('data-mode', v);
  document.querySelectorAll('.o-mode button').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.m === v)));
  try { window.dispatchEvent(new CustomEvent('omega:mode', { detail: v })); } catch (e) { /* old browser */ }
}
document.documentElement.setAttribute('data-mode', mode());

export const fmt = {
  usd(v, signed) {
    const x = typeof v === 'string' ? parseFloat(v.replace(/[$,\s]/g, '')) : v;
    if (typeof x !== 'number' || !Number.isFinite(x)) return '—';
    const a = Math.abs(x), s = a >= 100 ? Math.round(a).toLocaleString('en-US') : a.toLocaleString('en-US', { minimumFractionDigits: a % 1 ? 2 : 0, maximumFractionDigits: 2 });
    return (x < 0 ? '−' : signed && x > 0 ? '+' : '') + '$' + s;
  },
  int(v) { return typeof v === 'number' && Number.isFinite(v) ? Math.round(v).toLocaleString('en-US') : '—'; },
  pct(v, d) { return typeof v === 'number' && Number.isFinite(v) ? (v * 100).toFixed(d == null ? 0 : d) + '%' : '—'; },
  price(v) { return typeof v === 'number' && Number.isFinite(v) ? v.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 }) : '—'; },
  ago(sec) {
    if (typeof sec !== 'number' || !Number.isFinite(sec) || sec < 0) return '';
    if (sec < 60) return 'just now';
    if (sec < 3600) return Math.round(sec / 60) + ' min ago';
    if (sec < 86400) return Math.round(sec / 3600) + ' h ago';
    return Math.round(sec / 86400) + ' d ago';
  },
};
/** epoch seconds from an ISO string / epoch s / epoch ms; null when unknown */
export function tsec(t) {
  if (t == null || t === '') return null;
  if (typeof t === 'number') return t > 1e12 ? t / 1000 : t;
  const p = Date.parse(String(t));
  return Number.isFinite(p) ? p / 1000 : null;
}
/** a freshness chip on el: label + age; slaS = how old is still fine (default 20 min); aging up to 3x; then stale */
export function fresh(el, t, slaS, label) {
  if (!el) return;
  const s = tsec(t), sla = slaS || 1200;
  el.classList.add('o-fresh');
  el.classList.remove('ok', 'aging', 'stale');
  if (s == null) { el.textContent = (label ? label + ' · ' : '') + 'no data yet'; return; }
  const age = Date.now() / 1000 - s;
  el.classList.add(age <= sla ? 'ok' : age <= sla * 3 ? 'aging' : 'stale');
  el.textContent = (label ? label + ' ' : '') + fmt.ago(age) + (age > sla * 3 ? ' · old' : '');
  el.title = new Date(s * 1000).toLocaleString('en-US', { timeZone: 'America/New_York' }) + ' ET';
}

export async function getJSON(rel, ms) {
  const url = ROOT + rel + (rel.indexOf('?') < 0 ? '?t=' : '&t=') + Date.now();
  try {
    const ctl = typeof AbortController === 'function' ? new AbortController() : null;
    const tm = ctl ? setTimeout(() => ctl.abort(), ms || 9000) : 0;
    const r = await fetch(url, { cache: 'no-store', signal: ctl ? ctl.signal : undefined });
    if (tm) clearTimeout(tm);
    if (!r || !r.ok) return null;
    const j = await r.json();
    return j && typeof j === 'object' ? j : null;
  } catch (e) { return null; }
}

export const esc = (s) => String(s == null ? '' : s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

/** the bottom-sheet dossier */
export function sheet(o) {
  const bg = document.createElement('div'), sh = document.createElement('section');
  bg.className = 'o-sheet-bg'; sh.className = 'o-sheet'; sh.setAttribute('role', 'dialog'); sh.setAttribute('aria-modal', 'true');
  sh.setAttribute('aria-label', String((o && o.title) || 'Details'));
  sh.innerHTML = '<div class="grab"></div><button class="x" aria-label="Close">×</button>' + (o && o.title ? '<h2>' + esc(o.title) + '</h2>' : '') + ((o && o.html) || '');
  document.body.append(bg, sh);
  const prev = document.activeElement;
  const close = () => { sh.classList.remove('on'); bg.classList.remove('on'); setTimeout(() => { bg.remove(); sh.remove(); }, 300); document.removeEventListener('keydown', key); try { prev && prev.focus(); } catch (e) { /* gone */ } };
  const key = (e) => { if (e.key === 'Escape') close(); };
  bg.onclick = close; sh.querySelector('.x').onclick = close; document.addEventListener('keydown', key);
  let y0 = null;
  sh.addEventListener('touchstart', (e) => { y0 = sh.scrollTop <= 0 ? e.touches[0].clientY : null; }, { passive: true });
  sh.addEventListener('touchend', (e) => { if (y0 != null && e.changedTouches[0].clientY - y0 > 90) close(); y0 = null; }, { passive: true });
  requestAnimationFrame(() => { sh.classList.add('on'); bg.classList.add('on'); sh.querySelector('.x').focus(); });
  return close;
}

function perfTier() {
  const P = window.OlyPerf;
  try { if (P && P.tier) return typeof P.tier === 'function' ? P.tier() : P.tier; } catch (e) { /* none */ }
  const h = document.documentElement;
  if (h.classList.contains('oly-off')) return 'off';
  if (h.classList.contains('oly-lite')) return 'lite';
  try { if (matchMedia('(prefers-reduced-motion: reduce)').matches) return 'off'; } catch (e) { /* old */ }
  return 'full';
}

/** drifting light motes over the painting: few, slow, GPU-cheap; only on tier 'full' in Immersive; sleeps when hidden */
function motes(canvas, color) {
  const ctx = canvas.getContext('2d');
  if (!ctx) return;
  const dpr = Math.min(2, window.devicePixelRatio || 1);
  let W = 0, H = 0, run = true;
  const fit = () => { W = canvas.clientWidth; H = canvas.clientHeight; canvas.width = W * dpr; canvas.height = H * dpr; ctx.setTransform(dpr, 0, 0, dpr, 0, 0); };
  fit(); addEventListener('resize', fit);
  const cols = color === 'blue' ? ['120,220,255', '122,125,128'] : ['241,193,75', '194,155,255'];
  const P = Array.from({ length: 34 }, (_, i) => ({ x: Math.random() * W, y: Math.random() * H, r: .6 + Math.random() * 1.6, v: .08 + Math.random() * .22, a: Math.random() * 6.28, c: cols[i % 2] }));
  let last = 0;
  const step = (t) => {
    if (!run) return;
    if (document.hidden || document.documentElement.getAttribute('data-mode') === 'terminal' || perfTier() !== 'full') { last = t; requestAnimationFrame(step); return; }
    if (t - last < 33) { requestAnimationFrame(step); return; }
    last = t;
    ctx.clearRect(0, 0, W, H);
    for (const p of P) {
      p.y -= p.v; p.a += .012; p.x += Math.sin(p.a) * .15;
      if (p.y < -4) { p.y = H + 4; p.x = Math.random() * W; }
      const tw = .35 + .65 * Math.abs(Math.sin(p.a * 1.7));
      ctx.beginPath(); ctx.arc(p.x, p.y, p.r, 0, 6.283);
      ctx.fillStyle = `rgba(${p.c},${(.5 * tw).toFixed(3)})`; ctx.shadowColor = `rgba(${p.c},.9)`; ctx.shadowBlur = 6; ctx.fill();
    }
    requestAnimationFrame(step);
  };
  requestAnimationFrame(step);
  return () => { run = false; };
}

/** paint the scene: o.art = file stem in omega/art (e.g. 'bg-titan'); o.glows = [[x%, y%, size px, 'v'|'g'|'c'], ...]; o.motes = 'gold'|'blue'|false */
export function scene(o) {
  const opt = o || {};
  if (!opt.art) return null;
  const sc = document.createElement('div');
  sc.className = 'o-scene'; sc.setAttribute('aria-hidden', 'true');
  const w = (window.innerWidth || 400) * (window.devicePixelRatio || 1) > 900 ? 860 : 430;
  const stem = opt.art, src = /^sq-|^tile-/.test(stem) ? `${ART}${stem}-512.webp` : `${ART}${stem}-${w}.webp`;
  const img = new Image(); img.className = 'o-art'; img.alt = ''; img.decoding = 'async'; img.fetchPriority = 'high';
  img.onload = () => img.classList.add('on'); img.src = src;
  sc.appendChild(img);
  (opt.glows || []).forEach((g) => { const d = document.createElement('i'); d.className = 'o-glow ' + (g[3] || 'v'); d.style.cssText = `left:${g[0]}%;top:${g[1]}%;width:${g[2]}px;height:${g[2]}px;margin:${-g[2] / 2}px 0 0 ${-g[2] / 2}px;animation-delay:${(g[4] || 0)}s`; sc.appendChild(d); });
  if (opt.scan) { const s = document.createElement('i'); s.className = 'o-scan'; sc.appendChild(s); }
  if (opt.motes !== false) { const c = document.createElement('canvas'); c.className = 'o-motes'; sc.appendChild(c); requestAnimationFrame(() => motes(c, opt.motes)); }
  document.body.prepend(sc);
  let ticking = false;
  addEventListener('scroll', () => {
    if (ticking) return; ticking = true;
    requestAnimationFrame(() => { ticking = false; sc.style.setProperty('--py', String(Math.min(260, (window.scrollY || 0) * 0.28))); });
  }, { passive: true });
  return sc;
}

/** the top bar: back link + mode switch, into el (or a new .o-top at the start of .o-page) */
export function topbar(el, o) {
  const opt = o || {};
  const host = el || (() => { const t = document.createElement('div'); t.className = 'o-top'; const pg = document.querySelector('.o-page'); (pg || document.body).prepend(t); return t; })();
  const back = opt.back === false ? '' : `<a class="o-back" href="${esc(opt.back || ROOT + 'gate/')}">${svg('back')}<span>${esc(opt.backLabel || 'Home')}</span></a>`;
  const m = mode();
  host.innerHTML = back + (opt.right || '') + `<div class="o-mode" role="group" aria-label="View mode"><button data-m="immersive" aria-pressed="${m === 'immersive'}">Immersive</button><button data-m="terminal" aria-pressed="${m === 'terminal'}">Terminal</button></div>`;
  host.querySelectorAll('.o-mode button').forEach((b) => { b.onclick = () => setMode(b.dataset.m); });
  return host;
}

/** the bottom nav; cur = one of NAV ids */
export function nav(cur) {
  if (document.querySelector('.o-nav')) return;
  const n = document.createElement('nav');
  n.className = 'o-nav'; n.setAttribute('aria-label', 'Main');
  n.innerHTML = NAV.map((x) => `<a href="${ROOT + x.href}"${x.id === cur ? ' aria-current="page"' : ''}>${svg(x.id)}<span>${x.label}</span></a>`).join('');
  document.body.appendChild(n);
}

/** one call per page */
export function boot(o) {
  const opt = o || {};
  setMode(mode());
  if (opt.art) scene(opt);
  if (opt.top !== false) topbar(opt.topEl || null, opt);
  if (opt.nav !== false) nav(opt.nav || '');
  return { mode: mode() };
}
