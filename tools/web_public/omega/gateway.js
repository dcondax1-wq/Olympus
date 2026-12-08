// GATEWAY (night-omega-home 2026-12-08): every place in Olympus, one search. ES module on the Omega kit.
//   places   the Omega worlds (below) + every live app and every page inside an app from olympus/gate-catalog.js (window.OLYMPUS_GATE,
//            read only: mapOf() for the groups, findPlaces() for the search; retired / archived apps stay out, like the map page)
//   mine     favorites + recently opened: localStorage 'omega.fav.v1' / 'omega.recent.v1' (this phone only; private mode: none, no error)
//   portal   opening a world from here: a <= 360 ms portal, a tap skips it; never in Terminal, reduced motion or OlyPerf lite / off
// Nothing here sends anything or changes a bot. window.OMEGA_GATEWAY (tests).
import { boot, esc, ROOT, ART, mode } from './kit.js?v=1';

/** the Omega worlds (tonight's pages), each with its art */
export const WORLDS = [
  { id: 'home', name: 'Home', job: 'HQ: status, real money, every place', href: 'gate/', art: 'bg-hq', words: 'home hq start olympus status' },
  { id: 'titan', name: 'Titan', job: 'NQ cockpit: the bots, the chart, the trades', href: 'omega/titan.html', art: 'tile-trading', words: 'trading nq cockpit bots chart trades live' },
  { id: 'capital', name: 'Capital', job: 'Account towers: each account, room left', href: 'omega/capital.html', art: 'bg-atlas', words: 'accounts towers drawdown room balance evals funded' },
  { id: 'midas', name: 'Midas', job: 'The vault: paid, spent, net, open (sim)', href: 'omega/midas.html', art: 'tile-money', words: 'money vault paid spent net payouts cash' },
  { id: 'prometheus', name: 'Prometheus', job: 'Markets and the bots’ brain', href: 'omega/prometheus.html', art: 'tile-brain', words: 'intelligence brain market bias thinking edge' },
  { id: 'poseidon', name: 'Poseidon', job: 'Order flow', href: 'omega/poseidon.html', art: 'sq-poseidon', words: 'order flow ticks delta' },
  { id: 'wall', name: 'The Wall', job: 'Every screen at once', href: 'omega/wall.html', art: 'sq-wall', words: 'wall screens monitors overview' },
  { id: 'genesis', name: 'Genesis', job: 'Discovery lab: what Olympus found', href: 'omega/genesis.html', art: 'tile-cities', words: 'research discovery lab cities ideas found' },
  { id: 'reactor', name: 'Reactor', job: 'The research pipeline', href: 'omega/reactor.html', art: 'bg-reactor', words: 'research pipeline tests studies running' },
  { id: 'athena', name: 'Athena', job: 'The archive: everything ever tested', href: 'omega/athena.html', art: 'bg-athena', words: 'archive history tested rejected library' },
  { id: 'equinox', name: 'Equinox', job: 'Sessions, world markets, the calendar', href: 'omega/equinox.html', art: 'sq-terrain', words: 'sessions calendar news econ events world clock' },
  { id: 'briefing', name: 'Briefing', job: 'The morning briefing', href: 'omega/briefing.html', art: 'bg-pantheon', words: 'morning briefing brief today plan' },
  { id: 'omega', name: 'Development Center', job: 'The plan: departments, backlog, shipped', href: 'omega/omega.html', art: 'tile-plan', words: 'plan backlog development center roadmap shipped departments' },
];

