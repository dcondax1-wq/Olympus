// GENESIS (omega/genesis.html, 2026-12-08, BRAIN screens): the quantitative discovery lab. ES module, GET only.
// Every experiment is an object you can open: the atomic validation tests (omega/data/atomic.json) and the Research Hub's ideas
// (research/hub.json, else the same hub under clio/hub.json). Counts are counted from those files, nothing else. No file = "waiting for data".
import { boot, sheet, esc } from './kit.js';
import { loadHub, loadAtomic, hubCounts, recentOf, verdictCounts, nTotal, ageText, when, int, usd } from './cortex.js?v=1';

const PROG = { atomic: 'Atomic tests', lit: 'LIT · Zlarior', atlas: 'ATLAS', filters: 'Filters', risk: 'Risk & sizing', sessions: 'Sessions', management: 'Management', money: 'Money', ops: 'Operations', kalshi: 'Kalshi' };
const SHORT = { atomic: 'Atomic', lit: 'LIT', atlas: 'ATLAS', filters: 'Filters', risk: 'Risk', sessions: 'Sessions', management: 'Mgmt', money: 'Money', ops: 'Ops', kalshi: 'Kalshi' };
const STATUS = { live: 'Live', validated: 'Validated', lead: 'Lead', decide: 'Your yes / no', rejected: 'Rejected', inc: 'Inconclusive' };
const CLS = { live: 'live', validated: 'live', lead: 'lead', decide: 'decide', rejected: 'rejected', inc: 'inc' };
const RANK = { live: 0, validated: 0, decide: 1, lead: 2, inc: 3, rejected: 4 };
const FUTURES = new Set(['lit', 'atlas', 'filters', 'risk', 'sessions']);
const $ = (id) => document.getElementById(id);
const NOW = () => Date.now() / 1000;

boot({ art: 'bg-genesis', nav: 'intel', motes: 'gold', back: '../omega/prometheus.html', backLabel: 'Brain', glows: [[50, 14, 170, 'v', 0], [50, 74, 160, 'g', 2]] });

let hub = null, atomic = null, all = [], fStatus = 'all', fProg = 'all', shown = 40, picked = null, loaded = false;

function experiments() {
  const out = [];
  if (atomic) atomic.items.forEach((x) => {
    const v = x.verdict, st = v === 'VALIDATED' ? 'validated' : v === 'REJECTED' ? 'rejected' : 'inc';
    out.push({ key: 'a:' + x.id, kind: 'atomic', id: x.id, title: x.component || x.id, prog: 'atomic', status: st, date: atomic.built.slice(0, 10), t: atomic.t, x });
  });
  if (hub) hub.items.forEach((x, i) => {
    const prog = PROG[x.family] ? x.family : 'management', st = ['live', 'lead', 'decide', 'rejected'].includes(x.status) ? x.status : 'lead';
    out.push({ key: 'h:' + (x.id || i), kind: 'hub', id: x.id, title: x.title, prog, status: st, date: x.date, t: x.date ? when(x.date) : null, x });
  });
  return out;
}
const isNew = (e) => e.t != null && NOW() - e.t <= 14 * 86400 && e.t <= NOW() + 86400;
const match = (e) => (fProg === 'all' || e.prog === fProg) && (fStatus === 'all' || (fStatus === 'atomic' ? e.kind === 'atomic' : fStatus === 'live' ? (e.status === 'live' || e.status === 'validated') : e.status === fStatus));

