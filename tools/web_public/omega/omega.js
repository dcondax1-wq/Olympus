// DEVELOPMENT CENTER (night-omega-home 2026-12-08). The plan, read from omega/data/backlog.json; tonight's landings from
// omega/data/shipped.json. Every count is computed from the items themselves: done = status exactly "done", nothing else.
// Hours are planning ESTIMATES (effort_h), never hours worked. A missing file shows "waiting for data". GET only.
import { boot, esc, fmt, fresh, getJSON, sheet, tsec, ROOT, ART, mode } from './kit.js?v=1';

const $ = (id) => document.getElementById(id);
const HIDE = /blitz|rapid\s*eod\s*50\s*k|rapid3|slot:empty/i;      // never shown (brief: the hidden paper bot, the unbought slot); the Home's same rule
const scrub = (s) => String(s == null ? '' : s).replace(/\d{6,}/g, '•••');   // no long account-like numbers, ever
const PAGE = 30;

/** department art (the owner's paintings); an unknown department gets the plan tile */
const DEPT_ART = { EDGE: 'tile-trading', MICRO: 'sq-poseidon', AI: 'sq-brain-dome', GFX: 'sq-wall', DATA: 'tile-settings', RISK: 'tile-money', SIM: 'sq-terrain', INV: 'tile-cities' };
const ST = {
  moving: { word: 'Moving', badge: 'mint', order: 0 },
  blocked: { word: 'Blocked', badge: 'red', order: 1 },
  todo: { word: 'To do', badge: '', order: 2 },
  done: { word: 'Done', badge: 'gold', order: 3 },
};
const PRIO = { H: 'High', M: 'Medium', L: 'Low' };

/** one status word from the file's text; done only when it says exactly done */
export function statusOf(s) {
  const t = String(s == null ? '' : s).trim().toLowerCase();
  if (t === 'done') return { k: 'done', why: '' };
  if (/^(in[\s_-]?progress|doing|active|started|moving)\b/.test(t)) return { k: 'moving', why: '' };
  if (/^blocked\b/.test(t)) return { k: 'blocked', why: String(s).replace(/^\s*blocked\s*[:\-–]?\s*/i, '') };
  return { k: 'todo', why: '' };
}
/** "H: why it matters" -> { p: 'H', why } */
export function valueOf(v) {
  const m = String(v == null ? '' : v).match(/^\s*([HML])\s*[:\-–]\s*(.*)$/);
  return m ? { p: m[1], why: m[2] } : { p: '', why: String(v == null ? '' : v) };
}
const num = (v) => (typeof v === 'number' && Number.isFinite(v) && v >= 0 ? v : null);

/** the plan as the page uses it; null = no usable file */
export function planOf(B) {
  if (!B || typeof B !== 'object' || !Array.isArray(B.items)) return null;
  const D = B.departments || B.depts || {};
  const items = [];
  B.items.forEach((x) => {
    if (!x || typeof x !== 'object' || !x.id || !x.title) return;
    if (HIDE.test([x.id, x.title, x.next, x.accept, x.value].join(' '))) return;
    const st = statusOf(x.status), v = valueOf(x.value);
    items.push({ id: scrub(x.id), dept: String(x.dept || 'OTHER'), title: scrub(x.title), st: st.k, why: scrub(st.why), p: v.p, value: scrub(v.why),
      h: num(x.effort_h), next: scrub(x.next), accept: scrub(x.accept) });
  });
  const codes = [];
  Object.keys(D).forEach((k) => { if (codes.indexOf(k) < 0) codes.push(k); });
  items.forEach((x) => { if (codes.indexOf(x.dept) < 0) codes.push(x.dept); });
  const depts = codes.map((k) => {
    const d = D[k] || {}, mine = items.filter((x) => x.dept === k);
    const c = { moving: 0, blocked: 0, todo: 0, done: 0 };
    mine.forEach((x) => { c[x.st] += 1; });
    return { k, name: scrub(d.name || k), n: mine.length, hours: mine.reduce((a, x) => a + (x.h || 0), 0), budget: num(d.planning_hours), c };
  }).filter((d) => d.n > 0);
  const c = { moving: 0, blocked: 0, todo: 0, done: 0 };
  items.forEach((x) => { c[x.st] += 1; });
  const budget = num(B.totals && B.totals.planning_hours);
  return { items, depts, c, n: items.length, hours: items.reduce((a, x) => a + (x.h || 0), 0), budget, built: B.built || B.generated || B.updated || null };
}

