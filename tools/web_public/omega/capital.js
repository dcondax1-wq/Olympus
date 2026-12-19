// CAPITAL DISTRICT: the account towers (night-omega-trade 2026-12-08, directive §39). Read only: GET only, nothing changed.
// One glass skyscraper per REAL prop account (5: Zlarior 50K, ATLAS 25K, Zlarior 25K #2, Rapid EOD 25K, Rapid EOD 25K #2; never the unbought
// Rapid #3). Three metrics, each its own light, never merged: lit floors = progress to the pass target (eval) or to payout eligibility
// (funded); the violet edge light = drawdown room left; the crown = health (room bands). Numbers: omega/tradedata.js accounts() = the PC's
// board cards (olympus/truth.js over home.json + the PC post), NinjaTrader's own rows, the PC's account log, money/truth.json last.
import { boot, fmt, fresh, esc, sheet } from './kit.js';
import * as D from './tradedata.js';

const $ = (id) => document.getElementById(id);
boot({ nav: 'accounts' });
const now = () => Date.now() / 1000;
const S = { data: null, A: [], busy: false, at: 0 };

// ------------------------------------------------------------------------------------------------ the skyline (SVG, drawn from the data)
const GROUND = 352;
// slots left -> right (x centre); the 50K in the middle as the landmark. Each tower has its own architecture.
const SLOTS = { r1: 40, atlas: 120, z50: 200, z25: 280, r2: 360 };
const ARCH = {
  z50: { kind: 'spire', secs: [[60, 150], [48, 86], [34, 52]], cap: 46 },
  atlas: { kind: 'taper', w0: 56, w1: 36, h: 246, cap: 18 },
  z25: { kind: 'step', secs: [[50, 120], [40, 72], [28, 40]], cap: 22 },
  r1: { kind: 'blade', w: 48, h: 222, cut: 34 },
  r2: { kind: 'chamfer', w: 46, h: 196, bevel: 12 },
};
const TONE = { ok: '#77DB89', warn: '#F1984B', bad: '#F26A79', none: '#676a6d' };
const pt = (a) => a.map((p) => p[0].toFixed(1) + ',' + p[1].toFixed(1)).join(' ');

