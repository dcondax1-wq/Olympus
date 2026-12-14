// Neural Streams (dp-ingest 2026-12-14, docs/DATAPORT.md): information entering Olympus, step by step. Reads dp/data/streams.json
// (tools/dp/learn.py: measured counts per authorized source and stage + the permanent ledger's newest real events).
// Fine ice-blue strands, one bundle per source, width = the chosen measured unit (records / bytes / events, square-root scale).
// Tap a source or a stage to inspect its jobs, errors, delays, records and throughput. Particles only REPLAY real recent events, once
// (each labelled with its real time), never ambient. Motion: full (replay) / reduced (no travel) / static (nothing moves).
import { mountShell, load, esc, fmt, ago, h, motion, whileVisible, motionControl } from './dpshell.js?v=1';
import { layout, replayPlan, arc, along, timeLabel, freshness, value, STAGE_IDS } from './streamscore.js?v=1';

const { main } = mountShell({ id: 'streams' });
const doc = await load('streams');
const KIND = { record: 'new record', link: 'new connection', correction: 'correction', rejected: 'rejected hypothesis',
  tested: 'tested hypothesis', discovery: 'discovery', contradiction: 'contradictory evidence', question: 'open question', proposal: 'proposed research' };
const UNITS = [['records', 'Records'], ['bytes', 'Bytes'], ['events', 'Events']];
const store = { get(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }, set(k, v) { try { localStorage.setItem(k, v); } catch (e) { /* private */ } } };
const bytes = (n) => (n == null ? '—' : n >= 1e6 ? `${(n / 1e6).toFixed(1)} MB` : n >= 1e3 ? `${Math.round(n / 1e3)} kB` : `${n} B`);
const unitFmt = (u, v) => (v == null ? '—' : u === 'bytes' ? bytes(v) : fmt(v));
const unitWord = (u) => ({ records: 'records', bytes: 'bytes', events: 'ledger events' }[u]);
const STATE_DOT = { current: 'ok', stale: 'warn' };

const S = { unit: ['records', 'bytes', 'events'].includes(store.get('dp.streams.unit')) ? store.get('dp.streams.unit') : 'records',
  sel: null, stage: null, lay: null, replay: null };
window.DPSTREAMS = { ready: () => S.ready === true, state: S };

if (!doc || !Array.isArray(doc.sources) || !doc.sources.length) {
  main.append(h('div', { class: 'dp-empty' }, 'No stream measurements yet: <code>dp/data/streams.json</code> is missing. It is written by '
    + '<code>python tools/dp/learn.py</code> at every ship.'));
  S.ready = true;
} else {
  build();
}

