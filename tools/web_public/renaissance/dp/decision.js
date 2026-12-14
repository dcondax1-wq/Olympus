// Decision Network (dp-strategy 2026-12-14, Data Port Infinity §7). dp/data/decision.json (tools/dp/decision_build.py): the Decide
// cards, the owner steps and the owner decisions recorded in chat, each with its alternatives, assumptions, the study's HYPOTHETICAL
// outcome (an estimate before the decision, dashed) and the ACTUAL outcome from the record (solid), lessons and related decisions.
// One map of all of them (area x date), then ONE decision in focus at a time: tap a related decision to move the focus along.
import { mountShell, load, esc, icon, h, sourceLine } from './dpshell.js?v=1';

const { main } = mountShell({ id: 'decision' });
const SVGNS = 'http://www.w3.org/2000/svg';
const D = await load('decision');
const RESOLVED = new Set(['yes', 'decided', 'no']), RETIRED = new Set(['superseded', 'done']), PENDING = new Set(['open', 'waiting', 'later']);
const ORDER = ['open', 'waiting', 'later', 'step', 'yes', 'decided', 'no', 'done', 'superseded'];
const markClass = (s) => (PENDING.has(s) ? 'open' : s === 'no' ? 'no' : RETIRED.has(s) ? 'retired' : s === 'step' ? 'step' : '');
const signUsd = (v) => (v == null ? '—' : (v > 0 ? '+$' : v < 0 ? '-$' : '$') + Math.abs(v).toLocaleString('en-US'));
const reduced = () => document.documentElement.dataset.dpMotion !== 'full';

if (!D || !Array.isArray(D.decisions) || !D.decisions.length) {
  main.append(h('div', { class: 'dp-empty' }, 'The decision file (dp/data/decision.json) is not on the site yet. It is built by <code>tools/dp/decision_build.py</code> from the Decide cards and the state notes.'));
  window.DP_DECISION = { ready: () => true };
} else {
  start();
}

function el(tag, attrs, parent) {
  const e = document.createElementNS(SVGNS, tag);
  for (const [k, v] of Object.entries(attrs || {})) if (v != null) e.setAttribute(k, v);
  if (parent) parent.append(e);
  return e;
}
function txt(parent, x, y, s, cls, anchor) {
  const t = el('text', { x: +x.toFixed(1), y: +y.toFixed(1), class: cls, 'text-anchor': anchor || 'start' }, parent);
  t.textContent = s;
  return t;
}
/** wrap to at most `lines` lines of about `n` characters (the last one gets an ellipsis when cut) */
function wrap(s, n, lines) {
  const words = String(s || '').replace(/\s+/g, ' ').trim().split(' ');
  const out = [];
  let cur = '';
  for (const w of words) {
    if ((cur + ' ' + w).trim().length <= n) cur = (cur + ' ' + w).trim();
    else { if (cur) out.push(cur); cur = w.length > n ? w.slice(0, n - 1) + '…' : w; }
    if (out.length === lines) break;
  }
  if (out.length < lines && cur) out.push(cur);
  const full = out.join(' ').length < String(s || '').trim().length;
  if (full && out.length) out[out.length - 1] = out[out.length - 1].replace(/[.,;:…]?$/, '').slice(0, n - 1) + '…';
  return out.slice(0, lines);
}

