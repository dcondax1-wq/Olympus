/* the workshop (dev.html): a stand-in planner around the real host, on made-up data. ?m=focus or ?m=focus,habits = those parts (plx/<id>.js),
 * ?m=all = manifest.json, nothing = the sample part. &data=normal|empty|huge &now=2026-12-26T09:30 &panel=0 &theme=dark. PLX_CHECK() = the checks. */
/* the planner's own copies, at the versions planner.js uses today */
const src = await (await fetch('../planner.js', { cache: 'no-store' })).text(), at = (f) => import(`../${f}?v=${new RegExp(f.replace('.', '\\.') + '\\?v=(\\w+)').exec(src)[1]}`);
const C = await at('plancore.js'), ui = await at('planui.js');
import * as host from './host.js?v=2';
import { sample } from './dev-data.js?v=1';
const { h, clear, A } = ui, q = new URLSearchParams(location.search), DEV = window.PLX_DEV, H = document.documentElement, $ = (id) => document.getElementById(id);
const want = (q.get('m') || 'sample').split(',').map((s) => s.trim()).filter((s) => /^[a-z][a-z0-9-]*$/.test(s)), data = ['empty', 'huge'].includes(q.get('data')) ? q.get('data') : 'normal';

/* the data: kept between reloads (to test that a part remembers), made fresh when the kind changes or on Start over */
const MARK = 'plx.dev.kind', stamp = data + '|' + ui.now().day;
if (localStorage.getItem(MARK) !== stamp || q.has('fresh')) { window.PLX_CLEAN(); const s = sample(data, C, ui.now().day); A.tasks = s.tasks; A.st = s.st; ui.save(); localStorage.setItem(MARK, stamp); }
ui.load(); A.day = ui.now().day;

/* the parts under test: read from the files themselves, no manifest line needed */
DEV.give(want[0] === 'all' ? fetch('manifest.json', { cache: 'no-store' }).then((r) => r.json()) : Promise.all(want.map((id) => import(`./${id}.js?v=1`).then((ns) => {
  const m = ns.default || {}; return { id: m.id || id, title: m.title || id, line: m.line || '', src: `./${id}.js?v=1`, slots: m.slots || [], order: m.order, page: typeof m.page === 'function', fold: m.fold, hours: m.hours };
}, (e) => { DEV.note('error', { id, what: 'load', e }); return { id, title: id, line: '', src: `./${id}.js?v=1`, slots: ['today-mid'], page: true }; }))).then((modules) => ({ v: 1, modules })));