/** the tower's outline as stacked trapezoids [{x0b, x1b, x0t, x1t, yb, yt}] bottom -> top (the glass body), plus its top point */
function bodyOf(key) {
  const A = ARCH[key], cx = SLOTS[key], out = [];
  let y = GROUND;
  if (A.kind === 'spire' || A.kind === 'step') {
    for (const [w, h] of A.secs) { out.push({ x0b: cx - w / 2, x1b: cx + w / 2, x0t: cx - w / 2 + 2, x1t: cx + w / 2 - 2, yb: y, yt: y - h }); y -= h; }
  } else if (A.kind === 'taper') {
    const n = 4, hs = A.h / n;
    for (let i = 0; i < n; i++) { const wb = A.w0 + (A.w1 - A.w0) * (i / n), wt = A.w0 + (A.w1 - A.w0) * ((i + 1) / n); out.push({ x0b: cx - wb / 2, x1b: cx + wb / 2, x0t: cx - wt / 2, x1t: cx + wt / 2, yb: y, yt: y - hs }); y -= hs; }
  } else {
    out.push({ x0b: cx - A.w / 2, x1b: cx + A.w / 2, x0t: cx - A.w / 2, x1t: cx + A.w / 2, yb: y, yt: y - A.h }); y -= A.h;
  }
  return { secs: out, top: y, cx };
}
function towerSVG(key, a) {
  const A = ARCH[key], B = bodyOf(key), cx = B.cx, h = D.health(a), tone = TONE[h.k] || TONE.none;
  const bodyH = GROUND - B.top, progY = a && a.goal ? GROUND - a.goal.frac * bodyH : GROUND, roomFrac = a && a.roomFrac != null ? a.roomFrac : 0;
  const parts = [];
  // glass faces: each section a left (darker) + right (lit) face split off-centre, so the prism reads in 3D
  for (const s of B.secs) {
    const mb = s.x0b + (s.x1b - s.x0b) * 0.58, mt = s.x0t + (s.x1t - s.x0t) * 0.58;
    let L = [[s.x0b, s.yb], [mb, s.yb], [mt, s.yt], [s.x0t, s.yt]], R = [[mb, s.yb], [s.x1b, s.yb], [s.x1t, s.yt], [mt, s.yt]];
    if (A.kind === 'blade' && s === B.secs[B.secs.length - 1]) { L = [[s.x0b, s.yb], [mb, s.yb], [mt, s.yt + A.cut * 0.42], [s.x0t, s.yt + A.cut]]; R = [[mb, s.yb], [s.x1b, s.yb], [s.x1t, s.yt], [mt, s.yt + A.cut * 0.42]]; }
    if (A.kind === 'chamfer') { const bv = A.bevel; L = [[s.x0b, s.yb], [mb, s.yb], [mt, s.yt], [s.x0t + bv, s.yt], [s.x0t, s.yt + bv]]; R = [[mb, s.yb], [s.x1b, s.yb], [s.x1t, s.yt + bv], [s.x1t - bv, s.yt], [mt, s.yt]]; }
    parts.push(`<polygon points="${pt(L)}" fill="url(#gL)"/><polygon points="${pt(R)}" fill="url(#gR)"/>`);
    parts.push(`<line x1="${mb}" y1="${s.yb}" x2="${mt}" y2="${A.kind === 'blade' && s === B.secs[B.secs.length - 1] ? s.yt + A.cut * 0.42 : s.yt}" stroke="rgba(154,215,255,.38)" stroke-width=".8"/>`);
    // setback roof edge (a thin lit ledge)
    if (A.kind !== 'blade' && A.kind !== 'chamfer') parts.push(`<line x1="${s.x0t}" y1="${s.yt}" x2="${s.x1t}" y2="${s.yt}" stroke="rgba(75,175,241,.55)" stroke-width="1"/>`);
    // the window grid: every floor (4.4 units) lit gold below the progress line, dim violet glass above; the bands between floors read as slabs
    let fl = 0;
    for (let y = s.yb - 6; y > s.yt + 4; y -= 4.4, fl++) {
      const f = (y - s.yt) / (s.yb - s.yt), x0 = s.x0t + (s.x0b - s.x0t) * f, x1 = s.x1t + (s.x1b - s.x1t) * f, m = mt + (mb - mt) * f;
      const lit = y >= progY && a && a.has;
      const cols = [];
      for (let x = x0 + 3; x < x1 - 3.2; x += 3.5) { if (Math.abs(x + 0.9 - m) < 1.6) continue; cols.push(x); }
      parts.push(cols.map((x, ci) => {
        if (A.kind === 'blade' && s === B.secs[B.secs.length - 1]) { const lim = s.yt + A.cut * (1 - (x - s.x0t) / (s.x1t - s.x0t)) + 4; if (y < lim) return ''; }
        if (A.kind === 'chamfer' && y < s.yt + A.bevel + 3 && (x < s.x0t + A.bevel || x > s.x1t - A.bevel - 2)) return '';
        const right = x > m, k = (fl * 7 + ci * 13) % 9;     // decoration only: lit glass is a touch warmer on the lit face
        return `<rect x="${x.toFixed(1)}" y="${(y - 2).toFixed(1)}" width="1.9" height="2.6" class="${lit ? (right ? 'w-on r' : 'w-on') + (k === 0 ? ' d' : '') : right ? 'w-off r' : 'w-off'}"/>`;
      }).join(''));
    }
    // glass sheen on the lit face + the rim light of the silhouette
    parts.push(`<polygon points="${pt([[mb + 2, s.yb], [mb + 6, s.yb], [mt + 6, s.yt], [mt + 2, s.yt]])}" fill="rgba(255,255,255,.05)"/>`);
    parts.push(`<polyline points="${pt([[s.x0b, s.yb], [s.x0t, s.yt]])}" fill="none" stroke="rgba(171,174,177,.35)" stroke-width=".7"/><polyline points="${pt([[s.x1b, s.yb], [s.x1t, s.yt]])}" fill="none" stroke="rgba(75,175,241,.30)" stroke-width=".7"/>`);
  }
  // crown: spire / ring / beacon in the health colour
  const top = B.top;
  if (A.kind === 'spire') parts.push(`<polygon points="${pt([[cx - 6, top], [cx + 6, top], [cx, top - A.cap]])}" fill="url(#gR)"/><line x1="${cx}" y1="${top - A.cap}" x2="${cx}" y2="${top - A.cap - 10}" stroke="${tone}" stroke-width="1.2"/>`);
  if (A.kind === 'step') parts.push(`<line x1="${cx}" y1="${top}" x2="${cx}" y2="${top - A.cap}" stroke="rgba(75,175,241,.7)" stroke-width="1.2"/>`);
  if (A.kind === 'taper') parts.push(`<ellipse cx="${cx}" cy="${top - 6}" rx="${ARCH.atlas.w1 / 2 + 6}" ry="5" fill="none" stroke="${a && a.stage === 'funded' ? '#4BAFF1' : 'rgba(75,175,241,.45)'}" stroke-width="1.4" class="c-ring"/><line x1="${cx}" y1="${top}" x2="${cx}" y2="${top - A.cap}" stroke="rgba(75,175,241,.7)" stroke-width="1.2"/>`);
  const beaconY = A.kind === 'spire' ? top - A.cap - 12 : A.kind === 'taper' || A.kind === 'step' ? top - A.cap - 2 : A.kind === 'blade' ? top + 2 : top - 4;
  const beaconX = A.kind === 'blade' ? SLOTS[key] + ARCH.r1.w / 2 - 3 : cx;
  parts.push(`<circle cx="${beaconX}" cy="${beaconY}" r="9" fill="${tone}" opacity=".22" class="c-beacon-halo"/><circle cx="${beaconX}" cy="${beaconY}" r="3.4" fill="${tone}"/>`);
  // the drawdown room: a violet light along the right edge of the base section, filled from the ground up (the remaining room)
  const s0 = B.secs[0], ex = Math.max(...B.secs.map((s) => s.x1b)) + 5, stripH = Math.min(bodyH, 170), fillH = stripH * roomFrac;
  parts.push(`<line x1="${ex}" y1="${GROUND}" x2="${ex}" y2="${GROUND - stripH}" stroke="rgba(122,125,128,.22)" stroke-width="3.2" stroke-linecap="round"/>`);
  if (a && a.room != null) parts.push(`<line x1="${ex}" y1="${GROUND}" x2="${ex}" y2="${(GROUND - fillH).toFixed(1)}" stroke="url(#gRoom)" stroke-width="3.2" stroke-linecap="round" filter="url(#glow)"${a.roomSrc === 'estimate' ? ' stroke-dasharray="6 2.5"' : ''}/><circle cx="${ex}" cy="${(GROUND - fillH).toFixed(1)}" r="2.6" fill="#e7eaed" filter="url(#glow)"/>`);
  void s0;
  // the progress line marker (a thin gold tick at the level)
  if (a && a.has && a.goal) parts.push(`<line x1="${Math.min(...B.secs.map((s) => s.x0b)) - 4}" y1="${progY.toFixed(1)}" x2="${Math.min(...B.secs.map((s) => s.x0b)) - 1}" y2="${progY.toFixed(1)}" stroke="#9AD7FF" stroke-width="1.4"/>`);
  const label = !a || !a.has ? `${a ? a.name : key}: waiting for data` : `${a.name}: ${a.goal ? a.goal.label.toLowerCase() + ' ' + Math.round(a.goal.frac * 100) + '%' : ''}, room ${a.room == null ? 'not published' : (a.roomSrc === 'estimate' ? 'about ' : '') + fmt.usd(a.room) + ' of ' + fmt.usd(a.mll)}, ${D.health(a).word}`;
  return `<g class="c-tower" data-key="${key}" tabindex="0" role="button" aria-label="${esc(label)}"><rect x="${cx - 38}" y="${Math.min(top, beaconY) - 14}" width="76" height="${GROUND - Math.min(top, beaconY) + 14}" fill="transparent"/>${parts.join('')}</g>`;
}
function renderCity() {
  const A = S.A, svg = $('city');
  const byKey = Object.fromEntries(A.map((a) => [a.key, a]));
  const towers = Object.keys(SLOTS).map((k) => towerSVG(k, byKey[k] || null)).join('');
  // the far skyline (silhouettes, no data), the ground, the reflections
  let far = '';
  const fx = [8, 26, 58, 84, 100, 150, 166, 236, 250, 312, 330, 384, 396];
  fx.forEach((x, i) => { const hh = 40 + ((i * 37) % 70), w = 10 + ((i * 13) % 12); far += `<rect x="${x - w / 2}" y="${GROUND - hh}" width="${w}" height="${hh}" fill="rgba(50,53,56,.35)"/>`; });
  svg.innerHTML = `<defs>
      <linearGradient id="gL" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#222528"/><stop offset=".55" stop-color="#101316"/><stop offset="1" stop-color="#090c0f"/></linearGradient>
      <linearGradient id="gR" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#404346"/><stop offset=".5" stop-color="#24272a"/><stop offset="1" stop-color="#15181b"/></linearGradient>
      <linearGradient id="gRoom" x1="0" y1="1" x2="0" y2="0"><stop offset="0" stop-color="#7a7d80"/><stop offset="1" stop-color="#dadde0"/></linearGradient>
      <linearGradient id="gGround" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="rgba(122,125,128,.30)"/><stop offset="1" stop-color="rgba(4,7,10,0)"/></linearGradient>
      <linearGradient id="gFade" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".5"/><stop offset=".6" stop-color="#fff" stop-opacity="0"/></linearGradient>
      <mask id="mFade"><rect x="0" y="${GROUND}" width="400" height="50" fill="url(#gFade)"/></mask>
      <filter id="glow" x="-200%" y="-20%" width="500%" height="140%"><feGaussianBlur stdDeviation="2.2" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
    </defs>
    <g class="c-far">${far}</g>
    <g id="towers">${towers}</g>
    <rect x="0" y="${GROUND}" width="400" height="60" fill="url(#gGround)" opacity=".6"/>
    <line x1="0" y1="${GROUND + 0.5}" x2="400" y2="${GROUND + 0.5}" stroke="rgba(75,175,241,.35)" stroke-width="1"/>
    <g mask="url(#mFade)"><g transform="translate(0 ${2 * GROUND}) scale(1 -1)" opacity=".55">${towers.replace(/ tabindex="0" role="button" aria-label="[^"]*"/g, ' aria-hidden="true"')}</g></g>`;
  svg.querySelectorAll('#towers .c-tower').forEach((g) => {
    g.addEventListener('click', () => open(g.dataset.key));
    g.addEventListener('keydown', (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); open(g.dataset.key); } });
  });
  // the names under the slots (HTML: crisp, readable)
  $('names').innerHTML = Object.keys(SLOTS).map((k) => {
    const a = byKey[k], h = D.health(a);
    if (!a) return '<div></div>';
    const prog = a.has && a.goal ? `${a.goal.kind === 'pass' ? 'Pass' : 'Payout'} ${Math.round(a.goal.frac * 100)}%` : 'waiting';
    const room = a.room != null ? (a.roomSrc === 'estimate' ? '≈' : '') + fmt.usd(a.room) : '—';
    return `<button type="button" data-key="${k}"><b>${esc(a.name.replace('Rapid EOD 25K', 'Rapid EOD').replace('Zlarior', 'Zlarior'))}</b><span class="p">${esc(prog)}</span><span class="r">${esc(room)}</span><span class="h ${h.k}">${esc(h.word)}</span></button>`;
  }).join('');
  $('names').querySelectorAll('button').forEach((b) => { b.onclick = () => open(b.dataset.key); });
}