/** the list order: moving, blocked, to do (high first), done; then by id */
export function sortItems(list) {
  const pr = { H: 0, M: 1, L: 2, '': 3 };
  return list.slice().sort((a, b) => ST[a.st].order - ST[b.st].order || pr[a.p] - pr[b.p] || a.id.localeCompare(b.id, 'en', { numeric: true }));
}
export function filterItems(P, f) {
  const q = String(f.q || '').trim().toLowerCase(), words = q ? q.split(/\s+/) : [];
  return sortItems(P.items.filter((x) => (!f.st || x.st === f.st) && (!f.dept || x.dept === f.dept)
    && (!words.length || words.every((w) => (x.id + ' ' + x.title + ' ' + x.next + ' ' + x.value + ' ' + x.why).toLowerCase().indexOf(w) >= 0))));
}

/** shipped.json -> rows; null = no file */
export function shippedOf(S) {
  if (!S || typeof S !== 'object' || !Array.isArray(S.items)) return null;
  return S.items.filter((x) => x && x.what && !HIDE.test(x.what + ' ' + (x.where || ''))).map((x) => ({ what: scrub(x.what), where: String(x.where || ''), when: x.when || null }));
}

const CHEV = '<svg class="chev" viewBox="0 0 24 24" aria-hidden="true"><path d="m9 6 6 6-6 6" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>';
const hrs = (h) => fmt.int(h) + ' h';
let P = null;
const F = { st: '', dept: '', q: '', shown: PAGE };

function deptName(k) { const d = P && P.depts.find((x) => x.k === k); return d ? d.name : k; }
/** "Risk / capital / payouts / scaling" -> "Risk" (the plate title; the full name stays in Terminal, the label and the dossier) */
export function shortName(n) { const s = String(n || '').split(/\s+\/\s+/)[0].trim(); return s || String(n || ''); }

function drawSum() {
  const box = $('dcSum');
  if (!P) {
    box.innerHTML = '<div class="o-glass pad dc-wait"><b>Waiting for data</b><span>The plan file (omega/data/backlog.json) is not published yet. Nothing here is guessed: the departments, items and counts appear the moment it is.</span></div>';
    $('dcSub').textContent = 'Waiting for the plan file.';
    return;
  }
  const c = P.c;
  const cell = (k, label, n, sub) => `<button class="o-stat dc-st" type="button" data-st="${k}" aria-pressed="${F.st === k}"><span>${label}</span><b>${fmt.int(n)}</b><i>${sub}</i></button>`;
  box.innerHTML = `<div class="o-glass dc-sumg"><div class="o-stats c4">`
    + cell('', 'Planned', P.n, 'items')
    + cell('moving', 'Moving', c.moving, 'in progress')
    + cell('blocked', 'Blocked', c.blocked, 'waiting')
    + cell('done', 'Done', c.done, 'finished')
    + `</div><div class="dc-hours"><span><b>${hrs(P.hours)}</b> of planned work</span><span class="o-badge est">Estimate</span>${P.budget ? `<span class="dc-budget">budget ${hrs(P.budget)}</span>` : ''}</div></div>`;
  $('dcSub').textContent = `${P.depts.length} departments · one plan · read only`;
}

function drawDepts() {
  $('dcDeptSec').hidden = !P;
  if (!P) return;
  $('dcDepts').innerHTML = P.depts.map((d) => {
    const art = DEPT_ART[d.k] || 'tile-plan';
    const bits = [d.c.moving ? `<em class="m">${d.c.moving} moving</em>` : '', d.c.blocked ? `<em class="b">${d.c.blocked} blocked</em>` : '', `<em class="d">${d.c.done} done</em>`].filter(Boolean).join('');
    return `<button class="dc-dept" type="button" data-dept="${esc(d.k)}" aria-pressed="${F.dept === d.k}" aria-label="${esc(d.name)}: ${d.n} items, ${hrs(d.hours)} estimated, ${d.c.done} done. Show its items.">`
      + `<img class="o-imm" src="${ART}${art}-256.webp" width="256" height="256" alt="" loading="lazy" decoding="async">`
      + `<small class="cd">${esc(d.k)}</small><b class="nm"><span class="o-imm">${esc(shortName(d.name))}</span><span class="o-term">${esc(d.name)}</span></b>`
      + `<span class="n"><strong>${fmt.int(d.n)}</strong> items · ${hrs(d.hours)} <abbr title="estimate">est.</abbr></span><span class="s">${bits}</span></button>`;
  }).join('');
}

function drawChips() {
  if (!P) return;
  const ch = [['', 'All', P.n], ['moving', 'Moving', P.c.moving], ['blocked', 'Blocked', P.c.blocked], ['todo', 'To do', P.c.todo], ['done', 'Done', P.c.done]];
  $('dcChips').innerHTML = ch.map((x) => `<button class="dc-chip" type="button" data-st="${x[0]}" aria-pressed="${F.st === x[0]}">${x[1]} <em>${fmt.int(x[2])}</em></button>`).join('');
  const on = $('dcDeptOn');
  on.hidden = !F.dept;
  on.innerHTML = F.dept ? `<button class="dc-chip on" type="button" data-dept-off="1" aria-label="Show every department">${esc(deptName(F.dept))} <span aria-hidden="true">×</span></button>` : '';
}