/* the stand-in planner: five pages with their places, redrawn from nothing each time, exactly as planner.js does */
const PAGES = { daily: ['Today', 'today-top', 'today-mid', 'today-end'], weekly: ['This week', 'week-top', null, 'week-end'], goals: ['Goals', 'goals-top', null, 'goals-end'], tasks: ['Later', 'later-top', null, null], more: ['More', 'more-top', null, null] };
const slot = (s) => (s ? ui.slot(s) : null);
function body(r) {
  const T = ui.now().day, L = r === 'goals' ? null : A.tasks.filter((t) => (r === 'daily' ? C.isToday(t, T) || C.isOverdue(t, T) : r === 'weekly' ? !t.done && t.due > T : !t.done && !t.due)).slice(0, 6), p = ui.wcPanel({ icon: r === 'goals' ? 'target' : 'checklist', title: r === 'goals' ? 'Goals' : 'Tasks', side: 'the planner itself' });
  p.appendChild(r === 'goals' ? (A.st.goals.length ? h('ul', { class: 'wc-list' }, A.st.goals.map((g) => h('li', { class: 'wc-row' }, h('div', { class: 'main' }, h('span', { class: 't', text: g.title }))))) : ui.wcEmpty('No goals yet.')) : ui.taskList(L, T, {}, 'Nothing here.')); return p;
}
let xp = null;
function render() {
  if (A.drag) { A.drag.late = true; return; }
  const v = $('view'), y = scrollY, bk = $('wcBack'), isX = A.route === 'x'; bk.hidden = !isX; H.dataset.pl = 'page';
  document.querySelectorAll('#wcNav a').forEach((a) => { if (a.dataset.r === A.route) a.setAttribute('aria-current', 'page'); else a.removeAttribute('aria-current'); });
  if (xp && (!isX || xp.id !== A.sub)) { host.leave(xp.id, xp.el); xp = null; }
  if (isX) { if (xp) return; clear(v); const el = h('div', { class: 'wc-x wc-stack' }); v.appendChild(el); xp = { id: A.sub, el }; $('wcTitle').textContent = A.sub; host.page(A.sub, el).then((r) => { if (r) { $('wcTitle').textContent = r.title; $('wcSub').textContent = r.line; } else el.appendChild(ui.wcEmpty('There is no such part.')); }); return; }
  const p = PAGES[A.route]; clear(v); $('wcTitle').textContent = p[0]; $('wcSub').textContent = 'Workshop: made-up data';
  v.append(...[slot(p[1]), body(A.route), slot(p[2]), slot(p[3])].filter(Boolean)); host.scan(v); scrollTo({ top: y, behavior: 'instant' });
}
const parse = (x) => { const [r, s] = String(x || '').replace(/^#/, '').split('?')[0].split('/'); return r === 'x' && s ? [r, s] : [PAGES[r] ? r : 'daily', '']; };
[A.route, A.sub] = parse(location.hash); A.render = render;
A.go = function go(k, params) { [A.route, A.sub] = parse(k); if (params && params.day) A.day = params.day; const w = '#' + A.route + (A.sub ? '/' + A.sub : ''); if (location.hash.split('?')[0] !== w) history.replaceState(null, '', location.pathname + location.search + w); render(); scrollTo(0, 0); };
addEventListener('hashchange', () => { const [r, s] = parse(location.hash); if (r !== A.route || s !== A.sub) A.go(s ? r + '/' + s : r); });
if (A.route === 'x' && !location.hash.startsWith('#x/' + A.sub)) history.replaceState(null, '', location.pathname + location.search + '#x/' + A.sub);
render(); host.start({ C, ui, A, go: A.go, toast: ui.toast, sheet: ui.sheet, render });

/* ------------------------------------------------------------------ the checks: what the brief asks of every screen, measured */
const rgb = (s) => { const m = /rgba?\(([^)]+)\)/.exec(s); if (!m) return null; const v = m[1].split(/[,/ ]+/).filter(Boolean).map(Number); return [v[0], v[1], v[2], v[3] == null ? 1 : v[3]]; };
const over = (a, b) => [0, 1, 2].map((i) => a[i] * a[3] + b[i] * (1 - a[3])).concat(1), lum = (c) => { const f = c.slice(0, 3).map((x) => { x /= 255; return x <= .03928 ? x / 12.92 : ((x + .055) / 1.055) ** 2.4; }); return .2126 * f[0] + .7152 * f[1] + .0722 * f[2]; };
function ground(el) { const st = []; for (let e = el; e; e = e.parentElement) { const cs = getComputedStyle(e); if (cs.backgroundImage !== 'none') return null; const c = rgb(cs.backgroundColor); if (c && c[3] > 0) { st.push(c); if (c[3] === 1) break; } } let b = [255, 255, 255, 1]; for (const c of st.reverse()) b = over(c, b); return b; }
window.PLX_CHECK = () => {
  const out = [], root = document.querySelector('.wc-x') ? [document.querySelector('.wc-x')] : [...document.querySelectorAll('.plx-mod:not([data-mod="parts"])')], add = (k, el, t) => out.push({ k, t, el, at: (el.closest('[data-mod]') || {}).dataset ? el.closest('[data-mod]') && el.closest('[data-mod]').dataset.mod : 'page' });
  const name = (e) => (e.getAttribute('aria-label') || e.textContent || e.className || e.tagName).toString().trim().replace(/\s+/g, ' ').slice(0, 44);
  if (H.scrollWidth > innerWidth + 1) out.push({ k: 'sideways', t: `the page scrolls sideways: ${H.scrollWidth} px wide on a ${innerWidth} px screen`, el: document.body, at: 'page' });
  for (const r of root) for (const e of r.querySelectorAll('*')) {
    const b = e.getBoundingClientRect(), cs = getComputedStyle(e); if (!b.width || !b.height || cs.visibility === 'hidden' || e.closest('.vh, [aria-hidden="true"]')) continue;
    if (e.matches('button, a[href], input:not([type=hidden]), select, textarea, summary, [role=button], [role=slider], [role=switch]') && !e.disabled) {
      if (b.height < 43.5 || b.width < 43.5) add('tap', e, `"${name(e)}" is ${Math.round(b.width)} x ${Math.round(b.height)}, needs 44 x 44`);
      if (!(e.getAttribute('aria-label') || e.textContent.trim() || e.title || (e.labels && e.labels.length) || e.getAttribute('aria-labelledby'))) add('name', e, `a ${e.tagName.toLowerCase()} without a name for a screen reader`);
      if (/^(INPUT|SELECT|TEXTAREA)$/.test(e.tagName) && !/^(checkbox|radio|range|file)$/.test(e.type) && parseFloat(cs.fontSize) < 16) add('zoom', e, `"${name(e)}": text ${cs.fontSize}, an iPhone zooms in under 16 px`);
    }
    if ([...e.childNodes].some((n) => n.nodeType === 3 && n.data.trim())) {
      const fs = parseFloat(cs.fontSize); if (fs < 12.9) add('small', e, `"${name(e)}" is ${fs} px, needs 13`);
      const g = ground(e), c = rgb(cs.color); if (g && c && !e.disabled) { const a = lum(over(c, g)), z = lum(g), k = (Math.max(a, z) + .05) / (Math.min(a, z) + .05), big = fs >= 24 || (fs >= 18.6 && Number(cs.fontWeight) >= 700); if (k < (big ? 3 : 4.5) - .02) add('contrast', e, `"${name(e)}" ${k.toFixed(1)}:1, needs ${big ? 3 : 4.5}:1`); }
      if (/(^|,)\s*serif|Georgia|Times/i.test(cs.fontFamily.replace(/sans-serif/g, ''))) add('serif', e, `"${name(e)}" uses a serif font`);
      if (cs.overflow !== 'visible' && e.scrollWidth > e.clientWidth + 1 && cs.textOverflow === 'ellipsis') add('cut', e, `"${name(e)}" is cut off`);
    }
  }
  for (const l of DEV.log) { if (l.type === 'error') out.push({ k: 'error', at: l.id, t: `${l.what}: ${(l.e && l.e.message) || l.e}` }); if (l.type === 'mounted' && l.ms > 100) out.push({ k: 'slow', at: l.id, t: `mount took ${Math.round(l.ms)} ms, aim for under 100` }); if (l.type === 'updated' && l.ms > 16) out.push({ k: 'slow', at: l.id, t: `update took ${Math.round(l.ms)} ms, aim for under 16` }); }
  for (const w of (DEV.log.find((l) => l.type === 'manifest') || { bad: [] }).bad) out.push({ k: 'manifest', at: '', t: w });
  const seen = new Set(); return out.filter((x) => { const k = x.k + x.t; return !seen.has(k) && seen.add(k); });
};
window.PLX_READY = () => { const P = window.OlyPlx; if (!P || !DEV.log.some((l) => l.type === 'manifest')) return false; if (A.route === 'x' && !P.page()) return false; if (P.page()) return DEV.log.some((l) => (l.type === 'paged' || l.type === 'error') && l.id === P.page().id) || P.page().id === 'parts'; return P.parts().every((p) => p.at.every((a) => ['on', 'bad', 'fold'].includes(a.state))); };

/* ------------------------------------------------------------------ the tools */
const dv = $('dv'); if (q.get('panel') === '0') dv.hidden = true;
const set = (k, v) => { const u = new URL(location.href); if (v == null) u.searchParams.delete(k); else u.searchParams.set(k, v); location.href = u.href; };
const pick = (k, cur, opts) => opts.map(([v, l]) => h('button', { type: 'button', 'aria-pressed': String(cur === v), onclick: () => set(k, v) }, l));
const found = h('ul', { 'aria-live': 'polite' }), logEl = h('pre', { text: 'nothing yet' });
const check = () => { document.querySelectorAll('.dv-hit').forEach((e) => e.classList.remove('dv-hit')); const L = window.PLX_CHECK(); clear(found); if (!L.length) found.appendChild(h('li', { class: 'ok', text: 'Nothing found: taps, text size, contrast, names, width, speed and errors are fine here.' })); L.slice(0, 40).forEach((x) => { if (x.el && x.el !== document.body) x.el.classList.add('dv-hit'); found.appendChild(h('li', { class: 'bad', text: `${x.at ? x.at + ': ' : ''}${x.t}` })); }); };
const when = h('input', { type: 'datetime-local', 'aria-label': 'Pretend it is', value: (q.get('now') || '').slice(0, 16), onchange: (e) => set('now', e.target.value || null) });
dv.appendChild(h('details', { open: innerWidth >= 1100 }, h('summary', { text: 'Workshop: ' + want.join(', ') }), h('div', { class: 'in' },
  h('div', { class: 'r' }, h('b', { text: 'Data' }), pick('data', data, [['normal', 'Normal'], ['empty', 'Empty phone'], ['huge', '600 tasks']])),
  h('div', { class: 'r' }, h('b', { text: 'Time' }), when),
  h('div', { class: 'r' }, h('b', { text: 'Page' }), want.filter((x) => x !== 'all').map((id) => h('button', { type: 'button', onclick: () => window.OlyPlx.go('x/' + id) }, 'Page of ' + id)), h('button', { type: 'button', onclick: () => window.OlyPlx.go('x/parts') }, 'Parts list')),
  h('div', { class: 'r' }, h('b', { text: 'Try' }), h('button', { type: 'button', onclick: () => { for (let i = 0; i < 20; i++) A.render(); } }, 'Redraw 20 times'), h('button', { type: 'button', onclick: () => { const t = A.tasks.find((x) => !x.done); if (t) ui.toggleDone(t.id); } }, 'Tick a task'), h('button', { type: 'button', onclick: () => H.classList.toggle('dv-marks') }, 'Show the places'), h('button', { type: 'button', onclick: () => { window.PLX_CLEAN(); set('fresh', null); location.reload(); } }, 'Start over')),
  h('div', { class: 'r' }, h('button', { type: 'button', onclick: check }, 'Check this screen')), found, logEl)));
DEV.draw = () => { logEl.textContent = DEV.log.slice(-14).map((l) => l.type + ' ' + [l.id, l.slot, l.what, l.ms != null ? l.ms.toFixed(1) + ' ms' : '', l.ev, l.e && (l.e.message || l.e)].filter(Boolean).join(' · ')).join('\n') || 'nothing yet'; }; DEV.draw();