// ------------------------------------------------------------------------------------------------ the discovery map (SVG, radial by program)
const CX = 200, CY = 200, NS = 'http://www.w3.org/2000/svg';
let nodes = [];
function layoutMap() {
  const progs = Object.keys(PROG).filter((p) => all.some((e) => e.prog === p));
  const weight = (p) => Math.max(7, all.filter((e) => e.prog === p).length);
  const total = progs.reduce((s, p) => s + weight(p), 0), gap = 0.06;
  let a = -Math.PI / 2;
  nodes = []; const sectors = [];
  progs.forEach((p) => {
    const span = (Math.PI * 2) * weight(p) / total, a0 = a + gap / 2, a1 = a + span - gap / 2; a += span;
    sectors.push({ p, a0, a1, mid: (a0 + a1) / 2 });
    const list = all.filter((e) => e.prog === p).sort((x, y) => RANK[x.status] - RANK[y.status] || String(y.date).localeCompare(String(x.date)));
    let k = 0;
    for (let j = 0; k < list.length && j < 12; j++) {
      const r = 72 + j * 11.5, cap = Math.max(1, Math.floor((a1 - a0) * r / 10.5)), n = Math.min(cap, list.length - k);
      for (let i = 0; i < n; i++, k++) {
        const ang = a0 + (a1 - a0) * (n < cap ? (i + 0.5 + (cap - n) / 2) / cap : (i + 0.5) / cap);
        nodes.push({ e: list[k], x: CX + Math.cos(ang) * r, y: CY + Math.sin(ang) * r });
      }
    }
  });
  return sectors;
}
function drawMap() {
  const svg = $('map'), sectors = layoutMap();
  const el = (tag, at, txt) => { const e = document.createElementNS(NS, tag); for (const k in at) e.setAttribute(k, at[k]); if (txt != null) e.textContent = txt; return e; };
  svg.setAttribute('viewBox', '-52 -8 504 416');
  svg.innerHTML = '<defs><radialGradient id="gxCore"><stop offset="0" stop-color="#FFE39A" stop-opacity=".95"/><stop offset=".35" stop-color="#C29BFF" stop-opacity=".55"/><stop offset="1" stop-color="#9D59EE" stop-opacity="0"/></radialGradient></defs>';
  const g = el('g', {}); svg.appendChild(g);
  [72, 118, 164].forEach((r) => g.appendChild(el('circle', { cx: CX, cy: CY, r, fill: 'none', stroke: 'rgba(241,193,75,.10)', 'stroke-width': 1 })));
  sectors.forEach((s) => {
    const x0 = CX + Math.cos(s.mid) * 44, y0 = CY + Math.sin(s.mid) * 44, x1 = CX + Math.cos(s.mid) * 66, y1 = CY + Math.sin(s.mid) * 66;
    g.appendChild(el('line', { x1: x0, y1: y0, x2: x1, y2: y1, stroke: 'rgba(194,155,255,.35)', 'stroke-width': 1 }));
    const arcR = 172, p0 = [CX + Math.cos(s.a0) * arcR, CY + Math.sin(s.a0) * arcR], p1 = [CX + Math.cos(s.a1) * arcR, CY + Math.sin(s.a1) * arcR];
    g.appendChild(el('path', { d: `M${p0[0].toFixed(1)} ${p0[1].toFixed(1)} A${arcR} ${arcR} 0 ${s.a1 - s.a0 > Math.PI ? 1 : 0} 1 ${p1[0].toFixed(1)} ${p1[1].toFixed(1)}`, fill: 'none', stroke: s.p === fProg ? 'rgba(255,227,154,.9)' : 'rgba(241,193,75,.35)', 'stroke-width': s.p === fProg ? 2.4 : 1.4 }));
    const lr = 188, lx = CX + Math.cos(s.mid) * lr, ly = CY + Math.sin(s.mid) * lr + 3.5, c = Math.cos(s.mid);
    const n = all.filter((e) => e.prog === s.p).length;
    const t = el('text', { x: lx.toFixed(1), y: ly.toFixed(1), 'text-anchor': Math.abs(c) < 0.3 ? 'middle' : c > 0 ? 'start' : 'end', class: 'gx-lab' + (s.p === fProg ? ' on' : ''), 'data-prog': s.p }, SHORT[s.p] + ' ' + n);
    g.appendChild(t);
  });
  g.appendChild(el('circle', { cx: CX, cy: CY, r: 46, fill: 'url(#gxCore)', class: 'gx-core' }));
  g.appendChild(el('text', { x: CX, y: CY + 2, 'text-anchor': 'middle', class: 'gx-cn' }, loaded ? int(all.length) : '…'));
  g.appendChild(el('text', { x: CX, y: CY + 16, 'text-anchor': 'middle', class: 'gx-cs' }, 'experiments'));
  const dots = el('g', { class: 'gx-dots' }); g.appendChild(dots);
  nodes.forEach((n, i) => {
    const on = match(n.e), sel = picked === n.e.key;
    dots.appendChild(el('circle', { cx: n.x.toFixed(1), cy: n.y.toFixed(1), r: sel ? 6.5 : 3.7, class: 'gx-n ' + CLS[n.e.status] + (on ? '' : ' off') + (isNew(n.e) ? ' new' : '') + (sel ? ' sel' : ''), 'data-i': i }));
  });
}
function mapTap(ev) {
  const svg = $('map'), lab = ev.target.closest && ev.target.closest('.gx-lab');
  if (lab) { fProg = fProg === lab.dataset.prog ? 'all' : lab.dataset.prog; shown = 40; renderAll(); return; }
  const pt = svg.createSVGPoint(); pt.x = ev.clientX; pt.y = ev.clientY;
  const m = svg.getScreenCTM(); if (!m) return;
  const p = pt.matrixTransform(m.inverse()), scale = m.a || 1;
  let best = null, bd = 24 / scale;
  nodes.forEach((n) => { if (!match(n.e)) return; const d = Math.hypot(n.x - p.x, n.y - p.y); if (d < bd) { bd = d; best = n; } });
  if (!best) { // the program under the tap, by its angle
    const ang = Math.atan2(p.y - CY, p.x - CX), r = Math.hypot(p.x - CX, p.y - CY);
    if (r < 50) { fProg = 'all'; picked = null; shown = 40; renderAll(); }
    return;
  }
  picked = best.e.key; drawMap(); showPick(best.e);
}
function showPick(e) {
  const box = $('pick');
  box.hidden = false;
  box.innerHTML = `<button class="gx-pick-in" aria-label="Open ${esc(e.title)}"><span class="o-badge ${badge(e.status)}">${esc(STATUS[e.status])}</span><b>${esc(e.title)}</b><small>${esc(PROG[e.prog])}${e.date ? ' · ' + esc(e.date) : ''} · tap to open</small></button><button class="gx-pick-x" aria-label="Close">×</button>`;
  box.querySelector('.gx-pick-in').onclick = () => open(e);
  box.querySelector('.gx-pick-x').onclick = () => { box.hidden = true; picked = null; drawMap(); };
}
const badge = (st) => (st === 'live' || st === 'validated' ? 'mint' : st === 'decide' ? 'gold' : st === 'rejected' ? 'red' : st === 'inc' ? 'est' : '');