function itemRow(x) {
  const s = ST[x.st];
  return `<button class="o-row dc-item ${x.st}" type="button" data-id="${esc(x.id)}"><i class="dc-dot" aria-hidden="true"></i><span class="t"><div>${esc(x.title)}</div>`
    + `<small><em>${s.word}</em> · ${esc(x.id)} · ${esc(shortName(deptName(x.dept)))}${x.h != null ? ' · ' + hrs(x.h) + ' est.' : ''}</small></span>`
    + `${x.p ? `<span class="dc-p p${x.p}" title="${PRIO[x.p]} value" aria-label="${PRIO[x.p]} value">${x.p}</span>` : ''}${CHEV}</button>`;
}

function drawList() {
  $('dcWorkSec').hidden = !P;
  if (!P) return;
  const L = filterItems(P, F);
  $('dcClear').hidden = !F.q;
  $('dcWorkN').textContent = L.length === P.n ? `${fmt.int(L.length)} items` : `${fmt.int(L.length)} of ${fmt.int(P.n)}`;
  $('dcList').innerHTML = L.length ? L.slice(0, F.shown).map(itemRow).join('') : `<p class="o-empty">No item matches${F.q ? ` “${esc(F.q)}”` : ''}${F.dept ? ' in ' + esc(deptName(F.dept)) : ''}.</p>`;
  const more = $('dcMore');
  more.hidden = L.length <= F.shown;
  more.textContent = `Show ${Math.min(PAGE, L.length - F.shown)} more (${fmt.int(L.length - F.shown)} left)`;
}