function build() {
  const srcs = doc.sources;
  const readable = srcs.filter((s) => !s.phone_only).length;
  const phone = srcs.length - readable;
  const tot = doc.totals || {};
  const led = doc.ledger || {};
  const sum = h('section', { class: 'dp-panel st-sum', 'aria-label': 'Summary' }, `
    <p class="dp-kicker">Authorized sources → Olympus</p>
    <div class="st-stats">
      <div><b class="dp-num">${fmt(readable)}</b><span>sources read${phone ? ` · ${phone} phone-only` : ''}</span></div>
      <div><b class="dp-num">${fmt(tot.n && tot.n.received)}</b><span>records received</span></div>
      <div><b class="dp-num">${fmt(tot.n && tot.n.available)}</b><span>indexed + available</span></div>
      <div><b class="dp-num">${fmt(led.events)}</b><span>permanent ledger events</span></div>
    </div>
    <p class="st-line">Measured by <code>tools/dp/learn.py</code> in one batch; newest data ${esc(timeLabel(doc.asof))}. It counts, checks, classifies, de-duplicates and links records: indexing, not model training.</p>`);
  main.append(sum);

  const ctl = h('div', { class: 'st-ctl' });
  const seg = h('div', { class: 'st-seg', role: 'group', 'aria-label': 'Width shows' });
  UNITS.forEach(([u, t]) => {
    const b = h('button', { type: 'button', 'data-u': u, 'aria-pressed': String(S.unit === u), text: t });
    b.addEventListener('click', () => { S.unit = u; store.set('dp.streams.unit', u); seg.querySelectorAll('button').forEach((x) => x.setAttribute('aria-pressed', String(x.dataset.u === u))); draw(); });
    seg.append(b);
  });
  const rep = h('button', { type: 'button', class: 'dp-btn st-replay', text: 'Replay latest events' });
  rep.addEventListener('click', () => startReplay(true));
  ctl.append(seg, rep);
  main.append(ctl);

  const flow = h('section', { class: 'dp-panel st-flow', 'aria-label': 'Neural streams' });
  const stage = h('div', { class: 'st-stage' });
  const base = h('canvas', { class: 'st-base', 'aria-hidden': 'true' });
  const fx = h('canvas', { class: 'st-fx', 'aria-hidden': 'true' });
  const labels = h('div', { class: 'st-labels' });
  stage.append(base, fx, labels);
  const cap = h('p', { class: 'st-cap', 'aria-live': 'polite' });
  const gates = h('div', { class: 'st-gates', role: 'group', 'aria-label': 'Stages' });
  const legend = h('p', { class: 'st-legend' });
  flow.append(stage, cap, gates, legend);
  main.append(flow);
  S.el = { stage, base, fx, labels, cap, gates, legend, rep };

  stage.addEventListener('click', (e) => {
    if (!S.lay || e.target.closest('button')) return;
    const r = stage.getBoundingClientRect();
    const x = e.clientX - r.left;
    const g = S.lay.gates.findIndex((gt) => Math.abs(gt.x - x) < 14);
    if (g >= 0) openStage(g);
  });

  // latest real events
  const rec = h('section', { class: 'dp-panel st-recent' }, '<h2>Latest real events</h2><p class="st-sub">The newest entries of the permanent ledger <code>research/dataport/ledger.jsonl</code>, with their own dates.</p>');
  const list = h('div', { class: 'st-list' });
  (doc.recent || []).forEach((ev) => {
    const i = srcs.findIndex((s) => s.id === ev.s);
    const b = h('button', { type: 'button', class: 'st-ev' }, `
      <span class="st-ev-k k-${esc(ev.k)}"></span>
      <span class="st-ev-txt"><span class="st-ev-t">${esc(eventText(ev))}</span>
      <span class="st-ev-m">${esc(timeLabel(ev.t))} · ${esc(i >= 0 ? srcs[i].name : ev.s)} · ${esc(KIND[ev.k] || ev.k)}${ev.o ? ` · ${esc(ev.o)}` : ''}</span></span>`);
    if (i >= 0) b.addEventListener('click', () => openSource(i));
    list.append(b);
  });
  if (!(doc.recent || []).length) list.append(h('div', { class: 'dp-empty', text: 'The ledger has no events yet.' }));
  rec.append(list);
  main.append(rec);

  const mot = h('section', { class: 'dp-panel st-motion' }, '<h2>Motion</h2><p class="st-sub">Full replays the newest real events once; Reduced and Static never move.</p>');
  mot.append(motionControl());
  main.append(mot);
  main.append(h('p', { class: 'dp-src' }, `Source: <code>dp/data/streams.json</code> from <code>tools/dp/learn.py</code> (${fmt(srcs.length)} sources, permanent history in <code>research/dataport/</code>) · as of ${esc(doc.asof || 'unknown')}`));

  buildSheet();
  motion.on(() => { stopReplay(); drawFx(); updateReplayBtn(); });
  let rt = 0;
  if (typeof ResizeObserver === 'function') {
    let lastW = 0;
    new ResizeObserver(() => {
      const w = Math.round(stage.clientWidth);
      if (w === lastW) return;
      lastW = w;
      clearTimeout(rt);
      rt = setTimeout(() => { draw(); }, 80);
    }).observe(stage);
  }
  draw();
  updateReplayBtn();
  whileVisible(() => { if (S.replay && S.replay.paused) resumeReplay(); }, () => pauseReplay());
  if (motion.get() === 'full') setTimeout(() => startReplay(false), 500);
  S.ready = true;
}

function eventText(ev) {
  if (ev.k === 'link') return `${ev.title || ev.id} ↔ ${ev.bt || ev.b}`;
  return ev.title || ev.id;
}

// ---- drawing -----------------------------------------------------------------------------------------------------------------
function sizeCanvas(c, w, hgt, dpr) {
  c.width = Math.round(w * dpr);
  c.height = Math.round(hgt * dpr);
  c.style.width = `${w}px`;
  c.style.height = `${hgt}px`;
  const ctx = c.getContext('2d');
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  return ctx;
}