// ------------------------------------------------------------------------------------------------ plates (Immersive list) and table (Terminal)
function meter(frac, cls) { return `<div class="c-meter ${cls}"><i style="width:${frac == null ? 0 : Math.round(frac * 100)}%"></i></div>`; }
function renderPlates() {
  const el = $('plates');
  if (!S.A.some((a) => a.has)) { el.innerHTML = '<div class="o-glass o-empty">waiting for data: no account numbers from the PC yet</div>'; return; }
  el.innerHTML = S.A.map((a) => {
    const h = D.health(a);
    if (!a.has) return `<button class="c-plate o-glass" data-key="${a.key}" type="button"><div class="c-pl-top"><b>${esc(a.name)}</b><span class="o-badge">waiting</span></div><p class="o-note">${esc(a.srcText)}</p></button>`;
    const g = a.goal, stage = a.stage === 'funded' ? '<span class="o-badge gold">Funded</span>' : '<span class="o-badge">Eval</span>';
    const bal = a.stage === 'funded' ? `${fmt.usd(a.balance)} profit` : fmt.usd(a.balance);
    return `<button class="c-plate o-glass" data-key="${a.key}" type="button" aria-label="${esc(a.name)} dossier">
      <div class="c-pl-top"><div><b>${esc(a.name)}</b><small>${esc(a.def.plan.replace('MFFU ', ''))} · ${esc(bal)}</small></div><div class="c-pl-badges">${stage}<span class="o-badge ${h.k === 'ok' ? 'mint' : h.k === 'bad' ? 'red' : 'gold'}">${esc(h.word)}</span></div></div>
      <div class="c-pl-m"><span>${esc(g.label)}</span><b>${esc(fmt.usd(g.have))} <i>of ${esc(fmt.usd(g.need))}</i></b></div>${meter(g.frac, 'gold')}
      <div class="c-pl-sub">${g.left > 0 ? esc(fmt.usd(g.left)) + ' to go' : g.kind === 'pass' ? 'Target reached' : 'Eligible amount reached'}${g.kind === 'payout' ? ' · first payout line' : ''}</div>
      <div class="c-pl-m"><span>Drawdown room${a.roomSrc === 'estimate' ? ' · ESTIMATE' : ''}</span><b>${a.room == null ? '—' : (a.roomSrc === 'estimate' ? '≈' : '') + esc(fmt.usd(a.room))} <i>of ${esc(fmt.usd(a.mll))}</i></b></div>${meter(a.roomFrac, 'vio' + (a.roomSrc === 'estimate' ? ' est' : ''))}
      <div class="c-pl-sub">${a.roomSrc === 'estimate' ? 'Room: ESTIMATE from the plan + the day-end curve · balance: ' : a.roomSrc === 'pc' ? '' : 'Room: waiting for data · balance: '}${esc(a.srcText)}${a.t ? ' · ' + esc(D.hmET(a.t, now())) : ''}</div></button>`;
  }).join('');
  el.querySelectorAll('.c-plate').forEach((b) => { b.onclick = () => open(b.dataset.key); });
}
function renderTable() {
  const el = $('table');
  if (!S.A.some((a) => a.has)) { el.innerHTML = '<tbody><tr><td>waiting for data: no account numbers from the PC yet</td></tr></tbody>'; return; }
  el.innerHTML = `<thead><tr><th>Account</th><th class="n">Balance</th><th class="n">Room</th><th class="n">To go</th><th>State</th></tr></thead><tbody>${S.A.map((a) => {
    const h = D.health(a);
    if (!a.has) return `<tr data-key="${a.key}"><td>${esc(a.name)}</td><td colspan="4" class="dim">waiting for data</td></tr>`;
    return `<tr data-key="${a.key}" tabindex="0"><td><b>${esc(a.name)}</b><small>${a.stage === 'funded' ? 'Funded' : 'Eval'} · ${esc(D.ageShort(now() - a.t))}</small></td>
      <td class="n">${esc(fmt.usd(a.balance))}${a.stage === 'funded' ? '<small>profit</small>' : ''}</td>
      <td class="n">${a.room == null ? '—' : (a.roomSrc === 'estimate' ? '≈' : '') + esc(fmt.usd(a.room))}<small>${a.roomFrac == null ? '' : Math.round(a.roomFrac * 100) + '% left'}</small></td>
      <td class="n">${esc(fmt.usd(a.goal.left))}<small>${a.goal.kind === 'pass' ? 'to pass' : 'to payout'}</small></td>
      <td class="${h.tone}">${esc(h.word)}</td></tr>`;
  }).join('')}</tbody>`;
  el.querySelectorAll('tr[data-key]').forEach((r) => { r.onclick = () => open(r.dataset.key); r.onkeydown = (e) => { if (e.key === 'Enter') open(r.dataset.key); }; });
}
function renderLimits() {
  const d = S.data, el = $('limits'), L = (d && d.lite) || {};
  const lines = [];
  lines.push(`<div><span>PC status report (balances, room, armed)</span><span class="o-fresh" data-t="${typeof L.t === 'number' ? L.t : ''}"></span></div>`);
  lines.push(`<div><span>NinjaTrader rows (cash, position, today)</span><span class="o-fresh" data-t="${L.nt && typeof L.nt.t === 'number' ? L.nt.t : ''}"></span></div>`);
  el.innerHTML = lines.join('') + `<p class="o-note">Room marked ≈ / ESTIMATE: the PC's post had no room for that account, so it is the plan's max loss counted from the account's highest end-of-day profit in the PC's own curve. MFFU's dashboard is the final word. Funded balances are shown the way MFFU shows them (profit since funded).</p>`;
  el.querySelectorAll('.o-fresh').forEach((x) => fresh(x, x.dataset.t ? +x.dataset.t : null, 20 * 60));
}