const d = document, $ = (id) => d.getElementById(id);
const FAV = 'omega.fav.v1', REC = 'omega.recent.v1';
const store = {
  get(k) { try { const v = JSON.parse(localStorage.getItem(k) || 'null'); return Array.isArray(v) ? v : []; } catch (e) { return []; } },
  set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) { /* private mode: this visit only */ } },
};
const norm = (s) => String(s || '').toLowerCase().replace(/[’']/g, '').replace(/[^a-z0-9&$]+/g, ' ').trim();
const STAR = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3.6l2.5 5.3 5.8.7-4.3 4 1.1 5.8L12 16.6l-5.1 2.8 1.1-5.8-4.3-4 5.8-.7z" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round"/></svg>';
const CHEV = '<svg class="chev" viewBox="0 0 24 24" aria-hidden="true"><path d="M9 5l7 7-7 7" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>';

/** every place as one shape: { pid, label, line, group, href (from the site root), world } */
export function places(C) {
  const out = WORLDS.map((w) => ({ pid: 'w:' + w.id, label: w.name, line: w.job, group: 'Omega worlds', href: w.href, world: true, words: w.words, art: w.art }));
  if (C && typeof C.mapOf === 'function') {
    C.mapOf().forEach((g) => {
      (g.apps || []).forEach((a) => out.push({ pid: 'a:' + a.id, label: a.label, line: a.line, group: g.arena.name, href: a.path || 'index.html', world: false, words: a.words + ' ' + a.name }));
      (g.spots || []).forEach((s) => out.push({ pid: 's:' + s.id, label: s.label, line: s.line, group: g.arena.name, href: s.path, world: false, words: s.words }));
    });
  }
  const seen = {};
  return out.filter((p) => !/blitz/i.test(p.label + ' ' + p.line) && !seen[p.pid] && (seen[p.pid] = 1));
}

/** the search: every word must start a word of the place (label words count 3, the rest 1); the catalog's own ranking for apps */
export function search(all, q, C, n) {
  const toks = norm(q).split(' ').filter(Boolean);
  if (!toks.length) return [];
  const starts = (text, t) => (' ' + text).indexOf(' ' + t) >= 0;
  const scored = [];
  all.forEach((p) => {
    const lab = norm(p.label), txt = norm(p.label + ' ' + p.line + ' ' + p.group + ' ' + (p.words || ''));
    let s = 0;
    for (const t of toks) { if (starts(lab, t)) s += 3; else if (starts(txt, t)) s += 1; else return; }
    scored.push({ p, s: s + (p.world ? 0.5 : 0) });
  });
  if (C && typeof C.findPlaces === 'function') {   // the catalog's own order for its places (synonyms, its favourites first)
    try { C.findPlaces(q, 40).forEach((a, i) => { const pid = (a.kind === 'spot' ? 's:' : 'a:') + a.id; const hit = scored.find((x) => x.p.pid === pid); const bonus = 2 - i * 0.05;
      if (hit) hit.s += bonus; else { const p = all.find((x) => x.pid === pid); if (p) scored.push({ p, s: bonus }); } }); } catch (e) { /* the plain match stands */ }
  }
  scored.sort((a, b) => b.s - a.s || a.p.label.localeCompare(b.p.label));
  return scored.slice(0, n || 30).map((x) => x.p);
}

let ALL = [], C = null;
const byPid = (pid) => ALL.find((p) => p.pid === pid) || null;
const favs = () => store.get(FAV).filter((x) => typeof x === 'string');
function isFav(pid) { return favs().indexOf(pid) >= 0; }
function toggleFav(pid) { const f = favs(), i = f.indexOf(pid); if (i >= 0) f.splice(i, 1); else f.unshift(pid); store.set(FAV, f.slice(0, 24)); }
/** remember an opened place (the newest first, 8 kept) */
export function remember(pid) {
  if (!pid) return;
  const r = store.get(REC).filter((x) => x && x.pid && x.pid !== pid);
  r.unshift({ pid, t: Math.round(Date.now() / 1000) });
  store.set(REC, r.slice(0, 8));
}

function row(p) {
  const f = isFav(p.pid);
  return `<div class="o-row gw-row"><a class="gw-go" href="${esc(ROOT + p.href)}" data-pid="${esc(p.pid)}"><span class="t"><div>${esc(p.label)}</div><small>${esc(p.line)}${p.group ? ' · ' + esc(p.group) : ''}</small></span>${CHEV}</a>`
    + `<button class="gw-star" type="button" data-star="${esc(p.pid)}" aria-pressed="${f}" aria-label="${f ? 'Remove ' + esc(p.label) + ' from favorites' : 'Add ' + esc(p.label) + ' to favorites'}">${STAR}</button></div>`;
}

function drawMine() {
  const F = favs().map(byPid).filter(Boolean);
  $('gwFavSec').hidden = !F.length;
  $('gwFav').innerHTML = F.map(row).join('');
  const R = store.get(REC).map((x) => x && byPid(x.pid)).filter(Boolean);
  $('gwRecentSec').hidden = !R.length;
  $('gwRecent').innerHTML = R.map((p) => `<a class="gw-chip" href="${esc(ROOT + p.href)}" data-pid="${esc(p.pid)}">${esc(p.label)}</a>`).join('');
}

function drawWorlds() {
  const w = ALL.filter((p) => p.world && p.pid !== 'w:gateway');
  $('gwWorldsN').textContent = w.length + ' worlds';
  $('gwWorlds').innerHTML = w.map((p) => `<a class="gw-world" href="${esc(ROOT + p.href)}" data-pid="${esc(p.pid)}"><img src="${ART}${esc(p.art)}-${/^bg-/.test(p.art) ? 430 : 256}.webp" width="256" height="256" alt="" loading="lazy" decoding="async"><b>${esc(p.label)}</b><small>${esc(p.line)}</small></a>`).join('');
}

function drawGroups() {
  const box = $('gwGroups');
  if (!C) { box.innerHTML = '<p class="o-empty">The list of apps did not load (olympus/gate-catalog.js). The worlds above still open.</p>'; return; }
  const G = C.mapOf();
  let n = 0;
  box.innerHTML = G.map((g) => {
    const list = ALL.filter((p) => !p.world && p.group === g.arena.name);
    n += list.length;
    return `<details class="gw-group"><summary><span class="t"><b>${esc(g.arena.name)}</b><small>${esc(g.arena.line || '')}</small></span><em>${list.length}</em></summary><div class="o-rows">${list.map(row).join('')}</div></details>`;
  }).join('');
  $('gwGroupsN').textContent = n + ' apps and pages';
}

function drawAz() {
  const list = ALL.slice().sort((a, b) => a.label.localeCompare(b.label, 'en', { sensitivity: 'base' }));
  $('gwAzN').textContent = list.length + ' places';
  let L = '', html = '';
  list.forEach((p) => { const l = (p.label.match(/[a-z]/i) || ['#'])[0].toUpperCase(); if (l !== L) { if (L) html += '</div>'; L = l; html += `<h3 class="gw-l">${esc(l)}</h3><div class="o-rows">`; } html += row(p); });
  $('gwAz').innerHTML = html + (L ? '</div>' : '');
}

function drawHits() {
  const q = $('gwQ').value, on = !!q.trim();
  $('gwClear').hidden = !on;
  $('gwHitsSec').hidden = !on; $('gwDir').hidden = on;
  if (!on) return;
  const hits = search(ALL, q, C, 30);
  $('gwHitsH').textContent = hits.length ? `${hits.length} place${hits.length === 1 ? '' : 's'}` : 'No place matches';
  $('gwHits').innerHTML = hits.length ? hits.map(row).join('') : `<p class="o-empty">Nothing matches “${esc(q)}”. Try one word: chart, payout, brain, kalshi.</p>`;
}

function redrawAll() { drawMine(); drawWorlds(); drawGroups(); drawAz(); drawHits(); $('gwSub').textContent = `${ALL.length} places: search, pin your favorites, jump back to where you were.`; }

/** the portal: a short violet / gold iris, then the world; a tap skips it */
function tier() { const P = window.OlyPerf; try { if (P && P.tier) return typeof P.tier === 'function' ? P.tier() : P.tier; } catch (e) { /* none */ } return 'full'; }
function portalOk() {
  if (mode() === 'terminal' || tier() !== 'full') return false;
  try { if (matchMedia('(prefers-reduced-motion: reduce)').matches) return false; } catch (e) { /* old */ }
  return true;
}
function portal(href) {
  const o = d.createElement('div'); o.className = 'gw-portal'; o.setAttribute('aria-hidden', 'true'); o.innerHTML = '<i></i>';
  let gone = false; const go = () => { if (gone) return; gone = true; location.href = href; };
  o.addEventListener('click', go);
  d.body.appendChild(o);
  requestAnimationFrame(() => o.classList.add('on'));
  setTimeout(go, 360);
}
addEventListener('pageshow', () => d.querySelectorAll('.gw-portal').forEach((x) => x.remove()));

function wire() {
  d.addEventListener('click', (e) => {
    const s = e.target.closest && e.target.closest('[data-star]');
    if (s) { e.preventDefault(); toggleFav(s.dataset.star); const on = isFav(s.dataset.star); d.querySelectorAll(`[data-star="${CSS.escape(s.dataset.star)}"]`).forEach((b) => b.setAttribute('aria-pressed', String(on))); drawMine(); return; }
    const a = e.target.closest && e.target.closest('a[data-pid]');
    if (!a || e.metaKey || e.ctrlKey || e.shiftKey) return;
    remember(a.dataset.pid);
    if (/^w:/.test(a.dataset.pid) && portalOk()) { e.preventDefault(); portal(a.href); }
  });
  const q = $('gwQ');
  q.addEventListener('input', drawHits);
  q.addEventListener('keydown', (e) => { if (e.key === 'Enter') { const first = d.querySelector('#gwHits a[data-pid]'); if (first) { remember(first.dataset.pid); location.href = first.href; } } });
  $('gwClear').addEventListener('click', () => { q.value = ''; drawHits(); q.focus(); });
  try { const pre = new URLSearchParams(location.search).get('q'); if (pre) { q.value = pre; } } catch (e) { /* old */ }
}

function start() {
  boot({ art: 'bg-gateway', nav: 'more', glows: [[50, 40, 230, 'v'], [50, 40, 120, 'g', 2]], motes: 'gold' });
  wire();
  ALL = places(null); redrawAll();
  let tries = 0;
  (function waitCatalog() {   // the catalog is a deferred classic script: it is usually there already
    C = window.OLYMPUS_GATE || null;
    if (C || ++tries > 40) { ALL = places(C); redrawAll(); API.ready = true; return; }
    setTimeout(waitCatalog, 100);
  })();
}

const API = { WORLDS, places, search, remember, ready: false, all: () => ALL };
window.OMEGA_GATEWAY = API;
start();