function start() {
  const all = D.decisions;
  const byId = new Map(all.map((d) => [d.id, d]));
  const areas = (D.areas || []).filter((a) => all.some((d) => d.area === a.id));
  const cnt = (f) => all.filter(f).length;

  main.append(h('div', { class: 'dc-stats', role: 'list' }, [
    [all.length, 'decisions on record'], [cnt((d) => PENDING.has(d.status)), 'still open'], [cnt((d) => RESOLVED.has(d.status)), 'decided'],
    [cnt((d) => RETIRED.has(d.status)), 'replaced / done'],
  ].map(([v, l]) => `<div role="listitem"><b>${esc(v)}</b><span>${esc(l)}</span></div>`).join('')));

  const grid = h('div', { class: 'dc-grid' });
  const focusP = h('section', { class: 'dp-panel dc-panel dc-focus', 'aria-label': 'Decision in focus', id: 'focus' });
  main.append(grid);

  // ---- the map: lanes by area, x = the day it was asked ----
  const mapP = h('section', { class: 'dp-panel dc-panel', 'aria-label': 'All decisions' });
  mapP.append(h('h2', {}, `${icon('decision')}Every decision`));
  mapP.append(h('p', { class: 'dc-sub' }, 'One dot per decision, on the day it was asked. Lines join decisions that replace each other or rest on the same study. Tap a dot to focus it.'));
  const mapWrap = h('div');
  mapP.append(mapWrap);
  const mk = (cls) => `<svg viewBox="0 0 12 12" aria-hidden="true"><circle cx="6" cy="6" r="4" class="${cls}" style="stroke-width:1.2;stroke:${cls === 'retired' ? 'var(--dp-text3)' : cls === 'no' ? 'var(--dp-text2)' : 'var(--dp-edge)'};fill:${cls === '' ? 'var(--dp-edge)' : cls === 'no' ? 'var(--dp-text2)' : 'var(--dp-bg)'}"/></svg>`;
  mapP.append(h('div', { class: 'dc-legend' }, `<span>${mk('open')}open</span><span>${mk('')}decided yes</span><span>${mk('no')}decided no</span><span>${mk('retired')}replaced / done</span><span><svg viewBox="0 0 12 12" aria-hidden="true"><rect x="2" y="2" width="8" height="8" style="fill:var(--dp-bg);stroke:var(--dp-text2);stroke-width:1.2"/></svg>owner step</span>`));
  grid.append(mapP, focusP);

  const days = [...new Set(all.map((d) => d.added).filter(Boolean))].sort();
  const t0 = Date.parse(days[0] + 'T12:00:00Z'), t1 = Date.parse(days[days.length - 1] + 'T12:00:00Z');
  const span = Math.max(1, Math.round((t1 - t0) / 864e5));
  let mapSvg = null, lastW = 0;
  const drawMap = () => {
    const W = Math.round(mapWrap.clientWidth);
    if (!W || W === lastW) return;
    lastW = W;
    mapSvg = map(W);
    mapWrap.replaceChildren(mapSvg);
    if (cur) mark(cur.id);
  };
  function map(W) {
    const undated = all.some((d) => !d.added);
    const left = 6, right = W - (undated ? 34 : 8), nodate = W - 8;     // undated decisions sit in their own column at the right edge
    const xOf = (day) => (day ? left + ((Date.parse(day + 'T12:00:00Z') - t0) / 864e5 / span) * (right - left) : nodate);
    const lanes = [];
    let y = 4;
    for (const a of areas) {
      const items = all.filter((d) => d.area === a.id);
      const stack = new Map();
      for (const d of items.sort((p, q) => (p.added || 'z').localeCompare(q.added || 'z') || ORDER.indexOf(p.status) - ORDER.indexOf(q.status) || (p.id < q.id ? -1 : 1))) {
        const k = d.added || '-';
        stack.set(k, (stack.get(k) || 0) + 1);
        d._i = stack.get(k) - 1;
      }
      const maxS = Math.max(1, ...stack.values());
      lanes.push({ a, y, items, h: 18 + maxS * 11 + 4 });
      y += 18 + maxS * 11 + 4 + 6;
    }
    const H = y + 18;
    const s = el('svg', { class: 'dc-svg', viewBox: `0 0 ${W} ${H}`, width: W, height: H, role: 'img', 'aria-label': `${all.length} decisions by area and date` });
    const gG = el('g', {}, s), gL = el('g', {}, s), gN = el('g', {}, s);
    const pos = new Map();
    for (const L of lanes) {
      el('line', { x1: 0, x2: W, y1: L.y + L.h + 3, y2: L.y + L.h + 3, class: 'grid' }, gG);
      txt(gG, 0, L.y + 10, L.a.title.toUpperCase(), 'lane');
      for (const d of L.items) pos.set(d.id, [xOf(d.added), L.y + 22 + d._i * 11]);
    }
    // date ticks: the first day, each Monday-ish week start, the last day
    const fmtD = (t) => new Date(t).toLocaleDateString('en-US', { month: 'short', day: 'numeric', timeZone: 'UTC' });
    const ticks = [];
    for (let t = t0; t <= t1 + 1; t += 7 * 864e5) ticks.push(t);
    if (t1 - ticks[ticks.length - 1] > 3 * 864e5) ticks.push(t1);
    for (const t of ticks) {
      const x = left + ((t - t0) / 864e5 / span) * (right - left);
      el('line', { x1: x, x2: x, y1: 0, y2: H - 16, class: 'grid', 'stroke-dasharray': '1 4' }, gG);
      txt(gG, x, H - 4, fmtD(t), 'tick', t === t0 ? 'start' : 'middle');
    }
    if (undated) { txt(gG, W, 10, 'NO DATE', 'lane', 'end'); el('line', { x1: nodate - 12, x2: nodate - 12, y1: 14, y2: H - 16, class: 'grid' }, gG); }
    const seen = new Set();
    for (const d of all) for (const r of d.related || []) {
      const a = pos.get(d.id), b = pos.get(r.id), key = [d.id, r.id].sort().join('|');
      if (!a || !b || seen.has(key)) continue;
      seen.add(key);
      const mx = (a[0] + b[0]) / 2, my = Math.min(a[1], b[1]) - 10 - Math.abs(a[0] - b[0]) * 0.12;
      el('path', { d: `M${a[0].toFixed(1)},${a[1].toFixed(1)} Q${mx.toFixed(1)},${my.toFixed(1)} ${b[0].toFixed(1)},${b[1].toFixed(1)}`, class: `lk${r.why === 'same evidence' ? ' ev' : r.why === 'named in its notes' ? ' nm' : ''}`, 'data-a': d.id, 'data-b': r.id }, gL);
    }
    for (const d of all) {
      const [x, y2] = pos.get(d.id);
      const g = el('g', { class: 'n', 'data-id': d.id }, gN);
      const c = markClass(d.status);
      if (d.status === 'step') el('rect', { x: x - 3.5, y: y2 - 3.5, width: 7, height: 7, class: `d ${c}` }, g);
      else el('circle', { cx: x, cy: y2, r: RETIRED.has(d.status) ? 3.2 : 4.2, class: `d ${c}` }, g);
      el('circle', { cx: x, cy: y2, r: 7.5, class: 'ring' }, g);
      const hit = el('circle', { cx: x, cy: y2, r: 9, class: 'hit' }, g);
      const tt = el('title', {}, hit); tt.textContent = d.short;
      hit.addEventListener('click', () => focus(d.id, true));
    }
    return s;
  }
  function mark(id) {
    if (!mapSvg) return;
    const d = byId.get(id), rel = new Set((d.related || []).map((r) => r.id));
    mapSvg.classList.add('f');
    mapSvg.querySelectorAll('g.n').forEach((g) => { g.classList.toggle('on', g.dataset.id === id); g.classList.toggle('nb', rel.has(g.dataset.id)); });
    mapSvg.querySelectorAll('.lk').forEach((p) => p.classList.toggle('on', p.dataset.a === id || p.dataset.b === id));
  }

  // ---- the focus network ----
  let cur = null, lastFW = 0;
  // groups of the focused decision's network (same content in both layouts)
  function groupsOf(d) {
    const G = {};
    G.alt = d.options.map((o) => ({ t: o.label, t2: [o.chosen ? 'chosen' : '', o.recommended ? 'recommended at the time' : ''].filter(Boolean).join(' · '), cls: o.chosen ? 'ac' : 'alt', full: o.chosen }));
    G.asm = d.assumptions.length ? d.assumptions.map((a) => ({ t: a.k, t2: a.text, cls: '' })) : [{ t: 'none recorded', cls: 'nr' }];
    G.hy = d.hypo.length ? d.hypo.map((x) => ({ t: `a YES ≈ ${signUsd(x.usd_month)} a month`, t2: x.label.replace(' market', ' (study)'), cls: 'hy' }))
      : d.hypo_text ? [{ t: 'study estimate (text below)', cls: 'hy' }] : [{ t: 'no study estimate', cls: 'nr' }];
    G.ac = [{ t: d.actual.label, t2: d.actual.date ? `on ${d.actual.date}` : (d.actual.note || ''), cls: 'ac', full: RESOLVED.has(d.status) || RETIRED.has(d.status), lines: 2 }];
    G.ls = d.lesson ? [{ t: d.lesson, cls: 'ls', lines: 2 }] : (RETIRED.has(d.status) || RESOLVED.has(d.status)) ? [{ t: 'none recorded', cls: 'nr' }] : [];
    G.nx = d.next || d.revisit ? [{ t: d.next || `revisit ${d.revisit}`, cls: 'nx', lines: 2 }] : [];
    G.rel = (d.related || []).filter((r) => byId.has(r.id)).map((r) => ({ t: byId.get(r.id).short, t2: r.why, cls: 'rel', id: r.id, lines: 2 }));
    return G;
  }
  function focusSvg(d, W) {
    const G = groupsOf(d);
    const narrow = W < 560;
    const HEAD = { alt: 'ALTERNATIVES', asm: 'ASSUMPTIONS', hy: 'HYPOTHETICAL', ac: 'ACTUAL', ls: 'LESSON', nx: 'NEXT', rel: 'RELATED DECISIONS' };
    const col = (keys) => { const out = []; for (const k of keys) if (G[k].length) { out.push({ head: HEAD[k] }); out.push(...G[k]); } return out; };
    let cx, rx, cols, nch, top;
    if (narrow) {                       // phone: the decision on the left, one fan of branches to the right (labels get the full width)
      cx = 20; top = 6;
      const x = Math.min(96, Math.round(W * 0.26));
      nch = Math.max(16, Math.floor((W - x - 12) / 5.6));
      cols = [{ x, side: 1, items: col(['alt', 'asm', 'hy', 'ac', 'ls', 'nx', 'rel']) }];
    } else {                            // wide: alternatives on top, assumptions + related left, outcomes right
      cx = W / 2; rx = Math.min(150, W * 0.2); top = d.options.length ? 64 : 16;
      nch = Math.max(16, Math.floor((cx - rx - 14) / 5.6));
      cols = [{ x: cx - rx, side: -1, items: col(['asm', 'rel']) }, { x: cx + rx, side: 1, items: col(['hy', 'ac', 'ls', 'nx']) }];
    }
    const rowH = (it) => (it.head ? 16 : Math.max(it.cls === 'rel' ? 44 : 0, wrap(it.t, nch, it.lines || 1).length * 12 + (it.t2 ? 12 : 0) + 7));
    const colH = (arr) => arr.reduce((s, it) => s + rowH(it), 0);
    const inner = Math.max(90, ...cols.map((c) => colH(c.items)));
    const H = Math.round(top + inner + 10);
    const cy = top + inner / 2;
    const s = el('svg', { class: 'dc-svg dc-fsvg', viewBox: `0 0 ${W} ${H}`, width: W, height: H, role: 'group', 'aria-label': `Network of: ${d.short}` });
    const gE = el('g', {}, s), gN = el('g', {}, s);
    el('circle', { cx, cy, r: 15, class: 'ch' }, gN);
    el('circle', { cx, cy, r: 6.5, class: 'c' }, gN);
    const stl = (d.status_label || d.status).split(':')[0].toUpperCase();
    if (narrow) txt(gN, cx - 12, cy + 27, stl.split(' ')[0], 'cl', 'start');
    else txt(gN, cx, cy + 30, stl, 'cl', 'middle');
    if (!narrow && d.options.length) {
      txt(gN, cx, 11, 'ALTERNATIVES', 'k', 'middle');
      const sp = Math.min(110, (W - 40) / d.options.length);
      G.alt.forEach((o, i) => {
        const x = cx + (i - (G.alt.length - 1) / 2) * sp, y = 46;
        el('path', { d: `M${cx},${cy - 7} C${cx},${(cy + y) / 2} ${x},${(cy + y) / 2 + 6} ${x},${y + 5}`, class: `e${o.full ? ' ac' : ''}` }, gE);
        el('circle', { cx: x, cy: y, r: 4.5, class: `nd${o.full ? ' full' : ''}` }, gN);
        if (/recommended/.test(o.t2)) el('circle', { cx: x, cy: y, r: 8, class: 'rec' }, gN);
        txt(gN, x, 31, o.t + (o.full ? ' · chosen' : /recommended/.test(o.t2) ? ' · rec.' : ''), 't', 'middle');
      });
    }
    for (const c of cols) {
      const { x, side } = c;
      let y = cy - colH(c.items) / 2;
      const an = side < 0 ? 'end' : 'start';
      for (const it of c.items) {
        if (it.head) { txt(gN, x - side * 6, y + 11, it.head, 'k', an); y += rowH(it); continue; }
        const ny = y + 8, cls = it.cls;
        const lines = wrap(it.t, nch, it.lines || 1);
        const edge = cls === 'hy' ? 'e hy' : cls === 'ac' ? 'e ac' : cls === 'nr' ? 'e nr' : 'e';
        const x0 = cx + side * 6.5, k1 = narrow ? (x - cx) * 0.5 : rx * 0.55;
        el('path', { d: `M${x0},${cy} C${x0 + side * k1},${cy} ${x - side * k1 * 0.8},${ny} ${x},${ny}`, class: edge }, gE);
        const g = el('g', cls === 'rel' ? { class: 'rel', tabindex: '0', role: 'button', 'aria-label': `Focus: ${it.t}` } : {}, gN);
        el('circle', { cx: x, cy: ny, r: cls === 'ac' ? 5 : 4, class: `nd${it.full ? ' full' : ''}${cls === 'hy' ? ' hy' : ''}${cls === 'nr' ? ' nr' : ''}` }, g);
        if (cls === 'alt' && /recommended/.test(it.t2)) el('circle', { cx: x, cy: ny, r: 8, class: 'rec' }, g);
        const tx = x + side * 10;
        lines.forEach((ln, i) => txt(g, tx, ny + 3.5 + i * 12, ln, cls === 'nr' ? 'mute' : 't', an));
        if (it.t2) txt(g, tx, ny + 3.5 + lines.length * 12, wrap(it.t2, nch, 1)[0] || '', 't2', an);
        if (cls === 'rel') {
          el('rect', { x: side < 0 ? 0 : x - 10, y, width: side < 0 ? x + 10 : W - x + 10, height: rowH(it), class: 'hit' }, g);
          const go = () => focus(it.id, false);
          g.addEventListener('click', go);
          g.addEventListener('keydown', (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); go(); } });
        }
        y += rowH(it);
      }
    }
    return s;
  }

  const fHead = h('div'), fWrap = h('div'), fDet = h('div', { class: 'dc-det' });
  focusP.append(h('h2', {}, `${icon('decision')}In focus`), fHead, fWrap, fDet);
  const drawFocus = (force) => {
    const W = Math.round(fWrap.clientWidth);
    if (!W || !cur || (!force && W === lastFW)) return;
    lastFW = W;
    fWrap.replaceChildren(focusSvg(cur, W));
  };
  function detail(d) {
    const p = (label, v) => (v ? `<p><b>${esc(label)}:</b> ${esc(v)}</p>` : '');
    const area = (areas.find((a) => a.id === d.area) || {}).title || d.area;
    fHead.innerHTML = `<h3>${esc(d.question)}</h3><p class="meta">${esc(area)} · ${esc(d.kind === 'card' ? 'Decide card' : d.kind === 'step' ? 'owner step' : 'decided in chat')}${d.added ? ` · asked ${esc(d.added)}` : ''}${d.triaged ? ` · triaged ${esc(d.triaged)}` : ''}</p>`;
    let html = '';
    const rec = d.options.find((o) => o.recommended);
    if (rec || d.recommend_why) html += `<div class="dc-sec"><h4>Recommendation at the time</h4>${rec ? `<p><b>Claude said:</b> ${esc(rec.label)}</p>` : ''}${p('Why', d.recommend_why)}</div>`;
    if (d.assumptions.length) html += `<div class="dc-sec"><h4>Assumptions</h4>${d.assumptions.map((a) => p(a.k, a.text)).join('')}</div>`;
    html += `<div class="dc-sec dc-hy"><h4><span class="dc-tag">HYPOTHETICAL</span>The study's estimate before deciding</h4>`;
    if (d.hypo.length || d.hypo_text) {
      html += d.hypo.map((x) => `<p><b>${esc(x.label)}:</b> a YES worth about ${esc(signUsd(x.usd_month))} a month</p>`).join('');
      html += d.hypo_text ? `<p>${esc(d.hypo_text)}</p>` : '';
    } else html += '<p class="dp-muted">No study estimate on record for this one.</p>';
    html += '</div>';
    html += `<div class="dc-sec dc-ac"><h4><span class="dc-tag">ACTUAL</span>What the record says</h4><p><b>${esc(d.actual.label)}</b>${d.actual.date ? ` on ${esc(d.actual.date)}` : ''}</p>${p('How', d.actual.how && d.actual.how !== d.actual.date ? d.actual.how : null)}${p('Note', d.actual.note)}`;
    if ((PENDING.has(d.status) || d.status === 'step') && !d.actual.date) html += '<p class="dp-muted">No outcome yet: it has not been decided or done.</p>';
    html += '</div>';
    if (d.lesson) html += `<div class="dc-sec"><h4>Lesson</h4><p>${esc(d.lesson)}</p></div>`;
    if (d.superseded_by) html += `<div class="dc-sec"><h4>Replaced by</h4><p>${esc((byId.get(d.superseded_by) || {}).short || d.superseded_by)}</p></div>`;
    if (d.next || d.revisit) html += `<div class="dc-sec"><h4>Next</h4>${p('Next', d.next)}${p('Revisit', d.revisit)}</div>`;
    if (d.evidence.length) html += `<div class="dc-sec"><h4>Evidence</h4><div class="dc-files">${d.evidence.map((f) => `<code>${esc(f)}</code>`).join('')}</div></div>`;
    html += `<div class="dc-acts"><a class="dp-btn primary" href="oracle.html?from=decision&amp;q=${encodeURIComponent(d.short)}">${icon('oracle')}Ask ORACLE</a></div>`;
    html += sourceLine([`${d.src.file} · ${d.src.id}`], D.asof);
    fDet.innerHTML = html;
  }
  function focus(id, scroll) {
    const d = byId.get(id);
    if (!d) return;
    cur = d;
    detail(d);
    drawFocus(true);
    mark(id);
    listBox.querySelectorAll('.dc-row').forEach((b) => b.setAttribute('aria-current', String(b.dataset.id === id)));
    try { history.replaceState(null, '', `?d=${encodeURIComponent(id)}`); } catch (e) { /* file:// */ }
    if (scroll && (innerWidth < 900 || focusP.getBoundingClientRect().top < 0 || focusP.getBoundingClientRect().top > innerHeight * 0.6)) focusP.scrollIntoView({ behavior: reduced() ? 'auto' : 'smooth', block: 'start' });
  }

  // ---- every decision, grouped by status ----
  const listP = h('section', { class: 'dp-panel dc-panel dc-list', 'aria-label': 'Decisions by status' });
  listP.append(h('h2', {}, `${icon('analyze')}By status`));
  const listBox = h('div');
  listP.append(listBox);
  for (const st of ORDER) {
    const items = all.filter((d) => d.status === st);
    if (!items.length) continue;
    listBox.append(h('div', { class: 'dc-grp' }, `<span class="dp-kicker">${esc((D.statuses || {})[st] || st)}</span><span class="n">${items.length}</span>`));
    for (const d of items) {
      const c = markClass(d.status);
      const b = h('button', { type: 'button', class: 'dc-row', 'data-id': d.id },
        `${d.status === 'step' ? '<svg class="mk" viewBox="0 0 12 12" aria-hidden="true"><rect x="2" y="2" width="8" height="8" style="fill:var(--dp-bg);stroke:var(--dp-text2);stroke-width:1.2"/></svg>' : mk(c).replace('<svg ', '<svg class="mk" ')}
         <span class="g"><span class="t">${esc(d.short)}</span><span class="s">${esc((areas.find((a) => a.id === d.area) || {}).title || d.area)}${d.added ? ' · ' + esc(d.added) : ''}${d.hypo.length ? ' · has a study estimate' : ''}</span></span>${icon('chevron')}`);
      b.addEventListener('click', () => focus(d.id, true));
      listBox.append(b);
    }
  }
  grid.append(listP);
  listP.insertAdjacentHTML('beforeend', `<p class="dc-sub" style="margin-top:10px">${esc(D.rule || '')}</p>` + sourceLine(D.src || [], D.asof));

  drawMap();
  const q = new URLSearchParams(location.search).get('d');
  const first = (q && byId.get(q)) || all.find((d) => d.status === 'open' && d.hypo.length) || all[0];
  focus(first.id, false);
  if (typeof ResizeObserver === 'function') { new ResizeObserver(drawMap).observe(mapWrap); new ResizeObserver(() => drawFocus(false)).observe(fWrap); }
  window.DP_DECISION = { ready: () => !!document.querySelector('.dc-fsvg'), focus };
}