function draw() {
  const { stage, base, fx, labels, gates, legend } = S.el;
  const W = Math.max(280, Math.round(stage.clientWidth));
  const wide = W >= 700;
  const lay = layout(doc, S.unit, W, { rowH: 44, labelMin: wide ? 170 : 118, labelMax: wide ? 230 : 150, trunk: wide ? 0.38 : 0.34, fan: wide ? 0.34 : 0.4 });
  S.lay = lay;
  stage.style.height = `${lay.H}px`;
  const dpr = Math.min(2, window.devicePixelRatio || 1);
  const ctx = sizeCanvas(base, W, lay.H, dpr);
  sizeCanvas(fx, W, lay.H, dpr);
  S.dpr = dpr;
  ctx.clearRect(0, 0, W, lay.H);

  const sel = S.sel;
  const gsel = S.stage;
  // gate lines
  lay.gates.forEach((g, gi) => {
    ctx.strokeStyle = gi === gsel ? 'rgba(216,248,255,.55)' : 'rgba(138,149,163,.16)';
    ctx.lineWidth = gi === gsel ? 1 : 0.8;
    ctx.beginPath();
    ctx.moveTo(g.x + 0.5, lay.top);
    ctx.lineTo(g.x + 0.5, g.stopped ? lay.H - 104 : lay.H - 6);
    ctx.stroke();
  });
  // strands
  ctx.globalCompositeOperation = 'lighter';
  for (const st of lay.strands) {
    const on = sel == null || st.src === sel;
    const a = sel == null ? 0.24 : (on ? 0.8 : 0.045);
    const upto = st.cut === -1 ? st.pts.length - 1 : st.cut;
    ctx.strokeStyle = `rgba(141,215,234,${a})`;
    ctx.lineWidth = on && sel != null ? 0.85 : 0.6;
    ctx.beginPath();
    ctx.moveTo(st.pts[0][0], st.pts[0][1]);
    for (let p = 1; p <= upto; p++) ctx.lineTo(st.pts[p][0], st.pts[p][1]);
    ctx.stroke();
    if (st.cut !== -1) {   // the peel-off: fades out below the trunk
      const rgb = st.kind === 'error' ? '224,180,90' : '150,165,180';
      const n = st.pts.length - st.cut;
      for (let p = st.cut + 1; p < st.pts.length; p++) {
        const f = 1 - (p - st.cut) / n;
        ctx.strokeStyle = `rgba(${rgb},${(sel == null ? 0.5 : (on ? 0.9 : 0.04)) * f})`;
        ctx.beginPath();
        ctx.moveTo(st.pts[p - 1][0], st.pts[p - 1][1]);
        ctx.lineTo(st.pts[p][0], st.pts[p][1]);
        ctx.stroke();
      }
    }
  }
  // tiny nodes where strands cross a gate, and the source nodes
  for (const st of lay.strands) {
    const on = sel == null || st.src === sel;
    ctx.fillStyle = `rgba(216,248,255,${sel == null ? 0.42 : (on ? 0.9 : 0.06)})`;
    for (let g = 0; g <= st.end; g++) {
      const gx = lay.gates[g].x;
      const pt = st.pts.find((q) => Math.abs(q[0] - gx) < 0.01);
      if (pt) ctx.fillRect(pt[0] - 0.6, pt[1] - 0.6, 1.2, 1.2);
    }
  }
  ctx.globalCompositeOperation = 'source-over';
  lay.rows.forEach((r, i) => {
    const on = sel == null || i === sel;
    const has = r.n0 > 0;
    const rad = has ? 1.5 + 0.75 * Math.log10((r.v0 || 0) + 1) : 1.6;   // brighter, larger hubs for bigger sources
    if (has && on) {
      const g = ctx.createRadialGradient(lay.x0, r.y, 0, lay.x0, r.y, rad * 4);
      g.addColorStop(0, 'rgba(141,215,234,.28)');
      g.addColorStop(1, 'rgba(141,215,234,0)');
      ctx.fillStyle = g;
      ctx.beginPath();
      ctx.arc(lay.x0, r.y, rad * 4, 0, Math.PI * 2);
      ctx.fill();
    }
    ctx.fillStyle = has ? `rgba(216,248,255,${on ? 0.95 : 0.25})` : 'rgba(138,149,163,.5)';
    ctx.beginPath();
    ctx.arc(lay.x0, r.y, rad, 0, Math.PI * 2);
    ctx.fill();
    if (!has) {   // nothing read (phone-only) or nothing measured: a short dashed stub, never a fake flow
      ctx.strokeStyle = 'rgba(138,149,163,.35)';
      ctx.setLineDash([2, 3]);
      ctx.beginPath();
      ctx.moveTo(lay.x0 + 5, r.y);
      ctx.lineTo(lay.x0 + 30, r.y);
      ctx.stroke();
      ctx.setLineDash([]);
    }
  });
  // gate labels: small, muted, along each gate line above the trunk
  ctx.font = '600 9.5px Inter, -apple-system, "Segoe UI", Roboto, sans-serif';
  ctx.textBaseline = 'middle';
  lay.gates.forEach((g, gi) => {
    const txt = g.label.toUpperCase();
    const num = unitFmt(S.unit, g.total);
    ctx.save();
    ctx.translate(g.x - 4, g.yTop - 10);
    ctx.rotate(-Math.PI / 2);
    ctx.fillStyle = gi === gsel ? '#d8f8ff' : '#8a95a3';
    ctx.fillText(txt, 0, 0);
    const w = ctx.measureText(txt + '  ').width;
    ctx.fillStyle = '#d8f8ff';
    ctx.fillText(num, w, 0);
    ctx.restore();
    if (g.stopped) {   // what stopped at this gate, read upward from the bottom edge
      ctx.save();
      ctx.translate(g.x - 4, lay.H - 8);
      ctx.rotate(-Math.PI / 2);
      ctx.fillStyle = g.why === 'failed checks' ? '#c9a35a' : '#7f8a97';
      ctx.fillText(`−${unitFmt(S.unit, g.stopped)} ${g.why}`, 0, 0);
      ctx.restore();
    }
  });

  // source labels = buttons (44 px rows)
  labels.textContent = '';
  const now = Date.now();
  doc.sources.forEach((s, i) => {
    const r = lay.rows[i];
    const f = freshness(s, now);
    const v = value(s, S.unit, 'received');
    const b = h('button', { type: 'button', class: `st-src${S.sel === i ? ' on' : ''}`, style: `top:${r.y - 22}px;width:${lay.labelW}px`,
      'aria-label': `${s.name}: ${unitFmt(S.unit, v)} ${unitWord(S.unit)} received, ${f.state}` }, `
      <span class="st-name">${esc(s.name)}</span>
      <span class="st-meta"><i class="dp-dot ${STATE_DOT[f.state] || ''}"></i>${s.phone_only ? 'phone-only' : `${esc(unitFmt(S.unit, v))} · ${esc(f.state)}`}</span>`);
    b.addEventListener('click', () => openSource(i));
    labels.append(b);
  });

  // stage chips
  gates.textContent = '';
  lay.gates.forEach((g, gi) => {
    const b = h('button', { type: 'button', class: `st-gate${S.stage === gi ? ' on' : ''}` }, `<span class="st-gn">${gi + 1}</span><span class="st-gl">${esc(g.label)}</span><span class="st-gv dp-num">${esc(unitFmt(S.unit, g.total))}</span>`);
    b.addEventListener('click', () => openStage(gi));
    gates.append(b);
  });
  legend.innerHTML = `Width = √ of ${esc(unitWord(S.unit))} (${esc(UNITS.find((u) => u[0] === S.unit)[1].toLowerCase())}: ${esc((doc.units || []).find((u) => u.label.toLowerCase() === S.unit)?.what || '')}). `
    + 'Threads that bend down below the trunk stopped at that stage: <span class="st-k-err">amber</span> = failed validation, <span class="st-k-dup">grey</span> = duplicate or held back for privacy.';
  drawFx();
}