// ------------------------------------------------------------------------------------------------ the list / table / chips
function chips() {
  const cnt = (f) => all.filter((e) => (fProg === 'all' || e.prog === fProg) && (f === 'all' || (f === 'atomic' ? e.kind === 'atomic' : f === 'live' ? (e.status === 'live' || e.status === 'validated') : e.status === f))).length;
  const S = [['all', 'All'], ['atomic', 'Atomic tests'], ['live', 'Live / validated'], ['lead', 'Leads'], ['decide', 'Your yes / no'], ['inc', 'Inconclusive'], ['rejected', 'Rejected']];
  $('chips').innerHTML = S.map((s) => `<button class="gx-chip" data-f="${s[0]}" aria-pressed="${fStatus === s[0]}">${esc(s[1])} <i>${loaded ? cnt(s[0]) : ''}</i></button>`).join('');
  const pill = $('progPill');
  pill.hidden = fProg === 'all';
  pill.innerHTML = fProg === 'all' ? '' : `<button class="gx-chip" data-p="all" aria-pressed="true">Program: ${esc(PROG[fProg])} <i>×</i></button>`;
}
function renderList() {
  const rows = all.filter(match).sort((x, y) => String(y.date).localeCompare(String(x.date)) || RANK[x.status] - RANK[y.status]);
  const vis = rows.slice(0, shown);
  $('listNote').textContent = loaded ? rows.length + ' shown of ' + all.length : '';
  $('list').innerHTML = vis.length ? vis.map((e) => `<div class="o-row" role="button" tabindex="0" data-k="${esc(e.key)}"><i class="gx-k ${CLS[e.status]}"></i>
      <div class="t"><div>${esc(e.title)}</div><small>${esc(PROG[e.prog])}${e.date ? ' · ' + esc(e.date) : ''}${e.kind === 'hub' && e.x.usd != null ? ' · ' + esc(usd(e.x.usd)) + '/mo quoted' : ''}</small></div>
      <span class="o-badge ${badge(e.status)}">${esc(STATUS[e.status])}</span></div>`).join('')
    : `<div class="o-row"><div class="t"><div>${loaded ? 'Nothing matches this filter' : 'Waiting for data'}</div><small>${loaded ? 'Pick another status or program' : 'reading research/hub.json and omega/data/atomic.json'}</small></div></div>`;
  $('table').querySelector('tbody').innerHTML = vis.map((e) => `<tr data-k="${esc(e.key)}" tabindex="0"><td>${esc(e.title)}<small>${esc(e.kind === 'atomic' ? 'atomic ' + e.id : e.date || '')}</small></td><td>${esc(SHORT[e.prog])}</td><td><i class="gx-k ${CLS[e.status]}"></i> ${esc(STATUS[e.status])}</td></tr>`).join('');
  $('more').hidden = rows.length <= shown;
  $('more').textContent = 'Show ' + Math.min(40, rows.length - shown) + ' more';
}
function renderCounts() {
  const hc = hubCounts(hub), vc = verdictCounts(atomic);
  $('cAll').textContent = loaded ? int(all.length) : '—';
  $('cAllI').textContent = hub ? 'hub ' + ageText(hub.t).replace(' ago', ' old') : (loaded ? 'hub: waiting' : 'waiting for data');
  $('cAtom').textContent = atomic ? int(atomic.items.length) : '—';
  $('cAtomI').textContent = atomic ? (vc.VALIDATED || 0) + ' validated · ' + (vc.REJECTED || 0) + ' rejected' : 'waiting for data';
  $('cLive').textContent = hc ? int(hc.live) : '—';
  $('cLiveI').textContent = 'verified, trading';
  $('mapNote').textContent = loaded ? recentNote() : '';
  if (atomic && atomic.rule) $('ruleNote').textContent = 'The atomic tests’ own rule: ' + atomic.rule;
}
function recentNote() { const n = all.filter(isNew).length, left = hub && hub.left ? ' · ' + hub.left + ' private left out' : ''; return n + ' dated in the last 14 days' + left + '.'; }
function renderAll() { chips(); drawMap(); renderList(); renderCounts(); }

