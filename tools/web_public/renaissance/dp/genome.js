// Research Genome (dp-research 2026-12-14, docs/DATAPORT.md). A radial genealogy of every research family -> hypothesis -> parameter
// variant / result, drawn from dp/data/genome.json (tools/dp/genome_build.py). Strand tips carry the status (live / tested / rejected /
// insufficient data); leaves sit further out the newer they are. Positions are computed once (stable); the canvas redraws only on
// interaction (no idle loop); focus moves take the shared --dp-dur (full 450 ms / reduced 160 ms / static none).
import { mountShell, load, esc, fmt, usd, icon, h, motion, sourceLine } from './dpshell.js?v=1';

const { main } = mountShell({ id: 'genome' });
const ST = {
  live: { c: '#d8f8ff', strand: 'rgba(216,248,255,.75)', word: 'Live' },
  tested: { c: '#8dd7ea', strand: 'rgba(141,215,234,.17)', word: 'Tested' },
  rejected: { c: '#e07a6f', strand: 'rgba(141,215,234,.095)', word: 'Rejected' },
  insufficient: { c: '#e0b45a', strand: 'rgba(224,180,90,.30)', word: 'Insufficient data' },
};
const KIND = { runs: 'Hypothesis (stored backtests)', list: "Don't-redo list study", kept: 'Kept rejections', writeup: 'Write-up' };
const MROW = [['n', 'Trades', 'n'], ['tpw', 'Trades a week', 'd2'], ['pf', 'Profit factor', 'd2'], ['net', 'Net $', 'usd'], ['pm', '$ a month', 'usd'], ['dd', 'Max drawdown', 'usd']];
const EROW = [['win', 'Win %', 'pct'], ['p10', 'Eval pass within 10 days', 'pct'], ['f10', 'Eval fail within 10 days', 'pct'], ['pmed', 'Median days to pass', 'd1']];
const sgn = (v) => (v == null ? '—' : (v > 0 ? '+' : '') + usd(v));
const kfmt = (v) => (v == null ? '—' : (v < 0 ? '-$' : '+$') + (Math.abs(v) >= 1000 ? fmt(Math.abs(v) / 1000, 1) + 'k' : fmt(Math.abs(v))));
function val(v, f) {
  if (v == null) return null;
  return f === 'n' ? fmt(v) : f === 'd2' ? fmt(v, 2) : f === 'd1' ? fmt(v, 1) : f === 'pct' ? fmt(v, 1) + '%' : sgn(v);
}
const dur = () => ({ full: 450, reduced: 160, static: 0 }[motion.get()] ?? 450);
const wuHref = (s) => `../../#/writeup/${encodeURIComponent(s)}`;
const runHref = (id) => `../../#/run/${encodeURIComponent(id)}`;
const kgHref = (t) => `../graph.html?n=${encodeURIComponent(t)}`;

let ready = false;
const doc = await load('genome');
if (!doc || !Array.isArray(doc.hyps) || !doc.hyps.length) {
  main.append(h('div', { class: 'dp-empty' }, 'The Research Genome file (dp/data/genome.json) is missing or empty. It is written by <code>tools/dp/genome_build.py</code> from research/runs, the write-ups and docs/TESTED_AND_REJECTED.md; nothing is shown until it exists.'));
  window.DP_GENOME = { ready: () => true, empty: true };
} else {
  build(doc);
}