// ---- replay of real events (once) -------------------------------------------------------------------------------------------
function updateReplayBtn() {
  const m = motion.get();
  S.el.rep.hidden = m === 'static' || !(doc.recent || []).length;
  S.el.rep.textContent = m === 'reduced' ? 'Show latest events' : 'Replay latest events';
}

function startReplay(user) {
  const m = motion.get();
  if (m === 'static') return;
  const plan = replayPlan(doc, S.lay, 12);
  if (!plan.length) { S.el.cap.textContent = 'No recent events to replay.'; return; }
  if (m === 'reduced') {   // no travel: say what happened, in order, with the real times
    const last = plan[plan.length - 1].ev;
    S.el.cap.textContent = `${plan.length} newest real events (listed below), newest ${timeLabel(last.t)}: ${eventText(last)}.`;
    return;
  }
  stopReplay();
  S.replay = { plan, t0: performance.now(), shown: -1, raf: 0, paused: false, elapsed: 0, user };
  tick();
}

function pauseReplay() {
  const r = S.replay;
  if (!r || r.paused || r.done) return;
  cancelAnimationFrame(r.raf);
  r.elapsed += performance.now() - r.t0;
  r.paused = true;
}

function resumeReplay() {
  const r = S.replay;
  if (!r || !r.paused) return;
  r.paused = false;
  r.t0 = performance.now();
  tick();
}