// ------------------------------------------------------------------------------------------------ the dossier
function open(key) {
  const a = S.A.find((x) => x.key === key); if (!a) return;
  const n = now(), h = D.health(a), kv = (k, v) => `<dt>${esc(k)}</dt><dd>${v}</dd>`;
  let html = '';
  if (!a.has) html = `<p class="o-note">${esc(a.srcText)}</p>`;
  else {
    const g = a.goal, nt = a.nt;
    const pos = nt ? (nt.flat ? 'Flat' : nt.side ? `${nt.side} ${nt.qty}` : 'not reported') + (nt.open != null && !nt.flat ? ` · ${fmt.usd(nt.open, true)} open (not money until closed)` : '') : 'not in the report';
    html += `<p class="c-ds-state"><span class="o-badge ${h.k === 'ok' ? 'mint' : h.k === 'bad' ? 'red' : 'gold'}">${esc(h.word)}</span> ${a.stage === 'funded' ? '<span class="o-badge gold">Sim funded</span>' : '<span class="o-badge">Evaluation</span>'} ${a.armed ? '<span class="o-badge gold">Armed</span>' : a.armed === false ? '<span class="o-badge">Not armed</span>' : ''}</p>`;
    html += '<h3 class="c-ds-h">Now</h3><dl class="o-kv">';
    html += kv(a.stage === 'funded' ? 'Balance (MFFU terms)' : 'Balance', esc(fmt.usd(a.balance)) + (a.stage === 'funded' ? ' profit' : ''));
    if (a.stage !== 'funded') html += kv('Profit since start', esc(fmt.usd(a.profit, true)));
    html += kv('Today (closed trades)', a.today == null ? '—' : esc(fmt.usd(a.today, true)));
    html += kv('Position', esc(pos));
    html += '</dl><h3 class="c-ds-h">Drawdown room</h3><dl class="o-kv">';
    html += kv('Room left', a.room == null ? 'not published' : (a.roomSrc === 'estimate' ? '≈ ' : '') + esc(fmt.usd(a.room)) + ` of ${esc(fmt.usd(a.mll))}` + (a.roomSrc === 'estimate' ? ' <span class="o-badge est">Estimate</span>' : ''));
    if (a.floor != null) html += kv('Max-loss floor', (a.roomSrc === 'estimate' ? '≈ ' : '') + esc(fmt.usd(a.floor)) + (a.stage === 'funded' ? ' (MFFU terms)' : ''));
    html += kv('Daily loss', esc(fmt.usd(a.def.dll)) + ' · ' + esc(a.def.dllNote));
    html += `</dl><h3 class="c-ds-h">${esc(g.label)}</h3><dl class="o-kv">`;
    html += kv(g.kind === 'pass' ? 'Pass at' : 'Eligible at', g.kind === 'pass' ? esc(fmt.usd(g.at)) : esc(fmt.usd(g.at)) + ' profit');
    html += kv('Have', esc(fmt.usd(g.have)) + ` (${Math.round(g.frac * 100)}%)`);
    html += kv('Left', esc(fmt.usd(g.left)));
    html += kv('From', esc(g.src));
    html += '</dl>';
    const k7 = a.k7;
    if (k7) html += `<h3 class="c-ds-h">MFFU 7-day rule</h3><dl class="o-kv">${k7.lf ? kv('Last trade', esc(nice(k7.lf))) : ''}${k7.dl ? kv('Trade again by', esc(nice(k7.dl))) : ''}${k7.left != null ? kv('Days left', esc(String(k7.left))) : ''}</dl>`;
  }
  html += `<h3 class="c-ds-h">Rules · ${esc(a.def.plan)}</h3><dl class="o-kv c-rules">${D.rulesOf(a.def, a.stage === 'funded').map(([k, v]) => kv(k, esc(v))).join('')}</dl>`;
  html += `<h3 class="c-ds-h">Source</h3><dl class="o-kv">${kv('Numbers from', esc(a.srcText))}${kv('As of', a.t ? esc(D.hmET(a.t, n)) + ' · ' + esc(fmt.ago(n - a.t)) : '—')}${kv('Traded by', esc(a.def.bot) + ' (' + esc(a.def.method) + ')')}</dl>`;
  const lim = a.notes.slice();
  lim.push('Rules from docs/ACCOUNT_RULES.md (checked 2026-12-02); MFFU\'s own pages decide.');
  html += `<h3 class="c-ds-h">Limits</h3><ul class="c-ds-lim">${lim.map((x) => `<li>${esc(x)}</li>`).join('')}</ul>`;
  html += `<p><a class="c-ds-link" href="../business/mffu.html">My MFFU Accounts: payouts and 7-day clocks ›</a></p>`;
  sheet({ title: a.name, html });
}
function nice(day) { const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(String(day || '')); if (!m) return String(day || ''); const d = new Date(Date.UTC(+m[1], +m[2] - 1, +m[3], 12)); return ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'][d.getUTCDay()] + ' ' + (+m[2]) + '/' + (+m[3]); }

// ------------------------------------------------------------------------------------------------ the night sky (static stars; fog drifts on tier full only, CSS)
function stars() {
  const c = $('stars'); if (!c) return;
  const ctx = c.getContext('2d'); if (!ctx) return;
  const W = innerWidth, H = innerHeight, dpr = Math.min(2, devicePixelRatio || 1);
  c.width = W * dpr; c.height = H * dpr; ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  let seed = 7; const rnd = () => ((seed = (seed * 16807) % 0x7fffffff) / 0x7fffffff);
  for (let i = 0; i < 140; i++) { const x = rnd() * W, y = rnd() * H * 0.7, r = rnd() * 1.1 + 0.2; ctx.fillStyle = `rgba(${rnd() > 0.8 ? '241,193,75' : '230,220,255'},${(0.25 + rnd() * 0.6).toFixed(2)})`; ctx.beginPath(); ctx.arc(x, y, r, 0, 6.283); ctx.fill(); }
}

function renderAll() {
  const d = S.data;
  S.A = d ? D.accounts(d.home, d.lite, d.money, now()) : [];
  const t = d && d.lite && typeof d.lite.t === 'number' ? d.lite.t : null;
  fresh($('age1'), t, 20 * 60, 'PC'); fresh($('age2'), t, 20 * 60, 'PC');
  try { renderCity(); } catch (e) { /* the list still shows */ }
  try { renderPlates(); } catch (e) { /* */ }
  try { renderTable(); } catch (e) { /* */ }
  try { renderLimits(); } catch (e) { /* */ }
  const hash = (location.hash || '').slice(1);
  if (hash && !S.opened && S.A.some((a) => a.key === hash && a.has)) { S.opened = true; open(hash); }
}
async function refresh() {
  if (S.busy) return; S.busy = true;
  try { S.data = await D.load({}); S.at = Date.now(); renderAll(); } finally { S.busy = false; }
}
stars(); addEventListener('resize', () => stars());
renderAll();
refresh();
setInterval(() => { if (!document.hidden) refresh(); }, 180e3);
