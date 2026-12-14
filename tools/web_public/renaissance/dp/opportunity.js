// Opportunity Atlas (dp-strategy 2026-12-14, Data Port Infinity §6): every researched business opportunity with its evidence, costs,
// assumptions, demand, dependencies, risks and next actions (dp/data/opportunity.json, tools/dp/opportunity_build.py).
// The map: each fine line = one sourced fact running from the opportunity to the file it comes from; dashed = opportunities that
// name each other in their records. "Turn into a Planner project" writes ONE project into the Planner store on this phone by the
// documented safe path (renaissance/WC_UI.md + plancore.js normProject): read, keep the old copy (dp.planner.prev), add, write,
// read back; anything odd = nothing written. The pure part (plannerAdd / plannerUndo / projectOf) is exported for node tests.

export const PLAN_KEY = 'ren.planner.v2';           // plancore.js KEY
export const PREV_KEY = 'dp.planner.prev';          // our own copy of the store as it was (the Planner's own backup key is never touched)
export const MAX_PROJECTS = 60;                     // plancore.js MAX.projects
const FACT_KEYS = ['estimates', 'costs', 'hours', 'first_dollar', 'demand', 'assumptions', 'dependencies', 'risks', 'next', 'evidence'];   // one map line per item, in this order
const clipTo = (s, n) => String(s == null ? '' : s).replace(/[\u0000-\u001f\u007f]+/g, ' ').replace(/\s+/g, ' ').trim().slice(0, n);

/** the Planner project for an opportunity: the shape plancore.normProject keeps (name, dept, status, notes, created, milestones, risks) */
export function projectOf(o, today) {
  const lines = (k, n) => (o[k] || []).slice(0, n).map((x) => `- ${x.text}${x.src ? ` (${x.src}${x.line ? ':' + x.line : ''})` : ''}`);
  const notes = [`From the Data Port's Opportunity Atlas (${today}). Every $ is an ESTIMATE from its source, not income.`,
    o.summary ? `Summary: ${o.summary}` : '',
    (o.estimates || []).length ? ['Estimates:', ...lines('estimates', 4)].join('\n') : '',
    (o.costs || []).length ? ['Costs:', ...lines('costs', 4)].join('\n') : '',
    (o.dependencies || []).length ? ['Depends on:', ...lines('dependencies', 4)].join('\n') : '',
    (o.files || []).length ? `Evidence: ${o.files.join(', ')}` : ''].filter(Boolean).join('\n\n');
  return {
    id: ('dpo' + String(o.id || '').replace(/[^\w-]/g, '')).slice(0, 40),
    name: clipTo(o.title, 80), dept: o.dept || 'business', status: 'active', deadline: '', goal: '', created: today,
    notes: notes.slice(0, 3000),
    milestones: (o.next || []).slice(0, 8).map((x, i) => ({ id: `m${i + 1}`, text: clipTo(x.text, 120), due: '', done: false })).filter((m) => m.text),
    decisions: [],
    risks: (o.risks || []).slice(0, 6).map((x, i) => ({ id: `r${i + 1}`, text: clipTo(x.text, 200), level: 'med', plan: '', closed: false })).filter((r) => r.text),
    budget: { plan: null, spent: null },
  };
}

/** read-modify-write of the Planner store. storage = localStorage-like. Never writes unless every step is sound; on any failure the
 *  store is exactly as it was. -> { ok, code, msg, pid?, wrote? } */