// ------------------------------------------------------------------------------------------------ the experiment dossier
const FOLLOW = {
  live: 'Trading now. The edge check (edge.json) re-tests it on the newest bars; a live change needs new proof and the owner’s yes.',
  validated: 'Passed every check. Next: a full strategy test under the proof protocol; never live without the owner’s yes.',
  lead: 'Open lead: promising, not proven. More out-of-sample data decides; nothing changes live meanwhile.',
  decide: 'Waiting on the owner’s yes / no (it sits in the Decide list).',
  rejected: 'Closed: it did not hold up. Re-opened only with new proof (the "Tested and rejected" list stops repeats).',
  inc: 'Not settled: the checks disagree or the effect’s range crosses zero. More data before any verdict.',
};
function dataNeeded(e) {
  if (e.kind === 'atomic') {
    const P = e.x.periods || {}, N = e.x.n && typeof e.x.n === 'object' ? e.x.n : {};
    const rows = Object.keys(P).map((k) => [k, (Array.isArray(P[k]) ? P[k].join(' to ') : String(P[k])) + (N[k] != null ? ' · n ' + int(N[k]) : '')]);
    return rows.length ? '<dl class="o-kv">' + rows.map((r) => `<dt>${esc(r[0])}</dt><dd>${esc(r[1])}</dd>`).join('') + '</dl>' : '<p class="lead">Not stated in the file.</p>';
  }
  if (FUTURES.has(e.prog)) return `<p class="lead">NQ futures bars (never CFD), costs in: ${e.prog === 'lit' ? 'picked on 2026 Jan-Jun, checked on 2026 Jul onward' : 'both 2026 halves and 2021-25'}. This is the rule every ${esc(PROG[e.prog])} study must meet, not a line from this item; the write-up has its exact data.</p>`;
  return '<p class="lead">Not stated in the hub; the write-up has the study’s own data.</p>';
}
function open(e) {
  let html = `<div class="gx-sh"><p class="lead"><span class="o-badge ${badge(e.status)}">${esc(STATUS[e.status])}</span> ${esc(PROG[e.prog])}${e.date ? ' · ' + esc(e.date) : ''}</p>`;
  if (e.kind === 'atomic') {
    const x = e.x, n = nTotal(x.n);
    html += `<h3>Hypothesis</h3><p>${esc(x.question || x.component)}</p>
      <h3>Result</h3><p class="mono">${esc(x.effect || 'not stated')}</p>${n != null ? `<p class="lead">${esc(int(n))} events in all periods together.</p>` : ''}
      <h3>Data</h3>${dataNeeded(e)}
      <h3>Validation</h3><p class="lead">${esc(atomic && atomic.rule ? atomic.rule : 'The file states no rule.')}</p>
      <h3>Limitations</h3><p class="lead">${esc(x.limits || 'none stated')}</p>
      <h3>Follow-up</h3><p class="lead">${esc(FOLLOW[e.status])}</p>
      <h3>Source</h3><p class="lead">omega/data/atomic.json · test ${esc(x.id)} · built ${esc(atomic ? atomic.built.slice(0, 16).replace('T', ' ') + ' UTC' : '')}</p>`;
  } else {
    const x = e.x;
    html += `<h3>Hypothesis</h3><p>${esc(x.title)}</p>
      <h3>Result</h3><p>${esc(x.summary || 'not stated in the hub')}</p>${x.usd != null ? `<p class="lead">$ a month quoted by the study: <b>${esc(usd(x.usd))}</b> <span class="o-badge est">backtest, not money</span></p>` : ''}
      <h3>Data needed</h3>${dataNeeded(e)}
      <h3>Validation</h3><p class="lead">Status in the hub: <b>${esc(STATUS[e.status])}</b>. ${e.status === 'live' ? 'It passed the proof protocol and trades now.' : e.status === 'rejected' ? 'It was tested and did not hold.' : e.status === 'decide' ? 'The study is done; the owner decides.' : 'Not yet proven out of sample.'}</p>
      <h3>Limitations</h3><p class="lead">Past trades are not a promise. The hub keeps one line per study; the write-up holds the detail.</p>
      <h3>Follow-up</h3><p class="lead">${esc(FOLLOW[e.status])}</p>
      <h3>Source</h3><p class="lead">${esc(hub ? hub.src : 'research/hub.json')} · ${esc(x.id || '')} · hub built ${esc(hub ? hub.built : '')}</p>
      ${x.url && /^\.\.\/clio\//.test(x.url) ? `<div class="links"><a class="o-btn v" href="${esc(x.url)}">Read the write-up</a></div>` : ''}`;
  }
  sheet({ title: e.title.length > 90 ? e.title.slice(0, 88) + '…' : e.title, html: html + '</div>' });
}

