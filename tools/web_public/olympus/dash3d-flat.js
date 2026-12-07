// OLYMPUS DASH 3D, the 2D pictures (tools/web_public/olympus/dash3d-flat.js, night-dash3dB 2026-12-07). ES module, NO three.js.
// Drawn by olympus/dash3d.js on LITE / 3D Off / no WebGL / a weak phone / after the 3D stepped down on slow frames. The same rows as the 3D
// (dash3d-data.js), still (no animation), plain links: every building / stage / app is one tap. Text only through textContent.
import * as DATA from './dash3d-data.js';

const h = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
function sum(el, text) { let s = el.querySelector('.d3-sum'); if (!s) { s = h('p', 'd3-sum'); el.insertBefore(s, el.querySelector('.d3-cap')); } s.textContent = text; }
function cap(el, title, line) { const c = el.querySelector('.d3-cap'); if (!c) return; c.textContent = ''; if (!title) { c.removeAttribute('data-on'); return; } c.setAttribute('data-on', '1'); c.appendChild(h('b', '', title)); if (line) c.appendChild(h('span', '', line)); }

async function city(el, ctx, stage) {
  const D = await DATA.feeds(ctx.base);
  sum(el, `${D.rows.length} feeds in ${D.districts.length} districts · ${D.fresh} inside their fresh window · taller = fresher`);
  if (!D.rows.length) { cap(el, 'No feeds', D.err || 'No status card could be read.'); return {}; }
  const box = h('div', 'd3f-city');
  D.districts.forEach((name) => {
    const d = h('div', 'd3f-dist'); d.appendChild(h('b', '', name));
    const row = h('div', 'd3f-bars');
    D.rows.filter((r) => r.district === name).forEach((r) => {
      const a = h('a', 'd3f-bld'); a.href = r.href; a.style.setProperty('--h', Math.round((r.h / 3.65) * 100) + '%'); a.style.setProperty('--c', DATA.levelColor(r.level));
      if (r.live) a.classList.add('live');
      a.setAttribute('aria-label', `${r.label}: updated ${DATA.ageWords(r.age)}, ${r.status}`); a.title = `${r.label} · ${DATA.ageWords(r.age)}`;
      row.appendChild(a);
    });
    d.appendChild(row); box.appendChild(d);
  });
  stage.appendChild(box);
  return { info: () => ({ kind: 'city', flat: true, feeds: D.rows.length }) };
}

function funnel(el, ctx, stage) {
  const box = h('div', 'd3f-funnel'); stage.appendChild(box);
  const draw = () => {
    const st = DATA.pipe(el.getAttribute('data-d3-read'), document), sh = DATA.shares(st);
    box.textContent = '';
    st.forEach((s, k) => {
      const a = h('a', 'd3f-stage'); a.href = el.getAttribute('data-d3-go') || '#pipeH';
      a.style.setProperty('--w', Math.max(6, Math.round((k ? sh[k] : (s.n > 0 ? 1 : 0)) * 100)) + '%');
      if (k === st.length - 1) a.classList.add('last');
      a.appendChild(h('span', '', s.label)); a.appendChild(h('b', '', s.n == null ? '-' : String(s.n)));
      box.appendChild(a);
    });
    cap(el, st[0] && st[0].n > 0 ? '' : 'No leads yet', st[0] && st[0].n > 0 ? '' : 'The funnel fills as the pipeline above does.');
    return st;
  };
  const st = draw();
  const mo = new MutationObserver(draw);
  st.forEach((s) => { const e = document.querySelector(s.sel); if (e) mo.observe(e, { childList: true, characterData: true, subtree: true }); });
  return { info: () => ({ kind: 'funnel', flat: true }), dispose: () => mo.disconnect() };
}

async function ring(el, ctx, stage) {
  const arena = el.getAttribute('data-d3-arena') || (/[?&]a=([a-z]+)/.exec(location.search) || [])[1] || 'nq';
  const D = await DATA.apps(arena, ctx.base);
  sum(el, D.rows.length ? `${D.rows.length} ${arena === 'az' ? 'live apps' : 'app' + (D.rows.length === 1 ? '' : 's') + (D.name ? ' in ' + D.name : '')}` : (D.err || 'No apps here yet.'));
  const box = h('div', 'd3f-ring');
  D.rows.forEach((a) => { const x = h('a', 'd3f-app'); x.href = a.href; x.style.setProperty('--c', a.colour); x.appendChild(h('i', '', a.glyph)); x.appendChild(h('span', '', a.label)); box.appendChild(x); });
  stage.appendChild(box);
  return { info: () => ({ kind: 'ring', flat: true, apps: D.rows.length }) };
}

async function emblem(el, ctx, stage) {
  const A = await DATA.card(el.getAttribute('data-d3-json') || '', el.getAttribute('data-d3-app') || (ctx.O && ctx.O.app) || '', ctx.base, { name: el.getAttribute('data-d3-name') || '', glyph: el.getAttribute('data-d3-glyph') || '' });
  const box = h('div', 'd3f-emblem');
  const m = h('i', 'd3f-medal', A.glyph); m.style.setProperty('--c', A.colour); m.style.setProperty('--s', A.level ? DATA.levelColor(A.level) : DATA.COLORS.violet); m.setAttribute('aria-hidden', 'true');
  box.appendChild(m);
  const k = h('div', 'd3f-kpis'); A.kpis.forEach((x) => { const p = h('span', 'd3f-kpi'); p.appendChild(h('small', '', x.label)); p.appendChild(h('b', '', x.value)); k.appendChild(p); });
  box.appendChild(k); stage.appendChild(box);
  if (A.status) cap(el, A.name + ': ' + A.status, A.t ? 'updated ' + DATA.ageWords(Date.now() / 1000 - A.t) : '');
  return { info: () => ({ kind: 'emblem', flat: true, kpis: A.kpis.length }) };
}

const KINDS = { city, funnel, ring, emblem };
export async function mount(el, ctx) {
  const stage = el.querySelector('.d3-stage'); if (stage) stage.textContent = '';
  const api = await (KINDS[ctx.kind] || emblem)(el, ctx, stage);
  return api || {};
}