export function plannerAdd(storage, o, today, nowMs) {
  const fail = (code, msg) => ({ ok: false, code, msg });
  let raw;
  try { raw = storage.getItem(PLAN_KEY); } catch (e) { return fail('nostore', 'This phone does not let the page read its saved data (private mode?). Nothing was changed.'); }
  let st;
  if (raw == null) st = { kind: 'olympus-planner', v: 2, projects: [] };      // no Planner yet: the Planner fills in the rest when it opens
  else {
    try { st = JSON.parse(raw); } catch (e) { return fail('unreadable', 'Your Planner data on this phone could not be read, so it was left untouched.'); }
  }
  if (!st || typeof st !== 'object' || Array.isArray(st)) return fail('unreadable', 'Your Planner data has an unexpected shape, so it was left untouched.');
  if (st.projects == null) st.projects = [];
  if (!Array.isArray(st.projects)) return fail('unreadable', 'The Planner projects list has an unexpected shape, so nothing was changed.');
  const p = projectOf(o, today);
  if (!p.name) return fail('empty', 'This opportunity has no name to use. Nothing was changed.');
  if (st.projects.some((x) => x && (x.id === p.id || String(x.name || '').toLowerCase() === p.name.toLowerCase()))) return { ok: false, code: 'exists', msg: 'It is already a project in your Planner.', pid: p.id };
  if (st.projects.length >= MAX_PROJECTS) return fail('full', `Your Planner already holds ${MAX_PROJECTS} projects (its limit). Archive one first; nothing was changed.`);
  try { storage.setItem(PREV_KEY, JSON.stringify({ at: nowMs, key: PLAN_KEY, raw })); } catch (e) { return fail('nobackup', 'No room on this phone to keep a copy first, so nothing was changed.'); }
  st.projects.push(p);
  st.updated = nowMs;
  const next = JSON.stringify(st);
  const restore = () => { try { if (raw == null) storage.removeItem(PLAN_KEY); else storage.setItem(PLAN_KEY, raw); } catch (e) { /* the copy in dp.planner.prev stays */ } };
  try { storage.setItem(PLAN_KEY, next); } catch (e) { restore(); return fail('nowrite', 'The phone refused the write (storage full?). Your Planner is as it was.'); }
  let ok = false;
  try { const back = JSON.parse(storage.getItem(PLAN_KEY)); ok = Array.isArray(back.projects) && back.projects.some((x) => x && x.id === p.id); } catch (e) { ok = false; }
  if (!ok) { restore(); return fail('verify', 'The write could not be read back, so it was undone. Your Planner is as it was.'); }
  return { ok: true, code: 'added', msg: 'Added to your Planner as a project (saved on this phone).', pid: p.id, wrote: p };
}

/** remove only our project again (whatever else changed in the Planner since stays) */
export function plannerUndo(storage, pid, nowMs) {
  try {
    const raw = storage.getItem(PLAN_KEY);
    if (raw == null) return { ok: false, msg: 'The Planner store is gone; nothing to undo.' };
    const st = JSON.parse(raw);
    if (!st || !Array.isArray(st.projects)) return { ok: false, msg: 'The Planner data has an unexpected shape; nothing was changed.' };
    const n = st.projects.length;
    st.projects = st.projects.filter((x) => !(x && x.id === pid));
    if (st.projects.length === n) return { ok: false, msg: 'That project is no longer in the Planner.' };
    st.updated = nowMs;
    storage.setItem(PLAN_KEY, JSON.stringify(st));
    return { ok: true, msg: 'Removed from your Planner.' };
  } catch (e) {
    return { ok: false, msg: 'Could not undo on this phone; the Planner was left as it is.' };
  }
}

if (typeof document !== 'undefined') boot();