function stopReplay() {
  if (S.replay) cancelAnimationFrame(S.replay.raf);
  S.replay = null;
}

const STEP = 650;
const DUR = 2300;

function tick() {
  const r = S.replay;
  if (!r || r.paused) return;
  const t = r.elapsed + (performance.now() - r.t0);
  const ctx = S.el.fx.getContext('2d');
  ctx.setTransform(S.dpr, 0, 0, S.dpr, 0, 0);
  ctx.clearRect(0, 0, S.lay.W, S.lay.H);
  ctx.font = '500 9.5px Inter, -apple-system, "Segoe UI", Roboto, sans-serif';
  ctx.textBaseline = 'bottom';
  let alive = false;
  r.plan.forEach((p, q) => {
    const st = t - q * STEP;
    if (st < 0) { alive = true; return; }
    if (q > r.shown) {
      r.shown = q;
      S.el.cap.textContent = `Replaying ${q + 1} of ${r.plan.length} real events · ${timeLabel(p.ev.t)} · ${(doc.sources.find((s) => s.id === p.ev.s) || {}).name || p.ev.s} · ${KIND[p.ev.k] || p.ev.k}: ${eventText(p.ev)}`;
    }
    const f = st / DUR;
    if (f > 1.25) return;
    alive = true;
    if (!p.L) p.L = arc(p.strand.pts);
    const head = along(p.strand.pts, p.L, Math.min(1, f), p.upto);
    for (let k = 6; k >= 1; k--) {   // a short trail behind the head
      const tail = along(p.strand.pts, p.L, Math.min(1, f) - k * 0.012, p.upto);
      ctx.fillStyle = `rgba(141,215,234,${0.1 * (7 - k) / 6})`;
      ctx.fillRect(tail[0] - 1, tail[1] - 1, 2, 2);
    }
    const fade = f > 1 ? Math.max(0, 1 - (f - 1) / 0.25) : 1;
    ctx.fillStyle = `rgba(216,248,255,${0.95 * fade})`;
    ctx.beginPath();
    ctx.arc(head[0], head[1], 2.1, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = `rgba(141,215,234,${0.18 * fade})`;
    ctx.beginPath();
    ctx.arc(head[0], head[1], 6, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = `rgba(216,248,255,${0.75 * fade})`;
    const lbl = timeLabel(p.ev.t);
    const tw = ctx.measureText(lbl).width;
    ctx.fillText(lbl, Math.min(S.lay.W - tw - 2, Math.max(2, head[0] - tw / 2)), head[1] - 6);
  });
  if (alive) {
    r.raf = requestAnimationFrame(tick);
  } else {
    r.done = true;
    ctx.clearRect(0, 0, S.lay.W, S.lay.H);
    const last = r.plan[r.plan.length - 1].ev;
    S.el.cap.textContent = `Replayed the ${r.plan.length} newest real events once (newest ${timeLabel(last.t)}). Nothing moves until you replay.`;
  }
}

function drawFx() {
  if (!S.el) return;
  const ctx = S.el.fx.getContext('2d');
  ctx.setTransform(S.dpr || 1, 0, 0, S.dpr || 1, 0, 0);
  ctx.clearRect(0, 0, S.lay ? S.lay.W : 0, S.lay ? S.lay.H : 0);
  if (S.replay && !S.replay.done) {
    const keep = S.replay;
    const plan = replayPlan(doc, S.lay, 12);
    keep.plan = plan.map((p, q) => ({ ...p, L: null, q }));
  }
}

// ---- inspector ---------------------------------------------------------------------------------------------------------------
function buildSheet() {
  const sh = h('aside', { class: 'dp-sheet st-sheet', role: 'dialog', 'aria-modal': 'false', 'aria-label': 'Inspector', 'aria-hidden': 'true' });
  sh.innerHTML = '<div class="st-sh-head"><div class="st-sh-title"></div><button type="button" class="st-close" aria-label="Close the inspector"><svg class="dp-ic" viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6 6 18"/></svg></button></div><div class="st-sh-body"></div>';
  sh.querySelector('.st-close').addEventListener('click', closeSheet);
  document.addEventListener('keydown', (e) => { if (e.key === 'Escape') closeSheet(); });
  document.body.append(sh);
  S.sheet = sh;
}

function openSheet(title, body) {
  S.sheet.querySelector('.st-sh-title').innerHTML = title;
  S.sheet.querySelector('.st-sh-body').innerHTML = body;
  S.sheet.scrollTop = 0;
  S.sheet.classList.add('open');
  S.sheet.setAttribute('aria-hidden', 'false');
  document.documentElement.classList.add('st-open');
  S.sheet.querySelector('.st-close').focus({ preventScroll: true });
}

function closeSheet() {
  if (!S.sheet || !S.sheet.classList.contains('open')) return;
  S.sheet.classList.remove('open');
  S.sheet.setAttribute('aria-hidden', 'true');
  document.documentElement.classList.remove('st-open');
  S.sel = null;
  S.stage = null;
  draw();
}

function kv(rows) {
  return `<dl class="st-kv">${rows.filter(Boolean).map(([k, v]) => `<dt>${esc(k)}</dt><dd>${v}</dd>`).join('')}</dl>`;
}

function hours(hh) {
  if (hh == null) return '—';
  return hh >= 48 ? `${fmt(hh / 24, 1)} d` : `${fmt(hh, 1)} h`;
}

function openSource(i) {
  const s = doc.sources[i];
  S.sel = i;
  S.stage = null;
  draw();
  const f = freshness(s, Date.now());
  const g = s.git || {};
  const stateTxt = s.phone_only ? 'Phone-only: the builder cannot read it, nothing is indexed from it'
    : f.state === 'current' ? `Current: newest item ${esc(ago(s.observed_at))}${f.th != null ? `, limit ${hours(f.th)}` : ''}`
      : f.state === 'stale' ? `Stale: newest item ${esc(ago(s.observed_at))}, limit ${hours(f.th)}`
        : f.state === 'no valid data' ? 'No valid data: every item failed validation (see the errors)' : 'No dated data';
  const stageRows = STAGE_IDS.map((id, gi) => {
    const drops = (s.drops && s.drops[id]) || [];
    return `<tr><th>${gi + 1} ${esc((doc.stages[gi] || {}).label || id)}</th><td class="dp-num">${fmt(s.n && s.n[id])}</td><td class="dp-num">${bytes(s.b && s.b[id])}</td><td class="dp-num">${fmt(s.ev && s.ev[id])}</td></tr>`
      + drops.map((d) => `<tr class="st-drop"><td colspan="4">− ${fmt(d.n)} ${esc(d.why)}</td></tr>`).join('');
  }).join('');
  const L = s.links || {};
  const E = s.events || {};
  const bk = Object.entries(E.by_kind || {}).map(([k, n]) => `<span class="dp-badge">${esc(KIND[k] || k)} ${fmt(n)}</span>`).join(' ');
  const errs = (s.errors || []).length
    ? `<ul class="st-errs">${s.errors.map((e) => `<li><b>${esc(e.why)}</b><span>${esc(e.id)} · <code>${esc(e.path)}</code></span></li>`).join('')}</ul>${s.errors_n > s.errors.length ? `<p class="st-sub">… ${fmt(s.errors_n - s.errors.length)} more</p>` : ''}`
    : '<p class="st-sub">No validation errors in this run.</p>';
  const recent = (s.recent || []).length
    ? `<ul class="st-mini">${s.recent.map((e) => `<li><span>${esc(timeLabel(e.t))} · ${esc(KIND[e.k] || e.k)}</span>${esc(eventText(e))}</li>`).join('')}</ul>`
    : '<p class="st-sub">No ledger events from this source.</p>';
  const body = `
    <p class="st-what">${esc(s.what)}</p>
    <p class="st-state"><i class="dp-dot ${STATE_DOT[f.state] || ''}"></i>${stateTxt}</p>
    <h3>Records through the stages</h3>
    <table class="st-tab"><thead><tr><th>Stage</th><th>Records</th><th>Bytes</th><th>Events</th></tr></thead><tbody>${stageRows}</tbody></table>
    <h3>Delays</h3>
    ${kv([['Newest item inside', esc(timeLabel(s.observed_at))], ['Synced to the repo (git commit)', esc(timeLabel(g.synced_at))],
    ['Item → commit delay', hours(g.delay_h)], ['Stale after', s.threshold_h == null ? '—' : hours(s.threshold_h)],
    ['Revisions (commits touching it)', fmt(g.revisions)]])}
    <p class="st-sub">Stage timings are not measured: learn.py runs as one deterministic batch without a clock.</p>
    <h3>Connections</h3>
    ${kv([['References resolved', fmt(L.found)], ['New connections it brought', fmt(L.new)], ['Records with a connection', fmt(L.with_link)],
    ['Unresolved references', fmt(L.unresolved)], L.confirmed_by_graph != null ? ['Confirmed by the published graph', fmt(L.confirmed_by_graph)] : null,
    L.graph_pairs != null ? ['Links in the graph', fmt(L.graph_pairs)] : null])}
    <h3>Throughput</h3>
    ${kv([['Ledger events, all time', fmt(E.total)], ['Last 7 days (to the newest data)', fmt(E.d7)], ['Last 30 days', fmt(E.d30)]])}
    <p class="st-badges">${bk}</p>
    <h3>Jobs (what learn.py did)</h3>
    <ul class="st-jobs">${(s.jobs || []).map((j) => `<li>${esc(j)}</li>`).join('')}</ul>
    <h3>Errors</h3>${errs}
    <h3>Latest events</h3>${recent}
    <h3>Read from</h3><p class="st-paths">${(s.paths || []).map((p) => `<code>${esc(p)}</code>`).join(' ') || '—'}</p>`;
  openSheet(`<p class="dp-kicker">${esc(s.kind)}</p><h2>${esc(s.name)}</h2>`, body);
}

function openStage(gi) {
  const id = STAGE_IDS[gi];
  const st = doc.stages[gi] || { label: id, what: '' };
  S.stage = gi;
  S.sel = null;
  draw();
  const T = doc.totals || {};
  const rows = doc.sources.map((s) => {
    const prev = gi > 0 ? STAGE_IDS[gi - 1] : null;
    const into = s.n ? s.n[id] : null;
    const drops = (s.drops && s.drops[id]) || [];
    return `<tr><th>${esc(s.name)}</th><td class="dp-num">${fmt(into)}</td><td class="dp-num">${prev ? fmt(s.n && s.n[prev] != null && into != null ? s.n[prev] - into : null) : '—'}</td></tr>`
      + drops.map((d) => `<tr class="st-drop"><td colspan="3">− ${fmt(d.n)} ${esc(d.why)}</td></tr>`).join('');
  }).join('');
  const body = `
    <p class="st-what">${esc(st.what)}</p>
    ${kv([['Records', fmt(T.n && T.n[id])], ['Bytes', bytes(T.b && T.b[id])], ['Ledger events', fmt(T.ev && T.ev[id])]])}
    <h3>Per source</h3>
    <table class="st-tab"><thead><tr><th>Source</th><th>Passed</th><th>Stopped</th></tr></thead><tbody>${rows}</tbody></table>
    <p class="st-sub">Stage timings are not measured: learn.py runs as one deterministic batch without a clock. Counts are from its last run (data as of ${esc(timeLabel(doc.asof))}).</p>`;
  openSheet(`<p class="dp-kicker">Stage ${gi + 1} of ${STAGE_IDS.length}</p><h2>${esc(st.label)}</h2>`, body);
}