// ------------------------------------------------------------------------------------------------ wiring
$('map').addEventListener('click', mapTap);
$('chips').addEventListener('click', (ev) => { const b = ev.target.closest('[data-f]'); if (b) { fStatus = b.dataset.f; shown = 40; renderAll(); } });
$('progPill').addEventListener('click', (ev) => { const b = ev.target.closest('[data-p]'); if (b) { fProg = b.dataset.p; shown = 40; renderAll(); } });
const openKey = (k) => { const e = all.find((x) => x.key === k); if (e) open(e); };
$('list').addEventListener('click', (ev) => { const r = ev.target.closest('[data-k]'); if (r) openKey(r.dataset.k); });
$('table').addEventListener('click', (ev) => { const r = ev.target.closest('[data-k]'); if (r) openKey(r.dataset.k); });
[$('list'), $('table')].forEach((el) => el.addEventListener('keydown', (ev) => { if (ev.key === 'Enter' || ev.key === ' ') { const r = ev.target.closest('[data-k]'); if (r) { ev.preventDefault(); openKey(r.dataset.k); } } }));
$('more').onclick = () => { shown += 40; renderList(); };

renderAll();
Promise.all([loadHub(), loadAtomic()]).then(([h, a]) => { hub = h; atomic = a; all = experiments(); loaded = true; renderAll(); });