async function boot() {
  const { mountShell, load, esc, icon, h, sourceLine } = await import('./dpshell.js?v=1');
  const { main } = mountShell({ id: 'opportunity' });
  const SVGNS = 'http://www.w3.org/2000/svg';
  const localDay = () => { const d = new Date(), p = (n) => String(n).padStart(2, '0'); return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`; };

  // ---- sheet ----
  const scrim = h('div', { class: 'dp-scrim' });
  const sheet = h('aside', { class: 'dp-sheet', role: 'dialog', 'aria-modal': 'true', 'aria-label': 'Opportunity' });
  document.body.append(scrim, sheet);
  let lastFocus = null, onClose = null;
  const openSheet = (title, body, after) => {
    lastFocus = lastFocus || document.activeElement;
    sheet.innerHTML = `<div class="op-shead"><h3>${esc(title)}</h3><button type="button" class="op-close" aria-label="Close">${icon('close')}</button></div>${body}`;
    sheet.querySelector('.op-close').addEventListener('click', closeSheet);
    sheet.classList.add('open'); scrim.classList.add('on'); sheet.scrollTop = 0;
    if (after) after(sheet);
    sheet.querySelector('.op-close').focus({ preventScroll: true });
  };
  function closeSheet() {
    sheet.classList.remove('open'); scrim.classList.remove('on');
    if (onClose) onClose();
    if (lastFocus && lastFocus.focus) lastFocus.focus({ preventScroll: true });
    lastFocus = null;
  }
  scrim.addEventListener('click', closeSheet);
  addEventListener('keydown', (e) => { if (e.key === 'Escape' && sheet.classList.contains('open')) closeSheet(); });

  const D = await load('opportunity');
  if (!D || !Array.isArray(D.opps) || !D.opps.length) {
    main.append(h('div', { class: 'dp-empty' }, 'The opportunity file (dp/data/opportunity.json) is not on the site yet. It is built by <code>tools/dp/opportunity_build.py</code> from the business research files.'));
    window.DP_OPPORTUNITY = { ready: () => true };
    return;
  }
  const byId = new Map(D.opps.map((o) => [o.id, o]));
  const kinds = (D.kinds || []).filter((k) => D.opps.some((o) => o.kind === k.id));
  const files = [...new Set(D.opps.flatMap((o) => o.files || []))];
  const facts = D.opps.reduce((s, o) => s + (o.n_facts || 0), 0);
  const needsYou = D.opps.filter((o) => (o.dependencies || []).some((d) => d.who === 'owner')).length;

  const top = h('div', { class: 'op-top' });
  const colA = h('div'), colB = h('div');
  top.append(colA, colB);
  main.append(top);
  colA.append(h('div', { class: 'op-stats', role: 'list' }, [
    [D.opps.length, 'opportunities'], [facts, 'sourced facts'], [files.length, 'source files'], [needsYou, 'need your step'],
  ].map(([v, l]) => `<div role="listitem"><b>${esc(v)}</b><span>${esc(l)}</span></div>`).join('')));

  // ---- the atlas map ----
  const panel = h('section', { class: 'dp-panel op-mappanel', 'aria-label': 'Opportunity map' });
  panel.append(h('h2', {}, `${icon('opportunity')}The atlas`));
  panel.append(h('p', { class: 'op-sub' }, 'Each fine line is one sourced fact or piece of evidence, running from the opportunity to the file it comes from. Dashed: opportunities that name each other. Tap a name or a file.'));
  const wrap = h('div');
  const fileNote = h('p', { class: 'op-sub op-fnote', 'aria-live': 'polite' });
  panel.append(wrap, fileNote);
  colA.append(panel);
  let svg = null, lastW = 0;
  const drawMap = () => {
    const w = Math.round(wrap.clientWidth);
    if (!w || w === lastW) return;
    lastW = w;
    svg = atlas(w);
    wrap.replaceChildren(svg);
  };
  drawMap();
  if (typeof ResizeObserver === 'function') new ResizeObserver(drawMap).observe(wrap);

  // Opportunities (left, grouped by kind) -> one strand per sourced fact -> the file it comes from (right, bar height = its facts).
  function atlas(W) {
    const wide = W >= 520;
    const RH = wide ? 24 : 23, KH = wide ? 24 : 21, xo = wide ? 168 : 108, xf = W - (wide ? 136 : 86), BW = 5;
    const rows = [];                                   // [kind header | opp] in reading order
    let y = 6;
    for (const k of kinds) {
      rows.push({ k, y: y + 13 }); y += KH;
      for (const o of D.opps.filter((x) => x.kind === k.id)) { rows.push({ o, y: y + RH / 2 }); y += RH; }
      y += 4;
    }
    const H = Math.round(y + 6);
    const oy = new Map(rows.filter((r) => r.o).map((r) => [r.o.id, r.y]));
    // strands
    const strands = [];
    for (const o of D.opps) for (const key of FACT_KEYS) for (const f of o[key] || []) { const file = f.src || f.file; if (file) strands.push({ o: o.id, file, key }); }
    const byFile = new Map();
    for (const s of strands) { if (!byFile.has(s.file)) byFile.set(s.file, []); byFile.get(s.file).push(s); }
    const order = [...byFile.keys()].map((f) => [f, byFile.get(f).reduce((a, s) => a + oy.get(s.o), 0) / byFile.get(f).length])
      .sort((a, b) => a[1] - b[1] || (a[0] < b[0] ? -1 : 1)).map((x) => x[0]);   // barycentre order: fewest crossings, stable
    const GAP = 16, u = Math.max(0.9, Math.min(2.2, (H - 12 - GAP * (order.length - 1)) / strands.length));
    const used = strands.length * u + GAP * (order.length - 1);
    let fy = Math.max(6, (H - used) / 2);
    const fpos = new Map();
    for (const f of order) {
      const list = byFile.get(f).sort((a, b) => oy.get(a.o) - oy.get(b.o) || FACT_KEYS.indexOf(a.key) - FACT_KEYS.indexOf(b.key));
      fpos.set(f, { y0: fy, h: list.length * u, n: list.length });
      list.forEach((s, i) => { s.fy = fy + (i + 0.5) * u; });
      fy += list.length * u + GAP;
    }
    const s = el('svg', { class: 'op-svg', viewBox: `0 0 ${W} ${H}`, width: W, height: H, role: 'img', 'aria-label': `${D.opps.length} opportunities, ${strands.length} sourced facts and evidence lines, ${order.length} source files` });
    const gL = el('g', { class: 'lines' }, s), gN = el('g', {}, s);
    const perOpp = new Map();
    for (const st of strands) { if (!perOpp.has(st.o)) perOpp.set(st.o, []); perOpp.get(st.o).push(st); }
    for (const [id, list] of perOpp) {
      list.sort((a, b) => a.fy - b.fy);
      const y0 = oy.get(id), spread = Math.min(RH - 9, list.length * 0.9);
      list.forEach((st, i) => {
        const ya = y0 + (list.length > 1 ? (i / (list.length - 1) - 0.5) * spread : 0);
        const x0 = xo + 5, x1 = xf, mx = (x0 + x1) / 2;
        el('path', { d: `M${x0},${ya.toFixed(1)} C${mx.toFixed(1)},${ya.toFixed(1)} ${mx.toFixed(1)},${st.fy.toFixed(1)} ${x1},${st.fy.toFixed(1)}`, class: st.key === 'evidence' ? 'ev' : 'fl', 'data-o': id, 'data-f': st.file }, gL);
      });
    }
    const done = new Set();
    for (const o of D.opps) for (const r of o.related || []) {
      const a = oy.get(o.id), b = oy.get(r), key = [o.id, r].sort().join();
      if (b == null || done.has(key)) continue;
      done.add(key);
      const bulge = 14 + Math.abs(b - a) * 0.22;
      el('path', { d: `M${xo + 4},${a} C${xo + 4 + bulge},${a} ${xo + 4 + bulge},${b} ${xo + 4},${b}`, class: 'rl', 'data-o': `${o.id} ${r}` }, gL);
    }
    for (const r of rows) {
      if (r.k) { txt(gN, 2, r.y, r.k.title.toUpperCase(), 'hl', 'start'); continue; }
      const o = r.o, g = el('g', { class: 'o', 'data-o': o.id }, gN);
      const rad = 2.2 + Math.sqrt(o.n_facts || 1) * 0.62;
      el('circle', { cx: xo, cy: r.y, r: rad + 3.5, class: 'halo' }, g);
      el('circle', { cx: xo, cy: r.y, r: rad, class: 'opp' }, g);
      txt(g, xo - rad - 6, r.y + 3.6, o.short, 'ol', 'end');
      const hit = el('rect', { x: 0, y: r.y - RH / 2, width: xo + 12, height: RH, class: 'hit' }, g);
      hit.addEventListener('click', () => select(o.id, true));
    }
    for (const f of order) {
      const p = fpos.get(f), g = el('g', { class: 'f', 'data-f': f }, gN);
      el('rect', { x: xf, y: p.y0.toFixed(1), width: BW, height: Math.max(1.5, p.h).toFixed(1), class: 'file' }, g);
      const nm = f.split('/').pop().replace(/\.(json|md|txt|py)$/, '');
      const yl = p.y0 + p.h / 2;
      txt(g, xf + BW + 6, yl - 1, nm === 'REPORT' ? 'factory2' : nm, 'fl2', 'start');
      txt(g, xf + BW + 6, yl + 10, `${p.n} line${p.n === 1 ? '' : 's'}`, 'fn', 'start');
      const hit = el('rect', { x: xf - 6, y: (p.y0 - 4).toFixed(1), width: W - xf + 6, height: (p.h + 8).toFixed(1), class: 'hit' }, g);
      hit.addEventListener('click', () => selectFile(f));
    }
    return s;
  }
  function el(tag, attrs, parent) {
    const e = document.createElementNS(SVGNS, tag);
    for (const [k, v] of Object.entries(attrs || {})) if (v != null) e.setAttribute(k, v);
    if (parent) parent.append(e);
    return e;
  }
  function txt(parent, x, y, s, cls, anchor) {
    const t = el('text', { x: x.toFixed(1), y: y.toFixed(1), class: cls, 'text-anchor': anchor || 'start' }, parent);
    t.textContent = s;
    return t;
  }
  function select(id, open) {
    if (!svg) return;
    const o = byId.get(id);
    svg.classList.toggle('sel', !!o);
    const rel = new Set(o ? o.related || [] : []);
    svg.dataset.file = ''; fileNote.textContent = '';
    svg.querySelectorAll('g.o').forEach((g) => { g.classList.toggle('on', g.dataset.o === id); g.classList.toggle('rel', rel.has(g.dataset.o)); });
    svg.querySelectorAll('g.f').forEach((g) => g.classList.toggle('on', !!o && svg.querySelector(`g.lines path[data-o="${id}"][data-f="${g.dataset.f}"]`) != null));
    svg.querySelectorAll('g.lines path').forEach((p) => p.classList.toggle('on', !!o && p.dataset.o.split(' ').includes(id)));
    if (o && open) inspect(o);
  }
  function selectFile(f) {           // tap a file: every line from it, and the opportunities it feeds; tap again to clear
    if (!svg) return;
    const was = svg.dataset.file === f;
    svg.dataset.file = was ? '' : f;
    svg.classList.toggle('sel', !was);
    const opps = new Set();
    svg.querySelectorAll('g.lines path').forEach((p) => { const on = !was && p.dataset.f === f; p.classList.toggle('on', on); if (on) opps.add(p.dataset.o); });
    svg.querySelectorAll('g.o').forEach((g) => { g.classList.toggle('on', opps.has(g.dataset.o)); g.classList.remove('rel'); });
    svg.querySelectorAll('g.f').forEach((g) => g.classList.toggle('on', !was && g.dataset.f === f));
    fileNote.textContent = was ? '' : `${f}: ${opps.size} opportunit${opps.size === 1 ? 'y' : 'ies'} draw on it. Tap it again to clear.`;
  }
  onClose = () => select(null);

  // ---- the list ----
  const chips = h('div', { class: 'op-chips', role: 'group', 'aria-label': 'Filter by kind' });
  let filter = 'all';
  const chipDefs = [['all', 'All']].concat(kinds.map((k) => [k.id, k.title]));
  for (const [id, t] of chipDefs) {
    const b = h('button', { type: 'button', class: 'dp-chip', 'aria-pressed': String(id === filter), text: t });
    b.addEventListener('click', () => { filter = id; chips.querySelectorAll('button').forEach((x) => x.setAttribute('aria-pressed', String(x === b))); drawList(); });
    chips.append(b);
  }
  colB.append(chips);
  const listBox = h('div');
  colB.append(listBox);
  function drawList() {
    listBox.replaceChildren();
    for (const k of kinds) {
      if (filter !== 'all' && filter !== k.id) continue;
      listBox.append(h('div', { class: 'op-kindh' }, `<span class="dp-kicker">${esc(k.title)}</span><span class="s">${esc(k.sub)}</span>`));
      for (const o of D.opps.filter((x) => x.kind === k.id)) {
        const est = (o.estimates || [])[0];
        const owner = (o.dependencies || []).some((d) => d.who === 'owner');
        const b = h('button', { type: 'button', class: 'op-card', 'data-opp': o.id },
          `<span class="t"><span>${esc(o.title)}</span>${o.verdict ? `<span class="dp-badge">${esc(o.verdict)}</span>` : ''}</span>
           ${est ? `<span class="e"><i>ESTIMATE</i>${esc(est.text.replace(/^ESTIMATE[^:]*:\s*/, ''))}</span>` : '<span class="e dp-muted">No $ estimate recorded.</span>'}
           <span class="m">${esc(o.n_facts)} facts · ${esc((o.files || []).length)} file${(o.files || []).length === 1 ? '' : 's'}${owner ? ' · needs your step' : ''}${(o.first_dollar || [])[0] ? ` · first $: ${esc(o.first_dollar[0].text)}` : ''}</span>`);
        b.addEventListener('click', () => { lastFocus = b; select(o.id, true); });
        listBox.append(b);
      }
    }
  }
  drawList();

  // ---- the money machines (what the site shows of them) ----
  const mach = h('section', { class: 'dp-panel op-mach', 'aria-label': 'Money machines' });
  mach.append(h('h2', {}, `${icon('compute')}Money machines`));
  const notes = [...new Set((D.machines || []).map((m) => m.note).filter(Boolean))];
  if (notes.length === 1) mach.append(h('p', { class: 'op-sub' }, esc(notes[0])));
  for (const m of D.machines || []) {
    const a = h('a', { class: 'op-mrow', href: m.href },
      `<span class="g"><span class="t">${esc(m.name)} <span class="dp-badge${m.level === 'off' ? '' : ' ok'}">${esc(m.site_status || 'unknown')}</span></span><span class="s">${esc(m.role || '')}${m.note && notes.length > 1 ? ` · ${esc(m.note)}` : ''}</span></span>${icon('chevron')}`);
    mach.append(a);
  }
  mach.insertAdjacentHTML('beforeend', sourceLine(['tools/money_engine.py', '<app>/jarvis.json'], null));
  colB.append(mach);
  colA.insertAdjacentHTML('beforeend', sourceLine(D.src || [], D.asof));

  // ---- inspector ----
  function factList(arr2, withWho) {
    return arr2.map((f) => `<div class="op-fact">${withWho && f.who ? `<span class="who">${esc(f.who === 'owner' ? 'you' : f.who)}</span>` : ''}${esc(f.text || f.what)}${f.excerpt ? `<br><span class="dp-muted">${esc(f.excerpt)}</span>` : ''}<code>${esc(f.src || f.file)}${f.line ? ':' + esc(f.line) : ''}</code></div>`).join('');
  }
  function inspect(o) {
    const sec = (title, arr2, who) => (arr2 && arr2.length ? `<div class="op-sec"><h4>${esc(title)}</h4>${factList(arr2, who)}</div>` : '');
    const missing = ['estimates', 'costs', 'demand', 'assumptions', 'dependencies', 'risks', 'next'].filter((k) => !(o[k] || []).length)
      .map((k) => ({ estimates: 'estimate', costs: 'cost', demand: 'demand', assumptions: 'assumptions', dependencies: 'dependencies', risks: 'risks', next: 'next actions' }[k]));
    let body = `<p class="dp-muted" style="margin:2px 0 0;font-size:12.5px">${esc((D.kinds.find((k) => k.id === o.kind) || {}).title || o.kind)}${o.verdict ? ' · ' + esc(o.verdict) : ''}${o.status ? ' · ' + esc(o.status) : ''}</p>`;
    if (o.subtitle) body += `<p style="margin:6px 0 0;font-size:13px">${esc(o.subtitle)}</p>`;
    if (o.summary) body += `<p style="margin:8px 0 0;font-size:13.5px;line-height:1.45">${esc(o.summary)}</p>`;
    body += `<div class="op-acts"><button type="button" class="dp-btn op-btn-ice" data-act="planner">${icon('opportunity')}Turn into a Planner project</button><a class="dp-btn primary" href="oracle.html?from=opportunity&amp;q=${encodeURIComponent(o.title)}">${icon('oracle')}Ask ORACLE</a></div>`;
    body += sec('Estimates (not results)', o.estimates) + sec('Costs and prices', o.costs) + sec('Time', [...(o.hours || []), ...(o.first_dollar || [])])
      + sec('Demand', o.demand) + sec('Assumptions', o.assumptions) + sec('Depends on', o.dependencies, true) + sec('Risks', o.risks)
      + sec('Next actions', o.next) + sec('Evidence', o.evidence);
    if (missing.length) body += `<p class="dp-src">Not recorded for this one: ${esc(missing.join(', '))}.</p>`;
    if ((o.related || []).length) body += `<div class="op-sec"><h4>Named in its records</h4><div class="op-rel">${o.related.map((r) => `<button type="button" class="dp-chip" data-rel="${esc(r)}">${esc((byId.get(r) || {}).title || r)}</button>`).join('')}</div></div>`;
    if ((o.links || []).length) body += `<div class="op-sec op-links"><h4>Outside sources (as the research cited them)</h4>${o.links.map((l) => `<a href="${esc(l.url)}" target="_blank" rel="noopener noreferrer">${esc(l.title)}</a>`).join('')}</div>`;
    openSheet(o.title, body, (sh) => {
      sh.querySelector('[data-act="planner"]').addEventListener('click', () => confirmPlanner(o));
      sh.querySelectorAll('[data-rel]').forEach((b) => b.addEventListener('click', () => select(b.dataset.rel, true)));
    });
  }

  function confirmPlanner(o) {
    const p = projectOf(o, localDay());
    const body = `<p class="cap-note" style="font-size:13px;color:var(--dp-text2)">One project is added to your Planner on this phone (department ${esc(p.dept)}). Your Planner is copied aside first; Undo removes only this project.</p>
      <div class="op-sec"><h4>Project</h4><div class="op-fact"><b>${esc(p.name)}</b></div></div>
      ${p.milestones.length ? `<div class="op-sec"><h4>Milestones (its next actions)</h4><ul class="op-plan">${p.milestones.map((m) => `<li>${esc(m.text)}</li>`).join('')}</ul></div>` : ''}
      ${p.risks.length ? `<div class="op-sec"><h4>Risks</h4><ul class="op-plan">${p.risks.map((m) => `<li>${esc(m.text)}</li>`).join('')}</ul></div>` : ''}
      <div class="op-sec"><h4>Notes</h4><div class="op-fact" style="white-space:pre-wrap;font-size:12px;color:var(--dp-text2)">${esc(p.notes)}</div></div>
      <div class="op-acts"><button type="button" class="dp-btn op-btn-ice" data-act="add">Add to Planner</button><button type="button" class="dp-btn" data-act="back">Back</button></div>
      <div class="op-msg-holder"></div>`;
    openSheet('Turn into a Planner project', body, (sh) => {
      sh.querySelector('[data-act="back"]').addEventListener('click', () => inspect(o));
      sh.querySelector('[data-act="add"]').addEventListener('click', (ev) => {
        let store; try { store = window.localStorage; } catch (e) { store = null; }
        const r = store ? plannerAdd(store, o, localDay(), Date.now()) : { ok: false, msg: 'This phone does not allow saving here. Nothing was changed.' };
        const holder = sh.querySelector('.op-msg-holder');
        holder.innerHTML = `<div class="op-msg ${r.ok ? 'ok' : (r.code === 'exists' ? '' : 'bad')}" role="status">${esc(r.msg)}</div>
          ${r.ok || r.code === 'exists' ? `<div class="op-acts"><a class="dp-btn op-btn-ice" href="../planner.html#projects">Open Planner</a>${r.ok ? '<button type="button" class="dp-btn" data-act="undo">Undo</button>' : ''}</div>` : ''}`;
        ev.currentTarget.disabled = !!r.ok;
        const u = holder.querySelector('[data-act="undo"]');
        if (u) u.addEventListener('click', () => { const x = plannerUndo(store, r.pid, Date.now()); holder.innerHTML = `<div class="op-msg ${x.ok ? 'ok' : 'bad'}" role="status">${esc(x.msg)}</div>`; sh.querySelector('[data-act="add"]').disabled = false; });
      });
    });
  }

  const q = new URLSearchParams(location.search).get('o');
  if (q && byId.has(q)) select(q, true);
  window.DP_OPPORTUNITY = { ready: () => !!document.querySelector('.op-svg'), select };
}
