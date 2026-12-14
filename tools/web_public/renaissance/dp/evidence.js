// Evidence Explorer (dp-research 2026-12-14, docs/DATAPORT.md). Every claim the research makes (STRATEGY.md numbers, the don't-redo
// list, write-ups, decisions, findings) from dp/data/evidence.json (tools/dp/evidence_build.py): its source file + line + excerpt, the
// recomputation where one is possible, the records that agree or disagree, and its provenance (git commit + date) with revisions.
// The field: one dot per claim (x = the date git first shows it, lane = kind, colour = evidence state), a fine line to its source file
// and a rose line to each conflicting record. Static drawing; it redraws only when you tap or filter.
import { mountShell, load, esc, fmt, usd, icon, h, sourceLine } from './dpshell.js?v=1';

const { main } = mountShell({ id: 'evidence' });
const EV = {
  verified: { c: '#d8f8ff', w: 'Verified' }, supported: { c: '#8dd7ea', w: 'Supported' }, single: { c: '#7d8896', w: 'Single source' },
  conflicting: { c: '#e07a6f', w: 'Conflicting' }, insufficient: { c: '#e0b45a', w: 'Insufficient data' },
};
const KINDS = [['performance', 'Performance'], ['finding', 'Findings'], ['rejection', 'Rejections'], ['decision', 'Decisions'], ['write-up', 'Write-ups']];
const HUBS = [   // the files claims come from or are checked against
  ['STRATEGY.md', 'STRATEGY.md', (f) => f === 'STRATEGY.md'],
  ['backtest', 'backtest file', (f) => /backtest_live\.json/.test(f)],
  ['tested', "don't-redo list", (f) => /TESTED_AND_REJECTED/.test(f)],
  ['writeups', 'write-ups', (f) => /research\/writeups\//.test(f)],
  ['runs', 'stored runs', (f) => /research\/runs|^run:|genome/.test(f)],
  ['decisions', 'decisions', (f) => /decisions\.json/.test(f)],
  ['aegis', 'AEGIS findings', (f) => /aegis/.test(f)],
  ['ledger', 'findings ledger', (f) => /LEDGER\.md/.test(f)],
];
const hubOf = (f) => (HUBS.find((x) => x[2](f || '')) || [null])[0];
const refHub = (x) => (x.kind === 'write-up' ? 'writeups' : x.kind === 'run' || x.kind === 'runs' || x.kind === 'genome' ? 'runs' : x.kind === 'recomputation' ? 'backtest'
  : x.kind === 'commit' ? 'ledger' : hubOf(x.ref));
const wuHref = (s) => `../../#/writeup/${encodeURIComponent(s)}`;

let ready = false;
const doc = await load('evidence');
if (!doc || !Array.isArray(doc.claims) || !doc.claims.length) {
  main.append(h('div', { class: 'dp-empty' }, 'The Evidence Explorer file (dp/data/evidence.json) is missing or empty. It is written by <code>tools/dp/evidence_build.py</code> from STRATEGY.md, docs/TESTED_AND_REJECTED.md, the write-ups, decisions and findings; nothing is shown until it exists.'));
  window.DP_EVIDENCE = { ready: () => true, empty: true };
} else {
  build();
}

function build() {
  const C = doc.claims;
  const byId = new Map(C.map((c) => [c.id, c]));
  const dateOf = (c) => c.prov?.date || c.date || '';
  const q = new URLSearchParams(location.search);
  const f = { kind: new Set(KINDS.map((k) => k[0])), ev: new Set(Object.keys(EV)), q: q.get('q') || '', genome: q.get('genome') || '', hub: null };
  const cnt = doc.counts || {};
  main.insertAdjacentHTML('beforeend', `
    <div class="rg-strip" role="list">
      <div class="rg-stat" role="listitem"><b>${fmt(C.length)}</b><span>claims traced</span></div>
      <div class="rg-stat" role="listitem"><b>${fmt(cnt.by_ev?.verified)}</b><span>verified by recompute</span></div>
      <div class="rg-stat" role="listitem"><b>${fmt(cnt.by_ev?.conflicting)}</b><span>with a conflict</span></div>
      <div class="rg-stat" role="listitem"><b>${fmt(cnt.by_ev?.single)}</b><span>single source</span></div>
    </div>
    <div class="rg-chips" role="group" aria-label="Evidence state">${Object.entries(EV).map(([k, e]) => `<button type="button" class="dp-chip" data-ev="${k}" aria-pressed="true"><i style="background:${e.c}"></i>${e.w} <small>${fmt(cnt.by_ev?.[k] || 0)}</small></button>`).join('')}</div>
    <div class="ev-layout">
      <section class="ev-stage" id="evstage" aria-label="Evidence field: claims by date and kind, linked to their source files">
        <canvas id="evc" role="img" aria-label="One dot per claim; fine lines run to the source file, rose lines to conflicting records. Tap a dot or a file."></canvas>
        <div class="rg-sel" id="evsel"></div>
      </section>
      <p class="rg-hint">x = the date git first shows the claim · lane = kind · colour = evidence state. Tap a dot to open it, a file to filter by it.</p>
      <section class="dp-panel ev-listp">
        <div class="mx-chips" role="group" aria-label="Kind">${KINDS.map(([k, w]) => `<button type="button" class="dp-chip" data-kind="${k}" aria-pressed="true">${w} <small>${fmt(cnt.by_kind?.[k] || 0)}</small></button>`).join('')}</div>
        <div class="rg-search"><label>${icon('search')}<input type="search" id="evq" placeholder="Search claims, files, numbers…" autocomplete="off" aria-label="Search claims" value="${esc(f.q)}"></label></div>
        <div id="evfil" class="ev-fil"></div>
        <ul class="ev-cards" id="evlist"></ul>
        <button type="button" class="dp-btn rg-more" id="evmore" hidden>Show more</button>
      </section>
    </div>
    <p class="mx-caution">${esc(doc.note || '')}</p>
    ${sourceLine(doc.src, doc.asof)}`);
  const sheet = h('aside', { class: 'dp-sheet rg-sheet', role: 'dialog', 'aria-modal': 'false', 'aria-label': 'Claim', tabindex: '-1' });
  document.body.append(sheet);
  const $ = (id) => document.getElementById(id);
  const stage = $('evstage'), canvas = $('evc'), ctx = canvas.getContext('2d');

  // ---------------------------------------------------------------------------------------------- filtering
  const hay = new Map(C.map((c) => [c.id, [c.text, c.src?.file, c.src?.excerpt, c.verdict, c.kind, (c.tags || []).join(' '), c.wu, c.prov?.commit].join(' ').toLowerCase()]));
  const inGenome = (c, g) => c.genome === g || (c.sup || []).concat(c.con || []).some((x) => x.genome === g || x.run === g || x.ref === g);
  function shown(c) {
    if (!f.kind.has(c.kind) || !f.ev.has(c.ev)) return false;
    if (f.genome && !inGenome(c, f.genome)) return false;
    if (f.hub && hubOf(c.src?.file) !== f.hub && !(c.con || []).some((x) => refHub(x) === f.hub)) return false;
    if (f.q) { const w = f.q.toLowerCase().split(/\s+/).filter(Boolean); const s = hay.get(c.id); if (!w.every((x) => s.includes(x))) return false; }
    return true;
  }

  // ---------------------------------------------------------------------------------------------- the field (stable positions)
  let W = 300, H = 300, dpr = 1, sel = null, pos = new Map(), hubs = [];
  const dates = C.map(dateOf).filter(Boolean).sort();
  const d0 = Date.parse(dates[0]), d1 = Date.parse(dates[dates.length - 1]);
  function layout() {
    W = stage.clientWidth;
    const wide = W >= 700;
    const laneH = wide ? 46 : 50, top = 26, left = wide ? 96 : 10, right = 12, lab = wide ? 0 : 12;
    const lanesB = top + laneH * KINDS.length;
    H = lanesB + (wide ? 92 : 104);
    pos = new Map();
    KINDS.forEach(([k], li) => {
      const cy = top + lab + (laneH - lab) * 0.5 + laneH * li, half = (laneH - lab) / 2 - 3, placed = [];
      const list = C.filter((c) => c.kind === k).sort((a, b) => (dateOf(a) < dateOf(b) ? -1 : dateOf(a) > dateOf(b) ? 1 : a.id < b.id ? -1 : 1));
      for (const c of list) {
        const t = dateOf(c) ? (Date.parse(dateOf(c)) - d0) / Math.max(1, d1 - d0) : 0;
        const x0 = left + (W - left - right) * t;
        let y = cy, x = x0, k2 = 0;   // a small beeswarm: step outward until the dot is free, then drift right
        for (;;) {
          const off = k2 === 0 ? 0 : (k2 % 2 ? 1 : -1) * Math.ceil(k2 / 2) * 5.2;
          if (Math.abs(off) > half) { x += 4.6; k2 = 0; continue; }
          y = cy + off;
          if (!placed.some((p) => (p[0] - x) ** 2 + (p[1] - y) ** 2 < 4.6 * 4.6)) break;
          k2++;
        }
        placed.push([x, y]);
        pos.set(c.id, { x: Math.min(W - 4, x), y });
      }
    });
    const hy = lanesB + 42, sp = (W - 16) / HUBS.length;
    hubs = HUBS.map(([id, label], i) => ({ id, label, x: 8 + sp * (i + 0.5), y: hy, sp, low: i % 2 }));
    return { laneH, top, left, lanesB, wide, lab };
  }
  function resize() {
    dpr = Math.min(2, window.devicePixelRatio || 1);
    const L = layout();
    canvas.width = Math.round(W * dpr); canvas.height = Math.round(H * dpr);
    canvas.style.height = H + 'px'; stage.style.height = H + 'px';
    draw(L);
  }
  let Lc = null;
  function draw(L = Lc) {
    Lc = L;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, W, H);
    ctx.font = '10px system-ui, sans-serif';
    // lanes + month ticks
    KINDS.forEach(([k, w], li) => {
      const y = L.top + L.laneH * li;
      ctx.strokeStyle = 'rgba(32,39,48,.9)'; ctx.lineWidth = 1;
      ctx.beginPath(); ctx.moveTo(L.wide ? L.left - 6 : 0, y + L.laneH); ctx.lineTo(W, y + L.laneH); ctx.stroke();
      ctx.fillStyle = '#5d6773'; ctx.textAlign = 'left';
      ctx.fillText(w.toUpperCase(), L.wide ? 8 : 10, y + (L.wide ? L.laneH / 2 + 3 : 11));
    });
    const m0 = new Date(d0); m0.setUTCDate(1);
    for (let m = new Date(Date.UTC(m0.getUTCFullYear(), m0.getUTCMonth() + 1, 1)); m.getTime() <= d1; m.setUTCMonth(m.getUTCMonth() + 1)) {
      const x = L.left + (W - L.left - 12) * (m.getTime() - d0) / Math.max(1, d1 - d0);
      ctx.strokeStyle = 'rgba(42,51,62,.7)'; ctx.setLineDash([2, 3]); ctx.beginPath(); ctx.moveTo(x, L.top - 6); ctx.lineTo(x, L.lanesB); ctx.stroke(); ctx.setLineDash([]);
      ctx.fillStyle = '#5d6773'; ctx.textAlign = 'center'; ctx.fillText(m.toISOString().slice(0, 7), x, 14);
    }
    const hubBy = new Map(hubs.map((x) => [x.id, x]));
    const vis = C.filter(shown), visSet = new Set(vis.map((c) => c.id));
    const curve = (a, b) => { const my = (a.y + b.y) / 2; ctx.moveTo(a.x, a.y); ctx.bezierCurveTo(a.x, my + 20, b.x, my - 10, b.x, b.y - 6); };
    // source strands (one per visible claim), batched
    ctx.globalCompositeOperation = 'lighter';
    ctx.strokeStyle = sel ? 'rgba(141,215,234,.025)' : 'rgba(141,215,234,.06)'; ctx.lineWidth = 0.7; ctx.beginPath();
    for (const c of vis) { const p = pos.get(c.id), hb = hubBy.get(hubOf(c.src?.file)); if (p && hb) curve(p, hb); }
    ctx.stroke();
    // conflict strands
    ctx.strokeStyle = sel ? 'rgba(224,122,111,.12)' : 'rgba(224,122,111,.3)'; ctx.lineWidth = 0.9; ctx.beginPath();
    for (const c of vis) {
      if (!c.con) continue; const p = pos.get(c.id);
      for (const x of c.con) {
        if (x.claim && pos.has(x.claim)) { const q2 = pos.get(x.claim); ctx.moveTo(p.x, p.y); ctx.quadraticCurveTo((p.x + q2.x) / 2, Math.min(p.y, q2.y) - 30, q2.x, q2.y); continue; }
        const hb = hubBy.get(refHub(x)); if (hb) curve(p, hb);
      }
    }
    ctx.stroke();
    // the selected claim: its source, support and conflicts, bright
    if (sel && pos.has(sel)) {
      const c = byId.get(sel), p = pos.get(sel);
      const line = (col, w, to) => { ctx.strokeStyle = col; ctx.lineWidth = w; ctx.beginPath(); to(); ctx.stroke(); };
      const hb = hubBy.get(hubOf(c.src?.file));
      if (hb) line('rgba(216,248,255,.8)', 1.2, () => curve(p, hb));
      for (const x of c.sup || []) { const t = hubBy.get(refHub(x)); if (t && t !== hb) line('rgba(141,215,234,.5)', 1, () => curve(p, t)); }
      for (const x of c.con || []) {
        if (x.claim && pos.has(x.claim)) { const q2 = pos.get(x.claim); line('rgba(224,122,111,.9)', 1.3, () => { ctx.moveTo(p.x, p.y); ctx.quadraticCurveTo((p.x + q2.x) / 2, Math.min(p.y, q2.y) - 30, q2.x, q2.y); }); continue; }
        const t = hubBy.get(refHub(x)); if (t) line('rgba(224,122,111,.9)', 1.3, () => curve(p, t));
      }
    }
    ctx.globalCompositeOperation = 'source-over';
    // dots
    for (const c of C) {
      const p = pos.get(c.id); if (!p) continue;
      const on = visSet.has(c.id);
      ctx.globalAlpha = on ? (sel && sel !== c.id ? 0.55 : 1) : 0.12;
      ctx.fillStyle = EV[c.ev]?.c || '#8dd7ea';
      ctx.beginPath(); ctx.arc(p.x, p.y, c.id === sel ? 3.6 : 2.2, 0, Math.PI * 2); ctx.fill();
    }
    ctx.globalAlpha = 1;
    if (sel && pos.has(sel)) { const p = pos.get(sel); ctx.strokeStyle = 'rgba(216,248,255,.6)'; ctx.lineWidth = 1; ctx.beginPath(); ctx.arc(p.x, p.y, 8, 0, Math.PI * 2); ctx.stroke(); }
    // hubs
    for (const hb of hubs) {
      const n = C.filter((c) => hubOf(c.src?.file) === hb.id).length;
      const r = 3 + Math.min(7, Math.sqrt(n) * 0.55), act = f.hub === hb.id;
      ctx.fillStyle = act ? '#d8f8ff' : 'rgba(141,215,234,.18)'; ctx.strokeStyle = 'rgba(216,248,255,.85)'; ctx.lineWidth = 1;
      ctx.beginPath(); ctx.arc(hb.x, hb.y, r, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
      ctx.fillStyle = act ? '#d8f8ff' : '#8a95a3'; ctx.textAlign = 'center'; ctx.font = '9.5px system-ui, sans-serif';
      const ly = hb.y + r + 12 + (L.wide ? 0 : hb.low * 22);
      const words = hb.label.split(' '); const l1 = words.length > 1 && !L.wide ? words.slice(0, Math.ceil(words.length / 2)).join(' ') : hb.label;
      const l2 = l1 !== hb.label ? words.slice(Math.ceil(words.length / 2)).join(' ') : '';
      const tw = Math.max(ctx.measureText(l1).width, l2 ? ctx.measureText(l2).width : 0) / 2 + 3;
      const lx = Math.max(tw, Math.min(W - tw, hb.x));     // keep the label inside the field
      ctx.fillText(l1, lx, ly);
      if (l2) ctx.fillText(l2, lx, ly + 11);
      ctx.fillStyle = '#5d6773'; ctx.fillText(n ? fmt(n) : '', hb.x, hb.y - r - 4);
    }
    $('evsel').textContent = sel ? (byId.get(sel)?.text || '') : '';
  }
  function tapAt(mx, my) {
    let best = null, bd = 1e9;
    for (const c of C) { if (!shown(c)) continue; const p = pos.get(c.id); const d = (p.x - mx) ** 2 + (p.y - my) ** 2; if (d < bd) { bd = d; best = c; } }
    const hub = hubs.find((hb) => Math.abs(hb.x - mx) < hb.sp / 2 && my > hb.y - 22);
    if (hub && (!best || bd > 64)) { f.hub = f.hub === hub.id ? null : hub.id; sel = null; refresh(); return; }
    if (best && bd < 18 * 18) openClaim(best.id); else { sel = null; draw(); }
  }
  canvas.addEventListener('click', (e) => { const r = canvas.getBoundingClientRect(); tapAt(e.clientX - r.left, e.clientY - r.top); });

  // ---------------------------------------------------------------------------------------------- the list
  let lim = 30;
  function card(c) {
    const e = EV[c.ev] || EV.single;
    return `<li><button type="button" data-claim="${esc(c.id)}"><span class="hd"><span class="k">${esc(c.kind)}</span><span class="dp-badge" style="color:${e.c};border-color:${e.c}55">${esc(e.w)}</span><span class="d">${esc(dateOf(c))}</span></span>
      <span class="tx">${esc(c.text)}</span><span class="ft">${esc(c.src?.file || '')}${c.src?.line ? ':' + c.src.line : ''} · ${esc(c.verdict || '')}</span></button></li>`;
  }
  function refresh() {
    const list = C.filter(shown).sort((a, b) => (dateOf(b) > dateOf(a) ? 1 : dateOf(b) < dateOf(a) ? -1 : 0));
    $('evlist').innerHTML = list.slice(0, lim).map(card).join('') || '<li><div class="dp-empty">No claim matches these filters.</div></li>';
    $('evmore').hidden = list.length <= lim;
    $('evmore').textContent = `Show more (${fmt(list.length - lim)} left)`;
    const chips = [];
    if (f.genome) chips.push(`<button type="button" class="dp-chip" data-clear="genome" aria-pressed="true">Genome node ${esc(f.genome)} ${icon('close')}</button>`);
    if (f.hub) chips.push(`<button type="button" class="dp-chip" data-clear="hub" aria-pressed="true">File: ${esc(HUBS.find((x) => x[0] === f.hub)?.[1])} ${icon('close')}</button>`);
    $('evfil').innerHTML = `<span class="n">${fmt(list.length)} of ${fmt(C.length)} claims</span>${chips.join('')}`;
    draw();
  }
  $('evmore').onclick = () => { lim += 30; refresh(); };
  $('evq').addEventListener('input', (e) => { f.q = e.target.value.trim(); lim = 30; refresh(); });
  main.addEventListener('click', (e) => {
    const k = e.target.closest('[data-kind]'), v = e.target.closest('[data-ev]'), cl = e.target.closest('[data-clear]'), c = e.target.closest('[data-claim]');
    if (k) { const s = f.kind; s.has(k.dataset.kind) ? s.delete(k.dataset.kind) : s.add(k.dataset.kind); k.setAttribute('aria-pressed', String(s.has(k.dataset.kind))); lim = 30; refresh(); }
    else if (v) { const s = f.ev; s.has(v.dataset.ev) ? s.delete(v.dataset.ev) : s.add(v.dataset.ev); v.setAttribute('aria-pressed', String(s.has(v.dataset.ev))); lim = 30; refresh(); }
    else if (cl) { f[cl.dataset.clear] = cl.dataset.clear === 'genome' ? '' : null; refresh(); }
    else if (c && !sheet.contains(c)) openClaim(c.dataset.claim);
  });

  // ---------------------------------------------------------------------------------------------- the claim sheet
  const top = (kicker, title, badge) => `<div class="rg-sheet-top"><div class="tt"><div class="dp-kicker">${esc(kicker)}</div><h3>${esc(title)}</h3>${badge || ''}</div>
      <button type="button" class="rg-close" aria-label="Close">${icon('close')}</button></div>`;
  const sec = (title, body) => (body ? `<div class="rg-sec"><h4>${esc(title)}</h4>${body}</div>` : '');
  const num = (v, metric) => (v == null ? '—' : metric === 'net' ? usd(v) : fmt(v, Math.abs(v) >= 100 || Number.isInteger(v) ? 0 : 2));
  function recList(xs, cls) {
    if (!xs || !xs.length) return '';
    return `<ul class="rg-list ev-recs ${cls}">${xs.map((x) => {
      const links = [];
      if (x.wu) links.push(`<a href="${wuHref(x.wu)}">open write-up</a>`);
      if (x.run) links.push(`<a href="genome.html?id=${encodeURIComponent(x.run)}">run in Genome</a>`);
      if (x.genome) links.push(`<a href="genome.html?id=${encodeURIComponent(x.genome)}">in Genome</a>`);
      if (x.claim && byId.has(x.claim)) links.push(`<button type="button" data-claim="${esc(x.claim)}">open that claim</button>`);
      if (Array.isArray(x.runs)) links.push(...x.runs.slice(0, 4).map((r) => `<a href="genome.html?id=${encodeURIComponent(r)}">${esc(r)}</a>`));
      return `<li><div class="rr"><span class="kk">${esc(x.kind)}</span><span class="lb">${esc(x.label)}</span>${links.length ? `<span class="lk">${links.join('')}</span>` : ''}${!links.length && x.ref ? `<span class="rg-path">${esc(x.ref)}</span>` : ''}</div></li>`;
    }).join('')}</ul>`;
  }
  function openClaim(id) {
    const c = byId.get(id); if (!c) return;
    sel = id; draw();
    const u = new URL(location.href); u.searchParams.set('id', id); try { history.replaceState(null, '', u); } catch (e) { /* file:// */ }
    const e = EV[c.ev] || EV.single;
    const k = c.calc;
    const calc = k ? `<table class="rg-kv"><tbody>
        <tr><td>Formula</td><td class="l">${esc(k.formula)}</td></tr><tr><td>Period</td><td>${esc(k.period)} (${esc(k.from)} to ${esc(k.to)})</td></tr>
        <tr><td>Trades used (n)</td><td>${fmt(k.n)}</td></tr><tr><td>Claimed (document)</td><td>${num(k.claimed, c.metric)}</td></tr>
        <tr><td>Recorded (file)</td><td>${num(k.recorded, c.metric)}</td></tr><tr><td>Recomputed here</td><td>${num(k.recomputed, c.metric)}</td></tr></tbody></table>
        <p class="rg-path" style="margin-top:4px">${esc(k.file)}</p>` : '';
    const src = c.src || {};
    const rev = c.rev || doc.revisions?.[src.file];
    const revs = rev ? `<p class="dp-src" style="margin:0 0 4px">${fmt(rev.count)} commits touch ${c.rev ? 'this write-up' : esc(src.file)} in the history we have; the latest:</p><ul class="rg-list">${(rev.last || []).map((r) => `<li><div class="rr"><span class="kk">${esc(r.d)} · ${esc(r.h)}</span><span class="lb">${esc(r.s)}</span></div></li>`).join('')}</ul>` : '';
    sheet.innerHTML = top(`${c.kind} · ${c.verdict || ''}`, c.text, `<span class="dp-badge" style="color:${e.c};border-color:${e.c}55">${esc(e.w)}</span>`)
      + `<p class="ev-why">${esc(doc.ev_words?.[c.ev] || '')}</p>`
      + (c.note ? `<p class="mx-caution" style="margin:8px 0 0">${esc(c.note)}</p>` : '')
      + sec('Source', `<div class="rg-path">${esc(src.file || '')}${src.line ? ' · line ' + src.line : ''}</div>${src.excerpt ? `<blockquote class="ev-q">${esc(src.excerpt)}</blockquote>` : ''}${c.wu ? `<div class="rg-links" style="margin-top:6px"><a class="dp-btn" href="${wuHref(c.wu)}">Open the write-up</a></div>` : ''}`)
      + sec('Calculation', calc)
      + (c.usd != null ? sec('Money in the record', `<p>${esc(usd(c.usd))}</p>`) : '')
      + sec(`Supporting records (${(c.sup || []).length})`, recList(c.sup, 'sup') || '<p class="dp-muted">None besides its own source.</p>')
      + sec(`Conflicting records (${(c.con || []).length})`, recList(c.con, 'con') || '<p class="dp-muted">None found.</p>')
      + sec('Provenance', `<table class="rg-kv"><tbody><tr><td>Commit</td><td>${esc(c.prov?.commit || '—')}</td></tr><tr><td>Date</td><td>${esc(c.prov?.date || '—')}</td></tr>
          <tr><td>Traced by</td><td>${c.prov?.file_level ? "the file's own history (no exact line)" : 'git blame of the source line'}</td></tr></tbody></table>
          <p class="dp-src">The history is shallow, so a date can be the oldest commit we have rather than the day the claim was first written.</p>`)
      + sec('Revisions', revs)
      + `<div class="rg-sec rg-links">${c.genome ? `<a class="dp-btn" href="genome.html?id=${encodeURIComponent(c.genome)}">In the Research Genome</a>` : ''}</div>`
      + `<p class="dp-src">${esc(doc.note || '')}</p>`;
    sheet.classList.add('open'); sheet.scrollTop = 0;
    sheet.querySelector('.rg-close').onclick = closeSheet;
  }
  function closeSheet() { sheet.classList.remove('open'); sel = null; draw(); const u = new URL(location.href); u.searchParams.delete('id'); try { history.replaceState(null, '', u); } catch (e) { /* */ } }
  sheet.addEventListener('click', (e) => { const b = e.target.closest('button[data-claim]'); if (b) openClaim(b.dataset.claim); });
  addEventListener('keydown', (e) => { if (e.key === 'Escape') closeSheet(); });

  let lastW = 0;
  new ResizeObserver(() => { const w = stage.clientWidth; if (Math.abs(w - lastW) > 2) { lastW = w; resize(); } }).observe(stage);
  resize(); refresh();
  if (q.get('id') && byId.has(q.get('id'))) openClaim(q.get('id'));
  ready = true;
  window.DP_EVIDENCE = { ready: () => ready, open: (id) => { openClaim(id); return sheet.classList.contains('open'); }, shown: () => C.filter(shown).length, tapAt, pos: (id) => pos.get(id) };
}