function drawShip(S) {
  const rows = shippedOf(S), box = $('dcShip');
  if (!rows) { $('dcShipN').textContent = 'waiting for data'; box.innerHTML = '<p class="dc-wline">Tonight\'s landing list is not published yet (omega/data/shipped.json).</p>'; return; }
  $('dcShipN').textContent = rows.length + (rows.length === 1 ? ' item' : ' items');
  if (!rows.length) { box.innerHTML = '<div class="o-glass pad dc-wait"><span>Nothing has landed yet tonight.</span></div>'; return; }
  box.innerHTML = '<div class="o-rows">' + rows.map((x) => {
    const t = tsec(x.when), when = t ? new Date(t * 1000).toLocaleTimeString('en-US', { timeZone: 'America/New_York', hour: 'numeric', minute: '2-digit' }) + ' ET' : '';
    const safe = /^[a-z0-9][\w\-./#?=&]*$/i.test(x.where) && !/^[a-z]+:/i.test(x.where) && x.where.indexOf('..') < 0;
    const inner = `<span class="t"><div>${esc(x.what)}</div><small>${esc(x.where || '')}</small></span>${when ? `<b class="dc-when">${esc(when)}</b>` : ''}`;
    return safe ? `<a class="o-row" href="${esc(ROOT + x.where)}">${inner}${CHEV}</a>` : `<div class="o-row">${inner}</div>`;
  }).join('') + '</div>';
}

function dossier(id) {
  const x = P && P.items.find((i) => i.id === id);
  if (!x) return;
  const s = ST[x.st];
  const kv = [
    ['Department', esc(deptName(x.dept))],
    ['Status', `<span class="o-badge ${s.badge}">${s.word}</span>`],
    ['Value', x.p ? `${PRIO[x.p]}` : '—'],
    ['Effort', x.h != null ? `${hrs(x.h)} <span class="o-badge est">Estimate</span>` : 'not estimated'],
  ].map((r) => `<dt>${r[0]}</dt><dd>${r[1]}</dd>`).join('');
  const block = (h, t) => (t ? `<div class="dc-dz"><h3>${h}</h3><p>${esc(t)}</p></div>` : '');
  sheet({ title: x.title, html: `<p class="dc-did">${esc(x.id)}</p><dl class="o-kv">${kv}</dl>`
    + (x.st === 'blocked' ? block('Blocked by', x.why || 'the plan file gives no reason') : '')
    + block('Why it matters', x.value) + block('Next step', x.next) + block('Done when', x.accept)
    + '<p class="o-note">From the plan file (omega/data/backlog.json). Read only: nothing here changes the plan.</p>' });
  try { history.replaceState(null, '', '#' + encodeURIComponent(x.id)); } catch (e) { /* fine */ }
}

/** HUD: the four chambers of the painting carry the four real counts (Immersive, decorative: the same numbers are in the page) */
const CHAMBERS = [['done', 'Done', 0.245, 0.27], ['moving', 'Moving', 0.765, 0.27], ['blocked', 'Blocked', 0.235, 0.475], ['todo', 'To do', 0.765, 0.475]];
function hud() {
  const sc = document.querySelector('.o-scene');
  if (!sc || !P) return;
  let h = sc.querySelector('.dc-hud');
  if (!h) { h = document.createElement('div'); h.className = 'dc-hud'; sc.appendChild(h); }
  const W = innerWidth, H = innerHeight * 1.18, iw = 430, ih = 929;
  const k = Math.max(W / iw, H / ih), dw = iw * k, ox = (W - dw) / 2;
  h.innerHTML = CHAMBERS.map((c) => `<div class="o-label dc-lab ${c[0]}" style="left:${(ox + c[2] * dw).toFixed(1)}px;top:${(c[3] * ih * k).toFixed(1)}px"><span>${c[1]}</span><b>${fmt.int(P.c[c[0]])}</b></div>`).join('');
  // the window shows the chambers down to the lower pair, then the glass begins
  const win = $('dcWindow');
  if (win) { const top = win.getBoundingClientRect().top + (window.scrollY || 0); win.style.height = Math.max(150, Math.min(430, Math.round(0.53 * ih * k - top))) + 'px'; }
}

function drawAll() { drawSum(); drawDepts(); drawChips(); drawList(); }

function wire() {
  document.addEventListener('click', (e) => {
    const t = e.target.closest('[data-st],[data-dept],[data-dept-off],[data-id]');
    if (!t || !P) return;
    if (t.dataset.id) { dossier(t.dataset.id); return; }
    if (t.dataset.deptOff) F.dept = '';
    else if (t.dataset.dept) { F.dept = F.dept === t.dataset.dept ? '' : t.dataset.dept; jump(); }
    else if (t.hasAttribute('data-st')) { F.st = t.dataset.st; if (t.classList.contains('dc-st')) jump(); }
    F.shown = PAGE; drawAll();
  });
  $('dcQ').addEventListener('input', () => { F.q = $('dcQ').value; F.shown = PAGE; drawList(); });
  $('dcClear').onclick = () => { $('dcQ').value = ''; F.q = ''; F.shown = PAGE; drawList(); $('dcQ').focus(); };
  $('dcMore').onclick = () => { F.shown += PAGE; drawList(); };
  let rt = 0, tk = false;
  addEventListener('resize', () => { clearTimeout(rt); rt = setTimeout(hud, 150); });
  // the chamber labels belong to the painting: they fade as the glass scrolls over it
  addEventListener('scroll', () => {
    if (tk) return; tk = true;
    requestAnimationFrame(() => { tk = false; const h = document.querySelector('.dc-hud'), w = $('dcWindow');
      if (h) h.style.opacity = String(Math.max(0, 1 - (window.scrollY || 0) / Math.max(120, (w ? w.offsetHeight : 300) * 0.7)).toFixed(2)); });
  }, { passive: true });
}
function jump() {
  const s = $('dcWorkSec');
  if (!s) return;
  const reduce = (() => { try { return matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (e) { return true; } })();
  requestAnimationFrame(() => s.scrollIntoView({ behavior: reduce || mode() === 'terminal' ? 'auto' : 'smooth', block: 'start' }));
}

async function start() {
  boot({ art: 'bg-pantheon', nav: 'more', motes: 'gold', glows: [[50, 30, 210, 'v'], [20, 34, 150, 'g', 1.6], [80, 34, 150, 'v', 3.2]] });
  wire();
  try { const q = new URLSearchParams(location.search).get('q'); if (q) { F.q = q.slice(0, 60); $('dcQ').value = F.q; } } catch (e) { /* none */ }
  const [B, S] = await Promise.all([getJSON('omega/data/backlog.json'), getJSON('omega/data/shipped.json')]);
  P = planOf(B);
  const age = $('dcAge');
  if (!P) { age.className = 'o-fresh stale'; age.textContent = 'waiting for data'; }
  else if (tsec(P.built)) fresh(age, P.built, 2 * 86400, 'plan');
  else { age.className = 'o-fresh'; age.textContent = 'plan file · no build time'; }
  drawAll(); drawShip(S); hud();
  const h = decodeURIComponent((location.hash || '').slice(1));
  if (h && P && P.items.some((x) => x.id === h)) dossier(h);
  window.OMEGA_DEV.ready = true;
}

window.OMEGA_DEV = { statusOf, valueOf, planOf, shortName, sortItems, filterItems, shippedOf, get plan() { return P; }, ready: false };
start();