function build(doc) {
  const C = doc.counts || {};
  const runs = new Map(doc.runs.map((r) => [r.id, r]));
  const wus = new Map((doc.writeups || []).map((w) => [w.slug, w]));
  let detail = null;
  const detailP = new Promise((res) => setTimeout(() => load(doc.detail || 'genome_detail').then((d) => { detail = d; res(d); }), 400));

  // ---------------------------------------------------------------------------------------------- nodes + stable radial layout
  const N = [];
  const byId = new Map();
  const add = (n) => { n.i = N.length; N.push(n); byId.set(n.id, n); return n; };
  const root = add({ id: 'root', type: 'root', label: 'Research', st: 'tested', kids: [] });
  const leafDates = [];
  for (const f of doc.families) {
    const fn = add({ id: 'f:' + f.id, type: 'fam', label: f.id, ref: f, st: f.live ? 'live' : f.tested ? 'tested' : f.rejected ? 'rejected' : 'insufficient', p: root.i, kids: [] });
    root.kids.push(fn.i);
    for (const hy of doc.hyps.filter((x) => x.fam === f.id)) {
      const hn = add({ id: hy.id, type: 'hyp', label: hy.text, ref: hy, st: hy.st, p: fn.i, kids: [] });
      fn.kids.push(hn.i);
      const leaves = hy.kind === 'runs' ? hy.runs.map((id) => ({ id, ref: runs.get(id), kind: 'run' })).filter((x) => x.ref)
        : (hy.kind === 'list' || hy.kind === 'kept') ? (hy.items || []).map((x) => ({ id: x.id, ref: x, kind: 'item' }))
          : [{ id: 'leaf:' + hy.id, ref: hy, kind: 'wu' }];
      for (const L of leaves) {
        const d = L.kind === 'run' ? L.ref.b : L.kind === 'item' ? L.ref.d : hy.date;
        const ln = add({ id: L.id, type: 'leaf', kind: L.kind, label: L.kind === 'run' ? L.ref.t : L.kind === 'item' ? L.ref.lab : hy.text, ref: L.ref, hyp: hn.i,
          st: L.ref.st || hy.st, p: hn.i, date: d || '' });
        hn.kids.push(ln.i);
        if (d) leafDates.push(d);
      }
    }
  }
  leafDates.sort();
  const d0 = Date.parse(leafDates[0] || '2026-01-01'), d1 = Date.parse(leafDates[leafDates.length - 1] || '2026-12-31');
  const GAP = 6;
  const leavesAll = N.filter((n) => n.type === 'leaf');
  const slots = leavesAll.length + GAP * doc.families.length;
  let slot = 0;
  for (const fi of root.kids) {
    const f = N[fi];
    slot += GAP / 2;
    for (const hi of f.kids) for (const li of N[hi].kids) {
      const L = N[li];
      L.a = ((slot + 0.5) / slots) * Math.PI * 2 - Math.PI / 2;
      const t = L.date ? Math.max(0, Math.min(1, (Date.parse(L.date) - d0) / Math.max(1, d1 - d0))) : 0;
      L.r = 0.7 + 0.25 * t;
      slot += 1;
    }
    slot += GAP / 2;
  }
  const meanA = (ks) => { let x = 0, y = 0; for (const k of ks) { x += Math.cos(N[k].a); y += Math.sin(N[k].a); } return Math.atan2(y, x); };
  for (const fi of root.kids) {
    const f = N[fi];
    for (const hi of f.kids) {   // hypotheses sit further out the newer they are (time flows outward, the layout stays fixed)
      const hn = N[hi], t = hn.ref.date ? Math.max(0, Math.min(1, (Date.parse(hn.ref.date) - d0) / Math.max(1, d1 - d0))) : 0;
      hn.a = meanA(hn.kids); hn.r = 0.36 + 0.24 * t;
    }
    f.a = meanA(f.kids); f.r = 0.17 + 0.05 * Math.min(1, Math.log10(1 + f.ref.leaves) / 3);
  }
  root.a = 0; root.r = 0;
  for (const n of N) {
    n.x = n.r * Math.cos(n.a); n.y = n.r * Math.sin(n.a);
    if (n.p == null) continue;
    const p = N[n.p], mr = (p.r + n.r) / 2, pa = n.type === 'fam' ? n.a : p.a;
    n.cp = [p.x, p.y, mr * Math.cos(pa), mr * Math.sin(pa), mr * Math.cos(n.a), mr * Math.sin(n.a), n.x, n.y];
  }

  // ---------------------------------------------------------------------------------------------- page skeleton
  const on = { live: true, tested: true, rejected: true, insufficient: true };
  main.insertAdjacentHTML('beforeend', `
    <div class="rg-strip" role="list">
      <div class="rg-stat" role="listitem"><b>${fmt(C.hypotheses)}</b><span>hypotheses</span></div>
      <div class="rg-stat" role="listitem"><b>${fmt(C.runs)}</b><span>stored backtests</span></div>
      <div class="rg-stat" role="listitem"><b>${fmt(C.rejections_kept)}</b><span>rejections kept</span></div>
      <div class="rg-stat" role="listitem"><b>${fmt(C.duplicates)}</b><span>likely duplicates</span></div>
    </div>
    <div class="rg-chips" role="group" aria-label="Show statuses">
      ${Object.entries(ST).map(([k, s]) => `<button type="button" class="dp-chip" data-st="${k}" aria-pressed="true"><i style="background:${s.c}"></i>${s.word} <small>${fmt(C['hyp_' + k])}</small></button>`).join('')}
    </div>
    <div class="rg-search"><label>${icon('search')}<input type="search" id="rgq" placeholder="Search hypotheses, runs, rejections…" autocomplete="off" aria-label="Search the genome"></label><ul class="rg-results" id="rgres"></ul></div>
    <div class="rg-layout">
      <section class="rg-stage" id="rgstage" aria-label="Research genome: radial genealogy">
        <canvas id="rgc" role="img" aria-label="Research families branch into hypotheses and their tested variants; tap a strand to open it"></canvas>
        <div class="rg-sel" id="rgsel"></div>
        <div class="rg-tools"><button type="button" id="rgin" aria-label="Zoom in">+</button><button type="button" id="rgout" aria-label="Zoom out">−</button><button type="button" id="rgfit" aria-label="Show the whole genome">${icon('expand')}</button></div>
      </section>
      <p class="rg-hint">Drag to move · pinch or +/− to zoom · tap a strand tip. Newer hypotheses and results sit further out; tip colour = status.</p>
      <div>
        <section class="dp-panel" id="rgbranch"></section>
        <section class="dp-panel"><h2>${icon('search')} Likely duplicates</h2><p class="dp-muted" style="margin:0 0 6px;font-size:12.5px">${esc(doc.rules?.dup || '')}</p><ul class="rg-dups" id="rgdups"></ul></section>
      </div>
    </div>
    ${sourceLine(doc.src, doc.asof)}
    <p class="dp-src">Statuses: live = ${esc(doc.rules?.live || '')}; insufficient data = ${esc(doc.rules?.insufficient || '')}. Follow-ups: ${esc(doc.rules?.follow || '')}. Money is after costs as each run records it; history, not a forecast.</p>`);
  const sheet = h('aside', { class: 'dp-sheet rg-sheet', role: 'dialog', 'aria-modal': 'false', 'aria-label': 'Details', tabindex: '-1' });
  const cmpbar = h('div', { class: 'rg-cmpbar', hidden: true }, '<span id="rgcmpt"></span><button type="button" class="dp-btn" id="rgcmpx">Cancel</button>');
  document.body.append(sheet, cmpbar);
  const $ = (id) => document.getElementById(id);
  const canvas = $('rgc'), stage = $('rgstage'), ctx = canvas.getContext('2d');

  // ---------------------------------------------------------------------------------------------- view + drawing
  let W = 300, H = 300, R = 120, dpr = 1, s = 1, tx = 0, ty = 0, sel = null, hot = new Set(), raf = 0, anim = null;
  const visible = (n) => (n.type === 'leaf' || n.type === 'hyp') ? on[n.st] : true;
  function resize() {
    const w = stage.clientWidth;
    W = w; H = Math.round(Math.min(w, Math.max(320, innerHeight * 0.62), 620));
    stage.style.height = H + 'px';
    dpr = Math.min(window.devicePixelRatio || 1, 2);
    canvas.width = Math.round(W * dpr); canvas.height = Math.round(H * dpr);
    R = Math.min(W, H) / 2 * 0.8;
    draw();
  }
  function req() { if (!raf) raf = requestAnimationFrame(() => { raf = 0; draw(); }); }
  function curve(n) { const c = n.cp; ctx.moveTo(c[0], c[1]); ctx.bezierCurveTo(c[2], c[3], c[4], c[5], c[6], c[7]); }
  function draw() {
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    const k = R * s;
    ctx.setTransform(dpr * k, 0, 0, dpr * k, dpr * (W / 2 + tx), dpr * (H / 2 + ty));
    const px = 1 / k;
    const dim = sel ? 0.28 : 1;
    ctx.globalCompositeOperation = 'lighter';
    // strands, batched by style
    const groups = new Map();
    for (const n of N) {
      if (!n.cp || !visible(n)) continue;
      const key = n.type === 'fam' ? 'fam' : n.type === 'hyp' ? 'hyp' : 'l:' + n.st;
      (groups.get(key) || groups.set(key, []).get(key)).push(n);
    }
    for (const [key, list] of groups) {
      ctx.beginPath();
      for (const n of list) curve(n);
      ctx.globalAlpha = dim;
      ctx.strokeStyle = key === 'fam' ? 'rgba(141,215,234,.55)' : key === 'hyp' ? 'rgba(141,215,234,.30)' : ST[key.slice(2)].strand;
      ctx.lineWidth = (key === 'fam' ? 1.1 : key === 'hyp' ? 0.8 : 0.6) * px * Math.min(1.6, Math.sqrt(s));
      ctx.stroke();
    }
    if (sel) {
      ctx.globalAlpha = 1;
      ctx.beginPath();
      for (const i of hot) { const n = N[i]; if (n.cp && visible(n)) curve(n); }
      ctx.strokeStyle = 'rgba(216,248,255,.85)';
      ctx.lineWidth = 1.2 * px * Math.min(1.6, Math.sqrt(s));
      ctx.stroke();
    }
    ctx.globalCompositeOperation = 'source-over';
    // leaf tips by status
    const tip = 1.1 * px * Math.min(2.2, Math.sqrt(s));
    for (const st of Object.keys(ST)) {
      if (!on[st]) continue;
      ctx.beginPath();
      for (const n of leavesAll) if (n.st === st) { ctx.moveTo(n.x + tip, n.y); ctx.arc(n.x, n.y, tip, 0, 6.2832); }
      ctx.globalAlpha = (sel ? 0.35 : 1) * (st === 'rejected' ? 0.38 : 0.95);
      ctx.fillStyle = ST[st].c;
      ctx.fill();
    }
    // hypothesis knots + family hubs
    ctx.globalAlpha = dim;
    ctx.beginPath();
    for (const fi of root.kids) for (const hi of N[fi].kids) {
      const n = N[hi]; if (!visible(n)) continue;
      const r = (0.7 + Math.sqrt(n.kids.length) * 0.2) * px * Math.min(2, Math.sqrt(s));
      ctx.moveTo(n.x + r, n.y); ctx.arc(n.x, n.y, r, 0, 6.2832);
    }
    ctx.fillStyle = 'rgba(141,215,234,.7)';
    ctx.fill();
    ctx.globalAlpha = 1;
    for (const fi of root.kids) {
      const n = N[fi], r = (1.8 + Math.sqrt(n.ref.leaves) * 0.1) * px * Math.min(2, Math.sqrt(s));
      const g = ctx.createRadialGradient(n.x, n.y, 0, n.x, n.y, r * 3.2);
      g.addColorStop(0, 'rgba(216,248,255,.22)'); g.addColorStop(1, 'rgba(216,248,255,0)');
      ctx.fillStyle = g; ctx.beginPath(); ctx.arc(n.x, n.y, r * 3.2, 0, 6.2832); ctx.fill();
      ctx.fillStyle = sel && !hot.has(fi) ? 'rgba(216,248,255,.45)' : '#d8f8ff';
      ctx.beginPath(); ctx.arc(n.x, n.y, r, 0, 6.2832); ctx.fill();
    }
    ctx.fillStyle = '#d8f8ff'; ctx.beginPath(); ctx.arc(0, 0, 3 * px, 0, 6.2832); ctx.fill();
    if (sel) {   // the selected node: a thin ring
      const n = N[sel];
      ctx.strokeStyle = '#d8f8ff'; ctx.lineWidth = 1.3 * px;
      ctx.beginPath(); ctx.arc(n.x, n.y, 6 * px, 0, 6.2832); ctx.stroke();
    }
    labels(k);
  }
  function labels(k) {
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.textBaseline = 'middle';
    const placed = [[W - 160, H - 58, W, H]];   // the zoom tools (bottom right)
    const fits = (x, y, w) => {
      const r = [x - 2, y - 8, x + w + 2, y + 8];
      if (r[0] < 2 || r[2] > W - 2 || r[1] < 2 || r[3] > H - 2) return null;
      for (const q of placed) if (!(r[2] < q[0] || r[0] > q[2] || r[3] < q[1] || r[1] > q[3])) return null;
      placed.push(r); return r;
    };
    const sx = (x) => W / 2 + tx + x * k, sy = (y) => H / 2 + ty + y * k;
    const put = (text, x, y, align, font, color) => {
      ctx.font = font;
      let t = text; let w = ctx.measureText(t).width;
      while (w > 150 && t.length > 8) { t = t.slice(0, -2); w = ctx.measureText(t + '…').width; }
      if (t !== text) t += '…';
      let lx = align === 'right' ? x - w : align === 'center' ? x - w / 2 : x;
      lx = Math.max(4, Math.min(W - w - 4, lx));
      if (!fits(lx, y, w)) return false;
      ctx.fillStyle = 'rgba(5,6,8,.72)'; ctx.fillRect(lx - 2, y - 7, w + 4, 14);
      ctx.fillStyle = color; ctx.fillText(t, lx, y);
      return true;
    };
    const fams = root.kids.map((i) => N[i]).sort((a, b) => (sel && hot.has(b.i)) - (sel && hot.has(a.i)) || b.ref.leaves - a.ref.leaves);
    for (const f of fams) {
      const ca = Math.cos(f.a), sa = Math.sin(f.a), rr = 0.97 + 0.02;
      const x = sx(rr * ca), y = sy(rr * sa);
      put(f.label, x + (ca > 0.25 ? 4 : ca < -0.25 ? -4 : 0), y, ca > 0.25 ? 'left' : ca < -0.25 ? 'right' : 'center', '500 11px Inter, system-ui, sans-serif',
        sel && hot.has(f.i) ? '#d8f8ff' : '#8a95a3');
    }
    if (s > 1.7) {   // hypothesis labels appear as the view zooms in (selected family first)
      let shown = 0;
      const hy = N.filter((n) => n.type === 'hyp' && visible(n)).sort((a, b) => (hot.has(b.i) - hot.has(a.i)) || b.kids.length - a.kids.length);
      for (const n of hy) {
        const x = sx(n.x), y = sy(n.y);
        if (x < 0 || x > W || y < 0 || y > H) continue;
        if (put(n.label, x + 5, y, 'left', '400 10.5px Inter, system-ui, sans-serif', hot.has(n.i) ? '#f1f4f8' : '#8a95a3') && ++shown > 30) break;
      }
    }
    ctx.font = '600 11px Inter, system-ui, sans-serif';
    if (s < 1.7) put('Research', sx(0) + 6, sy(0) - 10, 'left', '600 11px Inter, system-ui, sans-serif', '#f1f4f8');
  }

  // ---------------------------------------------------------------------------------------------- interaction
  const clampS = (v) => Math.max(0.8, Math.min(14, v));
  function zoomAt(f, mx, my) {
    const ns = clampS(s * f), lx = (mx - W / 2 - tx) / (R * s), ly = (my - H / 2 - ty) / (R * s);
    s = ns; tx = mx - W / 2 - lx * R * s; ty = my - H / 2 - ly * R * s; req();
  }
  function animateTo(ns, ntx, nty) {
    const d = dur();
    cancelAnimationFrame(anim);
    if (!d) { s = ns; tx = ntx; ty = nty; req(); return; }
    const s0 = s, x0 = tx, y0 = ty, t0 = performance.now();
    const step = (t) => {
      const u = Math.min(1, (t - t0) / d), e = 1 - Math.pow(1 - u, 3);
      s = s0 + (ns - s0) * e; tx = x0 + (ntx - x0) * e; ty = y0 + (nty - y0) * e; draw();
      if (u < 1) anim = requestAnimationFrame(step);
    };
    anim = requestAnimationFrame(step);
  }
  function focus(n) {
    const ns = n.type === 'root' ? 1 : n.type === 'fam' ? Math.max(s, 1.8) : Math.max(s, 3.2);
    animateTo(ns, -n.x * R * ns, -n.y * R * ns);
  }
  const ptr = new Map();
  let drag = null, pinch = null, moved = false, lastTap = 0;
  const local = (e) => { const b = canvas.getBoundingClientRect(); return [e.clientX - b.left, e.clientY - b.top]; };
  canvas.addEventListener('pointerdown', (e) => {
    canvas.setPointerCapture(e.pointerId);
    ptr.set(e.pointerId, local(e));
    if (ptr.size === 1) { drag = { p: local(e), tx, ty }; moved = false; } else if (ptr.size === 2) {
      const [a, b] = [...ptr.values()];
      pinch = { d: Math.hypot(a[0] - b[0], a[1] - b[1]) || 1, s, m: [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2] };
      drag = null; moved = true;
    }
  });
  canvas.addEventListener('pointermove', (e) => {
    if (!ptr.has(e.pointerId)) return;
    ptr.set(e.pointerId, local(e));
    if (pinch && ptr.size >= 2) {
      const [a, b] = [...ptr.values()];
      const d = Math.hypot(a[0] - b[0], a[1] - b[1]) || 1;
      zoomAt((pinch.s * d / pinch.d) / s, pinch.m[0], pinch.m[1]);
    } else if (drag) {
      const p = local(e), dx = p[0] - drag.p[0], dy = p[1] - drag.p[1];
      if (Math.abs(dx) + Math.abs(dy) > 6) moved = true;
      if (moved) { tx = drag.tx + dx; ty = drag.ty + dy; req(); }
    }
  });
  const up = (e) => {
    const wasDrag = drag && !moved;
    ptr.delete(e.pointerId);
    if (ptr.size < 2) pinch = null;
    if (e.type === 'pointerup' && wasDrag) {
      const [mx, my] = local(e), now = performance.now();
      if (now - lastTap < 300) { zoomAt(2, mx, my); lastTap = 0; } else { lastTap = now; tapAt(mx, my); }
    }
    if (!ptr.size) drag = null;
  };
  canvas.addEventListener('pointerup', up);
  canvas.addEventListener('pointercancel', up);
  canvas.addEventListener('wheel', (e) => { e.preventDefault(); const [mx, my] = local(e); zoomAt(Math.exp(-e.deltaY * 0.0015), mx, my); }, { passive: false });
  $('rgin').onclick = () => zoomAt(1.6, W / 2, H / 2);
  $('rgout').onclick = () => zoomAt(1 / 1.6, W / 2, H / 2);
  $('rgfit').onclick = () => { select(null); animateTo(1, 0, 0); };
  function tapAt(mx, my) {
    const lx = (mx - W / 2 - tx) / (R * s), ly = (my - H / 2 - ty) / (R * s), lim = 18 / (R * s);
    let best = null, bd = Infinity;
    for (const n of N) {
      if (!visible(n)) continue;
      const d = Math.hypot(n.x - lx, n.y - ly) - (n.type === 'fam' ? 6 : n.type === 'hyp' ? 2 : 0) / (R * s);
      if (d < bd) { bd = d; best = n; }
    }
    if (best && bd < lim) { select(best.i); open(best); } else { select(null); closeSheet(); }
  }

  // ---------------------------------------------------------------------------------------------- selection
  function select(i) {
    sel = i; hot = new Set();
    if (i != null) {
      for (let k = i; k != null; k = N[k].p) hot.add(k);
      const walk = (k) => { hot.add(k); for (const c of N[k].kids || []) walk(c); };
      walk(i);
      const n = N[i];
      $('rgsel').textContent = `${n.type === 'fam' ? 'Family' : n.type === 'hyp' ? 'Hypothesis' : n.type === 'root' ? '' : 'Result'} · ${n.label}`;
      const fam = n.type === 'fam' ? n : n.type === 'hyp' ? N[n.p] : n.type === 'leaf' ? N[N[n.p].p] : null;
      if (fam) branch(fam.ref.id, n.type === 'hyp' ? n.id : n.type === 'leaf' ? N[n.p].id : null);
      try { history.replaceState(null, '', '?id=' + encodeURIComponent(n.id)); } catch (e) { /* file:// */ }
    } else {
      $('rgsel').textContent = '';
    }
    req();
  }

  // ---------------------------------------------------------------------------------------------- the branch (tidy tree)
  let branchFam = null, branchLimit = 30;
  function hypMeta(hn) {
    const hy = hn.ref;
    if (hy.kind === 'runs') {
      const rs = hy.runs.map((id) => runs.get(id)).filter(Boolean);
      const pf = rs.map((r) => r.m?.[0]?.[2]).filter((v) => v != null).sort((a, b) => b - a);
      return `${hy.date || 'undated'} · ${rs.length} variant${rs.length === 1 ? '' : 's'}${pf.length ? ` · best 2026 PF ${fmt(pf[0], 2)}` : ''}`;
    }
    if (hy.kind === 'list' || hy.kind === 'kept') return `${hy.date || 'undated'} · ${hy.items.length} result${hy.items.length === 1 ? '' : 's'} · ${hy.kind === 'kept' ? 'kept permanently' : "don't-redo list"}`;
    return `${hy.date || 'undated'} · write-up (${esc(hy.w || hy.st)})`;
  }
  function branch(famId, openHyp) {
    const fn = byId.get('f:' + famId);
    if (!fn) return;
    if (branchFam !== famId) branchLimit = 30;
    branchFam = famId;
    const el = $('rgbranch');
    const hs = fn.kids.map((i) => N[i]).filter(visible);
    if (openHyp) { const k = hs.findIndex((x) => x.id === openHyp); if (k >= branchLimit) branchLimit = k + 1; }
    el.innerHTML = `<div class="rg-branch-head"><h2>${icon('genome')} Branch</h2>
      <select class="rg-famsel" id="rgfam" aria-label="Research family">${doc.families.map((f) => `<option value="${esc(f.id)}"${f.id === famId ? ' selected' : ''}>${esc(f.id)} (${fmt(f.hyps)})</option>`).join('')}</select></div>
      <p class="dp-muted" style="margin:6px 0 0;font-size:12.5px">${fmt(fn.ref.hyps)} hypotheses · ${fmt(fn.ref.leaves)} results · ${['live', 'tested', 'rejected', 'insufficient'].map((k) => `${fmt(fn.ref[k])} ${ST[k].word.toLowerCase()}`).join(' · ')}</p>
      <ul class="rg-tree">${hs.slice(0, branchLimit).map((hn) => `<li data-id="${esc(hn.id)}"><button type="button" class="rg-hrow" data-open="${esc(hn.id)}" aria-expanded="${hn.id === openHyp}">
        <span class="dot" style="background:${ST[hn.st].c}"></span><span class="tx"><b>${esc(hn.label)}</b><span>${hypMeta(hn)}${hn.ref.dup ? '<span class="flag">possible duplicate</span>' : ''}</span></span></button>
        ${hn.id === openHyp ? variants(hn) : ''}</li>`).join('')}</ul>
      ${hs.length > branchLimit ? `<button type="button" class="dp-btn rg-more" id="rgmore">Show ${Math.min(30, hs.length - branchLimit)} more of ${hs.length - branchLimit}</button>` : ''}`;
    $('rgfam').onchange = (e) => { const f = byId.get('f:' + e.target.value); select(f.i); focus(f); };
    const more = $('rgmore'); if (more) more.onclick = () => { branchLimit += 30; branch(famId, openHyp); };
  }
  function variants(hn) {
    return `<ul class="rg-vars">${hn.kids.slice(0, 40).map((i) => {
      const L = N[i];
      const m = L.kind === 'run' ? L.ref.m : null;
      const meta = m ? `PF ${m[0] ? fmt(m[0][2], 2) : '—'} / ${m[1] ? fmt(m[1][2], 2) : '—'} · ${m[0] ? kfmt(m[0][3]) : '—'}` : (L.date || '');
      return `<li><button type="button" data-open="${esc(L.id)}"><span class="dot" style="width:7px;height:7px;border-radius:50%;background:${ST[L.st]?.c || '#8a95a3'}"></span><span class="vt">${esc(L.label)}</span><span class="vm">${meta}</span></button></li>`;
    }).join('')}${hn.kids.length > 40 ? `<li class="dp-muted" style="font-size:11px;padding:6px">+ ${hn.kids.length - 40} more: open the hypothesis</li>` : ''}</ul>`;
  }
  $('rgbranch').addEventListener('click', (e) => {
    const b = e.target.closest('[data-open]');
    if (!b) return;
    const n = byId.get(b.dataset.open);
    if (!n) return;
    if (n.type === 'hyp' && b.classList.contains('rg-hrow') && b.getAttribute('aria-expanded') !== 'true') { select(n.i); focus(n); return; }
    select(n.i); open(n);
  });

  // ---------------------------------------------------------------------------------------------- duplicates
  const dupEl = $('rgdups');
  dupEl.innerHTML = (doc.dups || []).length ? doc.dups.map((d, k) => {
    const a = byId.get(d.a), b = byId.get(d.b);
    if (!a || !b) return '';
    return `<li><button type="button" data-dup="${k}"><span class="pair"><span>${esc(a.label)}</span><span class="sim">${fmt(d.sim * 100)}%</span><span>${esc(b.label)}</span></span></button></li>`;
  }).join('') : '<li class="dp-empty">No likely duplicates by the rule above.</li>';
  dupEl.addEventListener('click', (e) => { const b = e.target.closest('[data-dup]'); if (!b) return; const d = doc.dups[+b.dataset.dup]; compare(byId.get(d.a), byId.get(d.b), d.sim); });

  // ---------------------------------------------------------------------------------------------- search
  const q = $('rgq'), res = $('rgres');
  const index = N.filter((n) => n.type !== 'root').map((n) => [n, (n.label + ' ' + n.id).toLowerCase()]);
  q.addEventListener('input', () => {
    const t = q.value.trim().toLowerCase().split(/\s+/).filter(Boolean);
    if (!t.length) { res.innerHTML = ''; return; }
    const hits = [];
    for (const [n, s2] of index) { if (t.every((w) => s2.includes(w))) { hits.push(n); if (hits.length >= 14) break; } }
    res.innerHTML = hits.length ? hits.map((n) => `<li><button type="button" data-open="${esc(n.id)}"><span class="dot" style="width:8px;height:8px;border-radius:50%;flex:none;background:${ST[n.st]?.c || '#8dd7ea'}"></span><span class="t">${esc(n.label)}</span><span class="k">${n.type === 'fam' ? 'family' : n.type === 'hyp' ? 'hypothesis' : n.kind === 'run' ? 'run' : 'result'}</span></button></li>`).join('')
      : '<li class="dp-empty" style="border:0">Nothing matches. Missing is not zero: the idea may not have been tested yet.</li>';
  });
  res.addEventListener('click', (e) => { const b = e.target.closest('[data-open]'); if (!b) return; const n = byId.get(b.dataset.open); res.innerHTML = ''; q.value = ''; select(n.i); focus(n); open(n); });

  // ---------------------------------------------------------------------------------------------- status filter
  main.querySelector('.rg-chips').addEventListener('click', (e) => {
    const b = e.target.closest('[data-st]'); if (!b) return;
    on[b.dataset.st] = !on[b.dataset.st];
    b.setAttribute('aria-pressed', String(on[b.dataset.st]));
    if (branchFam) branch(branchFam, null);
    req();
  });

  // ---------------------------------------------------------------------------------------------- the detail sheet
  let cmpA = null;
  function openSheet(html) {
    sheet.innerHTML = html;
    sheet.classList.add('open');
    sheet.querySelector('.rg-close')?.addEventListener('click', closeSheet);
  }
  function closeSheet() { sheet.classList.remove('open'); }
  addEventListener('keydown', (e) => { if (e.key === 'Escape') closeSheet(); });
  sheet.addEventListener('click', (e) => {
    const o = e.target.closest('[data-open]');
    if (o) { const n = byId.get(o.dataset.open); if (n) { select(n.i); focus(n); open(n); } return; }
    const c = e.target.closest('[data-cmp]');
    if (c) { const n = byId.get(c.dataset.cmp); if (n) { cmpA = n; $('rgcmpt').textContent = `Compare: ${n.label} — now pick a second node`; cmpbar.hidden = false; closeSheet(); } }
  });
  $('rgcmpx').onclick = () => { cmpA = null; cmpbar.hidden = true; };
  const top = (kicker, title, st) => `<div class="rg-sheet-top"><div class="tt"><div class="dp-kicker">${esc(kicker)}</div><h3>${esc(title)}</h3>
      ${st ? `<span class="dp-badge" style="color:${ST[st].c};border-color:${ST[st].c}55">${ST[st].word}</span>` : ''}</div>
      <button type="button" class="rg-close" aria-label="Close">${icon('close')}</button></div>`;
  const sec = (title, body) => (body ? `<div class="rg-sec"><h4>${esc(title)}</h4>${body}</div>` : '');
  const nodeList = (ids, why) => (ids && ids.length ? `<ul class="rg-list">${ids.map((id) => byId.get(id)).filter(Boolean).map((n) => `<li><button type="button" data-open="${esc(n.id)}"><span class="dot" style="width:8px;height:8px;border-radius:50%;flex:none;background:${ST[n.st]?.c}"></span><span class="grow">${esc(n.label)}</span><span class="m">${esc(n.ref?.date || n.date || '')}</span></button></li>`).join('')}</ul>${why ? `<p class="dp-src">${esc(why)}</p>` : ''}` : '');
  function metricTable(m, ev) {
    const sp = doc.spans || ['2026', '2021-25'];
    const rows = MROW.map(([k, lab, f], j) => [lab, m?.[0]?.[j], m?.[1]?.[j], f]).concat(ev ? EROW.map(([k, lab, f], j) => [lab, ev?.[0]?.[j], ev?.[1]?.[j], f]) : []);
    return `<table class="rg-kv"><thead><tr><th>Period</th>${sp.map((x) => `<th>${esc(x)}</th>`).join('')}</tr></thead><tbody>${rows.map(([lab, a, b, f]) => `<tr><td>${esc(lab)}</td>${[a, b].map((v) => (v == null ? '<td class="na" aria-label="not recorded">—</td>' : `<td>${val(v, f)}</td>`)).join('')}</tr>`).join('')}</tbody></table>`;
  }
  async function open(n) {
    if (cmpA && cmpA !== n) { const a = cmpA; cmpA = null; cmpbar.hidden = true; compare(a, n); return; }
    if (n.type === 'root') { closeSheet(); return; }
    if (n.type === 'fam') {
      const f = n.ref;
      openSheet(top('Research family', f.id, null) + sec('Counts', `<table class="rg-kv"><tbody>
          <tr><td>Hypotheses</td><td>${fmt(f.hyps)}</td></tr><tr><td>Results (runs + list results)</td><td>${fmt(f.leaves)}</td></tr>
          ${Object.keys(ST).map((k) => `<tr><td>${ST[k].word}</td><td>${fmt(f[k])}</td></tr>`).join('')}</tbody></table>`)
        + sec('Open', `<div class="rg-links">${f.kg ? `<a class="dp-btn" href="${kgHref(f.kg)}">${icon('universe')} Knowledge Universe</a>` : ''}<a class="dp-btn" href="matrix.html?m=research&amp;row=${encodeURIComponent(f.id)}">${icon('matrix')} By market year</a></div>`));
      return;
    }
    const hy = n.type === 'hyp' ? n.ref : N[n.hyp].ref;
    if (n.type === 'hyp') {
      let body = sec('Hypothesis', `<p>${esc(hy.text)}</p><p class="dp-src">${esc(KIND[hy.kind] || hy.kind)} · family ${esc(hy.fam)}${hy.fam_by ? ` (assigned by ${esc(hy.fam_by)})` : ''} · ${esc(hy.date || 'undated')}${hy.last ? ' to ' + esc(hy.last) : ''}${hy.nq ? ` · ${hy.nq} wordings that differ only in their numbers` : ''}</p>`);
      if (hy.kind === 'runs') {
        const rs = hy.runs.map((id) => runs.get(id)).filter(Boolean);
        const by = [...rs].sort((a, b) => (b.m?.[0]?.[3] ?? -1e12) - (a.m?.[0]?.[3] ?? -1e12));
        body += sec(`Parameter variants · stored backtests (${rs.length})`, `<table class="rg-kv"><thead><tr><th>Variant</th><th>PF 2026</th><th>PF 21-25</th><th>Net 2026</th></tr></thead><tbody>${by.slice(0, 12).map((r) => `<tr><td><button type="button" data-open="${esc(r.id)}" style="min-height:44px;text-align:left;color:${ST[r.st].c}">${esc(r.t)}</button></td><td>${r.m?.[0] ? fmt(r.m[0][2], 2) : '—'}</td><td>${r.m?.[1] ? fmt(r.m[1][2], 2) : '—'}</td><td>${r.m?.[0] ? kfmt(r.m[0][3]) : '—'}</td></tr>`).join('')}</tbody></table>${rs.length > 12 ? `<p class="dp-src">Showing the 12 with the most 2026 net $ of ${rs.length}; every variant is a strand of this hypothesis.</p>` : ''}`);
      } else if (hy.kind === 'list' || hy.kind === 'kept') {
        body += sec(`Results (${hy.items.length})`, nodeList(hy.items.map((x) => x.id)));
      } else {
        body += sec('Write-up verdict', `<p>${esc(hy.why || '')}</p>`);
      }
      body += sec('Sources', `<div class="rg-links">${[hy.wu, ...(hy.wus || [])].filter((x, k, a) => x && a.indexOf(x) === k).slice(0, 4).map((w) => `<a class="dp-btn" href="${wuHref(w)}">Write-up: ${esc(wus.get(w)?.title?.slice(0, 40) || w)}</a>`).join('')}${hy.kg ? `<a class="dp-btn" href="${kgHref(hy.kg)}">${icon('universe')} In the graph</a>` : ''}<a class="dp-btn" href="evidence.html?genome=${encodeURIComponent(hy.id)}">${icon('evidence')} Evidence</a></div>${hy.src ? `<p class="rg-path">${esc(hy.src)}</p>` : ''}`);
      body += sec('Likely duplicates', nodeList(hy.dup, 'Same idea by text (see the rule above): check it before testing again.'));
      body += sec('Follow-up tests', nodeList(hy.fu, 'Later hypotheses of the same family with similar wording: a related later test, not a proven link.'));
      const back = doc.hyps.filter((x) => (x.fu || []).includes(hy.id)).map((x) => x.id);
      body += sec('Follows from', nodeList(back));
      body += `<div class="rg-sec"><button type="button" class="dp-btn" data-cmp="${esc(n.id)}">Compare with…</button></div>`;
      openSheet(top(KIND[hy.kind] || 'Hypothesis', hy.text.length > 90 ? hy.text.slice(0, 88) + '…' : hy.text, hy.st) + body);
      return;
    }
    // a leaf: one run (backtest), one list result, or a write-up
    if (n.kind === 'wu') { open(N[n.hyp]); return; }
    const draw1 = (d) => {
      if (n.kind === 'run') {
        const r = n.ref, dd = d?.runs?.[r.id];
        const pv = dd?.pv ? Object.entries(dd.pv).map(([k, v]) => `<tr><td>${esc(k)}</td><td style="text-align:left" class="rg-path">${esc(v)}</td></tr>`).join('') : '';
        const str = (i) => (i == null || i < 0 ? '' : esc(d?.strings?.[i] || ''));
        let body = sec('Result', `<p class="dp-src" style="margin:0">${esc(r.w || ST[r.st].word)} · built ${esc(r.b || '?')} · family ${esc(r.f)} · run <span class="rg-path">${esc(r.id)}</span></p>`)
          + sec('Backtest numbers (costs in, as the run records them)', metricTable(r.m, dd?.ev));
        body += d ? (sec(r.st === 'rejected' ? 'Rejection reason' : 'Verdict', dd?.why ? `<p>${esc(dd.why)}</p>` : '<p class="dp-muted">The run gives no reason beyond its title.</p>')
          + sec('Parameters that differ from its sibling variants', pv ? `<table class="rg-kv"><tbody>${pv}</tbody></table>` : '')
          + sec('How it was run', `<p class="dp-src" style="margin:0">${[str(dd?.da), str(dd?.me), str(dd?.nt)].filter(Boolean).join(' · ') || '—'}</p>`)) : sec('Detail', '<p class="dp-muted">Loading the rejection reason and parameters…</p>');
        body += sec('Sources', `<div class="rg-links"><a class="dp-btn" href="${runHref(r.id)}">Open the run</a>${r.wu ? `<a class="dp-btn" href="${wuHref(r.wu)}">Write-up</a>` : ''}</div><p class="rg-path">research/runs/${esc(r.id)}.json</p>`);
        body += sec('Hypothesis', nodeList([N[n.hyp].id]));
        body += `<div class="rg-sec"><button type="button" class="dp-btn" data-cmp="${esc(n.id)}">Compare with…</button></div>`;
        openSheet(top('Parameter variant · backtest', r.t, r.st) + body);
      } else {
        const x = n.ref, dd = d?.items?.[x.id];
        let body = sec('Result', `<p class="dp-src" style="margin:0">${esc(x.d || 'undated')} · ${esc(hy.kind === 'kept' ? 'kept permanently: its source line is no longer in the repo' : "docs/TESTED_AND_REJECTED.md (the don't-redo list)")}</p>`);
        body += d ? sec(x.st === 'insufficient' ? 'Why it is not decided' : 'Rejection reason (as recorded)', `<p>${esc(dd?.why || x.lab)}</p>`) : sec('Detail', '<p class="dp-muted">Loading the recorded text…</p>');
        if (dd?.lr?.length) body += sec('Runs behind it', nodeList(dd.lr));
        body += sec('Sources', `<div class="rg-links">${dd?.wu ? `<a class="dp-btn" href="${wuHref(dd.wu)}">Write-up</a>` : ''}<a class="dp-btn" href="evidence.html?genome=${encodeURIComponent(hy.id)}">${icon('evidence')} Evidence</a></div>${dd?.path ? `<p class="rg-path">${esc(dd.path)}</p>` : ''}`);
        body += sec('Study', nodeList([N[n.hyp].id]));
        body += `<div class="rg-sec"><button type="button" class="dp-btn" data-cmp="${esc(n.id)}">Compare with…</button></div>`;
        openSheet(top(hy.text, x.lab, x.st) + body);
      }
    };
    draw1(detail);
    if (!detail) detailP.then((d) => { if (sheet.classList.contains('open') && N[sel] === n) draw1(d); });
  }

  // ---------------------------------------------------------------------------------------------- compare two experiments
  function summary(n) {
    if (!n) return { title: '—', rows: [] };
    if (n.kind === 'run') { const m = n.ref.m || []; return { title: n.ref.t, st: n.st, sub: `run ${n.ref.id} · ${n.ref.b}`, m }; }
    const hy = n.type === 'hyp' ? n.ref : n.type === 'leaf' ? N[n.hyp].ref : null;
    if (hy && hy.kind === 'runs') {
      const rs = hy.runs.map((id) => runs.get(id)).filter(Boolean);
      const best = (j, c) => { const v = rs.map((r) => r.m?.[j]?.[c]).filter((x) => x != null).sort((a, b) => b - a); return v.length ? v[0] : null; };
      const med = (j, c) => { const v = rs.map((r) => r.m?.[j]?.[c]).filter((x) => x != null).sort((a, b) => a - b); return v.length ? v[Math.floor(v.length / 2)] : null; };
      return { title: hy.text, st: hy.st, sub: `${rs.length} variants · ${hy.date}`, agg: [['Variants', String(rs.length)], ['Best PF 2026', best(0, 2) == null ? '—' : fmt(best(0, 2), 2)], ['Median PF 2026', med(0, 2) == null ? '—' : fmt(med(0, 2), 2)], ['Best net 2026', kfmt(best(0, 3))], ['Median PF 2021-25', med(1, 2) == null ? '—' : fmt(med(1, 2), 2)], ['Median net 2021-25', kfmt(med(1, 3))]] };
    }
    return { title: n.label, st: n.st, sub: `${hy?.date || n.date || ''} · ${KIND[hy?.kind] || ''}`, text: detail?.items?.[n.id]?.why || hy?.why || '' };
  }
  function compare(a, b, sim) {
    const A = summary(a), B = summary(b);
    const col = (S) => `<div><div class="dp-kicker">${esc(S.sub || '')}</div><p style="margin:4px 0;font-size:13.5px;font-weight:550">${esc(S.title)}</p>${S.st ? `<span class="dp-badge" style="color:${ST[S.st].c}">${ST[S.st].word}</span>` : ''}
      ${S.m ? `<table class="rg-kv" style="margin-top:8px"><thead><tr><th></th><th>2026</th><th>21-25</th></tr></thead><tbody>${MROW.map(([k, lab, f], j) => `<tr><td>${esc(lab)}</td>${[0, 1].map((p) => (S.m?.[p]?.[j] == null ? '<td class="na">—</td>' : `<td>${val(S.m[p][j], f)}</td>`)).join('')}</tr>`).join('')}</tbody></table>` : ''}
      ${S.agg ? `<table class="rg-kv" style="margin-top:8px"><tbody>${S.agg.map(([k, v]) => `<tr><td>${esc(k)}</td><td>${esc(v)}</td></tr>`).join('')}</tbody></table>` : ''}
      ${S.text ? `<p style="font-size:12.5px;color:var(--dp-text2);margin-top:8px">${esc(S.text.slice(0, 420))}</p>` : ''}</div>`;
    openSheet(top('Compare two experiments', sim != null ? `Likely duplicates · ${fmt(sim * 100)}% word match` : 'Side by side', null)
      + `<div class="rg-cmp rg-sec">${col(A)}${col(B)}</div><div class="rg-sec rg-links"><button type="button" class="dp-btn" data-open="${esc(a.id)}">Open left</button><button type="button" class="dp-btn" data-open="${esc(b.id)}">Open right</button></div>
      <p class="dp-src">Numbers are each record's own (costs in, its own sizing); a higher number in one backtest is not proof of a better future.</p>`);
  }

  // ---------------------------------------------------------------------------------------------- start
  new ResizeObserver(() => resize()).observe(stage);
  resize();
  branch(doc.families[0].id, null);
  const want = new URLSearchParams(location.search).get('id');
  if (want && byId.has(want)) { const n = byId.get(want); select(n.i); focus(n); open(n); }
  ready = true;
  window.DP_GENOME = { ready: () => ready, nodes: () => N.length, leaves: () => leavesAll.length, select: (id) => { const n = byId.get(id); if (n) { select(n.i); open(n); } return !!n; },
    view: () => ({ s, tx, ty, sel: sel == null ? null : N[sel].id }), tapAt: (x, y) => tapAt(x, y), detail: () => detailP };
}
