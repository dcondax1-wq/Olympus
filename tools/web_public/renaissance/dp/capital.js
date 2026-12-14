// Capital Network (dp-strategy 2026-12-14, Data Port Infinity §6): the owner's REAL money as a measured flow network
// (dp/data/capital.json from tools/dp/capital_build.py), and the simulated / evaluation balances in a separate frame.
// Rules: real money only in the network; drafts drawn apart (dashed) and never in a total; a flow no file records is a dotted
// hairline that says "not recorded"; 1 strand = a fixed $ unit (the data draws the picture); one draw-in on load, nothing ambient.
import { mountShell, load, esc, icon, h, motion, sourceLine } from './dpshell.js?v=1';

const { main } = mountShell({ id: 'capital' });
const SVGNS = 'http://www.w3.org/2000/svg';
const money = (n, cents = true) => (n == null || !Number.isFinite(Number(n)) ? '—'
  : (Number(n) < 0 ? '-$' : '$') + Math.abs(Number(n)).toLocaleString('en-US', { minimumFractionDigits: cents ? 2 : 0, maximumFractionDigits: cents ? 2 : 0 }));
const day = (d) => { if (!d) return 'no date'; const t = new Date(d + 'T12:00:00'); return Number.isNaN(+t) ? d : t.toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' }); };
const STATE_WORD = { confirmed: 'confirmed', draft: 'waiting for your yes', none: 'none recorded yet', not_recorded: 'not recorded', measured: 'recorded', plan: 'plan' };

// ---- the inspector sheet (one per page) ---------------------------------------------------------------------------------
const scrim = h('div', { class: 'dp-scrim' });
const sheet = h('aside', { class: 'dp-sheet', role: 'dialog', 'aria-modal': 'true', 'aria-label': 'Records' });
document.body.append(scrim, sheet);
let lastFocus = null;
function openSheet(title, body) {
  lastFocus = document.activeElement;
  sheet.innerHTML = `<div class="cap-shead"><h3>${esc(title)}</h3><button type="button" class="cap-close" aria-label="Close">${icon('close')}</button></div>${body}`;
  sheet.querySelector('.cap-close').addEventListener('click', closeSheet);
  sheet.classList.add('open'); scrim.classList.add('on'); sheet.scrollTop = 0;
  sheet.querySelector('.cap-close').focus({ preventScroll: true });
}
function closeSheet() {
  sheet.classList.remove('open'); scrim.classList.remove('on');
  document.querySelectorAll('.cap-svg').forEach((s) => { s.classList.remove('focus'); s.querySelectorAll('g.flow.on').forEach((g) => g.classList.remove('on')); });
  if (lastFocus && lastFocus.focus) lastFocus.focus({ preventScroll: true });
}
scrim.addEventListener('click', closeSheet);
addEventListener('keydown', (e) => { if (e.key === 'Escape' && sheet.classList.contains('open')) closeSheet(); });

const doc = await load('capital');
const truth = await load('../../money/truth.json');     // the site's Money Truth (built at publish): a newer sim snapshot when present

if (!doc || !Array.isArray(doc.flows)) {
  main.append(h('div', { class: 'dp-empty' }, 'The capital file (dp/data/capital.json) is not on the site yet. It is built by <code>tools/dp/capital_build.py</code> from the money ledger; nothing is shown until it exists.'));
} else {
  render(doc);
}

function render(D) {
  const T = D.totals || {};
  const recs = new Map((D.records || []).map((r) => [r.id, r]));
  const pays = new Map((D.payouts || []).map((r) => [r.id, r]));
  const paidN = T.paid && T.paid.n;
  const grid = h('div', { class: 'cap-grid' });
  const left = h('div'); const right = h('div');
  grid.append(left, right);
  main.append(grid);

  // ---- the four real-money numbers (never mixed with sim) ----
  left.append(h('div', { class: 'cap-kicker' }, `<span class="dp-kicker">Real money · recorded</span><span class="dp-badge ok">ledger</span>`));
  left.append(h('div', { class: 'cap-kpis', role: 'list' }, [
    kpi(paidN ? money(T.paid.usd) : (T.paid && T.paid.state === 'missing' ? 'missing' : 'None yet'), paidN ? `paid to you (${paidN})` : 'payouts received', !paidN),
    kpi(money(T.spent && T.spent.usd), `spent, confirmed (${(T.spent && T.spent.n) || 0})`),
    kpi(money(T.draft && T.draft.usd), `waits for your yes (${(T.draft && T.draft.n) || 0})`),
    kpi(money(T.net && T.net.usd), 'net real money'),
  ].join('')));

  // ---- the flow network ----
  const panel = h('section', { class: 'dp-panel cap-flowpanel', 'aria-label': 'Cash-flow network' });
  panel.append(h('h2', {}, `${icon('capital')}Where the money went`));
  const unitHolder = h('p', { class: 'cap-sub' });
  panel.append(unitHolder);
  const wrap = h('div', { class: 'cap-svgwrap' });
  panel.append(wrap);
  panel.append(h('div', { class: 'cap-legend' }, '<span><i></i>recorded</span><span><i class="d"></i>draft: waits for your yes</span><span><i class="n"></i>not recorded / none yet</span>'));
  left.append(panel);

  let lastW = 0;
  const draw = (animate) => {
    const w = Math.round(wrap.clientWidth);
    if (!w || w === lastW) return;
    lastW = w;
    const { svg, unit } = sankey(D, w, recs, pays);
    unitHolder.textContent = `Each fine line = ${money(unit, false)} of recorded money. Tap a flow for its records.`;
    wrap.replaceChildren(svg);
    if (animate) drawIn(svg);
  };
  draw(true);
  if (typeof ResizeObserver === 'function') new ResizeObserver(() => draw(false)).observe(wrap);

  // ---- every record (the accessible list of the same flows) ----
  const list = h('section', { class: 'dp-panel cap-list', 'aria-label': 'Records' });
  list.append(h('h2', {}, `${icon('evidence')}Every record`));
  for (const r of D.records || []) {
    const b = h('button', { type: 'button', class: 'cap-row', 'data-rec': r.id },
      `<span class="cap-swatch ${esc(r.status)}"></span><span class="g"><span class="t">${esc(acctPlan(r))}</span>
       <span class="s">${esc(day(r.date))} · ${esc(STATE_WORD[r.status] || r.status)}${r.price_ok === false ? ' · price differs from your price list' : ''}</span></span>
       <span class="v">${esc(money(r.usd))}</span>${icon('chevron')}`);
    b.addEventListener('click', () => openRecord(r));
    list.append(b);
  }
  for (const p of D.payouts || []) {
    const b = h('button', { type: 'button', class: 'cap-row' }, `<span class="cap-swatch"></span><span class="g"><span class="t">Payout received</span><span class="s">${esc(day(p.date))} · ${esc(p.firm)}</span></span><span class="v">${esc(money(p.usd))}</span>${icon('chevron')}`);
    b.addEventListener('click', () => openSheet('Payout received', recordHtml(p)));
    list.append(b);
  }
  const unrec = (D.flows || []).filter((f) => f.usd == null);
  if (unrec.length) {
    list.append(h('p', { class: 'dp-kicker', style: 'margin:12px 0 2px' }, 'Not recorded yet'));
    for (const f of unrec) {
      const b = h('button', { type: 'button', class: 'cap-row', 'data-flow': f.id },
        `<span class="cap-swatch ${esc(f.state)}"></span><span class="g"><span class="t">${esc(f.label)}</span><span class="s">${esc(STATE_WORD[f.state] || f.state)}</span></span><span class="v muted">—</span>${icon('chevron')}`);
      b.addEventListener('click', () => openFlow(f, recs, pays));
      list.append(b);
    }
  }
  for (const x of D.excluded || []) {
    const b = h('button', { type: 'button', class: 'cap-row' }, `<span class="cap-swatch none"></span><span class="g"><span class="t">${esc(x.what)} (not counted)</span><span class="s">${esc(x.why)}</span></span><span class="v muted">${esc(money(x.usd))}</span>${icon('chevron')}`);
    b.addEventListener('click', () => openSheet(`${x.what}: not counted`, `<p class="cap-note">${esc(x.why)}</p><div class="cap-rec"><span class="k">Listed at</span><br><code>${esc(x.src.file)}:${esc(x.src.line)}</code> · ${esc(money(x.usd))}</div>`));
    list.append(b);
  }
  list.insertAdjacentHTML('beforeend', sourceLine((D.src || []).slice(0, 3), D.asof));
  left.append(list);

  right.append(simBlock(D.sim, truth));
}

function acctPlan(r) {               // 'Zlarior 50K · Builder 50K', but 'Rapid EOD 25K #2' alone (its name already says the plan)
  const p = r.plan || r.type || '';
  return p && String(r.account || '').toLowerCase().startsWith(p.toLowerCase()) ? r.account : `${r.account} · ${p}`;
}
function kpi(v, label, none) {
  return `<div class="cap-kpi${none ? ' none' : ''}" role="listitem"><b>${esc(v)}</b><span>${esc(label)}</span></div>`;
}

// ---- Sankey layout: 3 columns (from -> into -> records), strands per $ unit -----------------------------------------------
function niceUnit(x) {             // the nice $ unit nearest to x (log scale)
  let best = 1;
  for (const u of [1, 2, 5, 10, 20, 50, 100, 200, 500, 1000, 2000, 5000, 10000]) if (Math.abs(Math.log(u / x)) < Math.abs(Math.log(best / x))) best = u;
  return best;
}
function el(tag, attrs, parent) {
  const e = document.createElementNS(SVGNS, tag);
  for (const [k, v] of Object.entries(attrs || {})) if (v != null) e.setAttribute(k, v);
  if (parent) parent.append(e);
  return e;
}
function txt(parent, x, y, s, cls, anchor) {
  const t = el('text', { x, y, class: cls, 'text-anchor': anchor || 'start' }, parent);
  t.textContent = s;
  return t;
}

function sankey(D, W, recs, pays) {
  const wide = W >= 560;
  const flows = D.flows || [];
  const nodes = (D.nodes || []).map((n) => ({ ...n, in: 0, out: 0 }));
  const byId = new Map(nodes.map((n) => [n.id, n]));
  for (const f of flows) {
    if (f.usd == null) continue;
    if (byId.has(f.from)) byId.get(f.from).out += f.usd;
    if (byId.has(f.to)) byId.get(f.to).in += f.usd;
  }
  for (const n of nodes) n.val = Math.max(n.in, n.out);
  const colTot = [0, 1, 2].map((c) => nodes.filter((n) => n.col === c).reduce((s, n) => s + n.val, 0));
  const maxTot = Math.max(1, ...colTot);
  const hMax = wide ? 230 : 156;
  const k = hMax / maxTot;
  const unit = niceUnit(maxTot / (hMax / 2));       // about 2 px between fine lines
  const nw = 4;
  const X = [0, Math.round(W * (wide ? 0.34 : 0.33)), Math.round(W * (wide ? 0.6 : 0.62))];
  const LBL = 30, GAP = wide ? 18 : 14, TOP = 18;

  // vertical layout: cols 0-1 label above the bar; col 2 label beside the bar
  const y = [TOP, TOP, TOP];
  for (const n of nodes) {
    const bar = n.val > 0 ? Math.max(2, n.val * k) : 2;
    n.h = bar; n.x = X[n.col];
    if (n.col < 2) { n.ly = y[n.col]; n.y = y[n.col] + LBL; y[n.col] = n.y + bar + GAP; }
  }
  const fees = byId.get('fees');
  let y2 = fees ? fees.y : TOP + LBL;
  for (const n of nodes.filter((m) => m.col === 2)) {
    const block = Math.max(n.h, 27);
    n.y = y2 + (block - n.h) / 2; n.ly = y2; y2 += block + (wide ? 10 : 7);
  }
  const H = Math.ceil(Math.max(y[0] - GAP, y[1] - GAP, y2) + 8);

  const svg = el('svg', { class: 'cap-svg', viewBox: `0 0 ${W} ${H}`, width: W, height: H, role: 'img',
    'aria-label': `Cash flows: ${money(D.totals && D.totals.spent && D.totals.spent.usd)} confirmed, ${money(D.totals && D.totals.draft && D.totals.draft.usd)} in drafts` });
  const defs = el('defs', {}, svg);
  const clip = el('clipPath', { id: 'capclip' }, defs);
  const clipRect = el('rect', { x: 0, y: 0, width: W, height: H }, clip);
  svg._clip = clipRect; svg._W = W;
  txt(svg, X[0], 10, 'FROM', 'colh');
  txt(svg, X[1], 10, 'INTO', 'colh');
  txt(svg, X[2], 10, 'RECORDS', 'colh');
  const gFlows = el('g', { 'clip-path': 'url(#capclip)' }, svg);
  const gNodes = el('g', {}, svg);

  // ribbons + strands for measured flows, in order (offsets stack on each node)
  const outOff = new Map(), inOff = new Map();
  for (const f of flows) {
    const a = byId.get(f.from), b = byId.get(f.to);
    if (!a || !b) continue;
    const g = el('g', { class: 'flow', 'data-flow': f.id }, gFlows);
    const xa = a.x + nw, xb = b.x, xm = (xa + xb) / 2;
    if (f.usd == null) {
      const ya = a.val > 0 ? a.y + a.h - 1 : a.y + a.h / 2, yb = b.y + b.h / 2;   // from a measured node's foot: never across its strands
      const d = `M${xa},${ya} C${xm},${ya} ${xm},${yb} ${xb},${yb}`;
      el('path', { d, class: 'hair' }, g);
      const hit = el('path', { d, class: 'hitline' }, g);
      hit.addEventListener('click', () => { focusFlow(svg, f.id); openFlow(f, recs, pays); });
      continue;
    }
    const bh = f.usd * k;
    const oa = outOff.get(a.id) || 0, ob = inOff.get(b.id) || 0;
    outOff.set(a.id, oa + bh); inOff.set(b.id, ob + bh);
    const ya0 = a.y + oa, yb0 = b.y + ob;
    const n = Math.max(1, Math.round(f.usd / unit));
    let dd = '';
    for (let i = 0; i < n; i++) {
      const off = ((i + 0.5) / n) * bh;
      dd += `M${xa},${(ya0 + off).toFixed(2)} C${xm},${(ya0 + off).toFixed(2)} ${xm},${(yb0 + off).toFixed(2)} ${xb},${(yb0 + off).toFixed(2)}`;
    }
    el('path', { d: dd, class: `strand ${f.state === 'draft' ? 'draft' : ''}` }, g);
    const ribbon = `M${xa},${ya0} C${xm},${ya0} ${xm},${yb0} ${xb},${yb0} L${xb},${yb0 + bh} C${xm},${yb0 + bh} ${xm},${ya0 + bh} ${xa},${ya0 + bh} Z`;
    const hit = el('path', { d: ribbon, class: 'hit' }, g);
    if (bh < 14) el('path', { d: `M${xa},${ya0 + bh / 2} C${xm},${ya0 + bh / 2} ${xm},${yb0 + bh / 2} ${xb},${yb0 + bh / 2}`, class: 'hitline' }, g)
      .addEventListener('click', () => { focusFlow(svg, f.id); openFlow(f, recs, pays); });
    hit.addEventListener('click', () => { focusFlow(svg, f.id); openFlow(f, recs, pays); });
  }

  // nodes + labels
  for (const n of nodes) {
    const cls = `node ${n.col === 2 ? n.state : (n.val > 0 ? '' : n.state)}`;
    if (n.col === 2 && n.state === 'draft') el('rect', { x: n.x + 0.5, y: n.y + 0.5, width: nw - 1, height: Math.max(1, n.h - 1), class: cls }, gNodes);
    else el('rect', { x: n.x, y: n.y, width: n.val > 0 ? nw : 22, height: n.h, rx: 1, class: cls }, gNodes);
    if (n.col < 2) {
      txt(gNodes, n.x, n.ly + 11, n.label, 'lbl');
      if (n.val > 0) txt(gNodes, n.x, n.ly + 24, money(n.val), 'amt');
      else txt(gNodes, n.x, n.ly + 24, nodeWord(n, flows), 'nr');
    } else {
      const r = recs.get(n.id);
      txt(gNodes, n.x + nw + 8, n.ly + 11, n.label, 'lbl');
      txt(gNodes, n.x + nw + 8, n.ly + 24, `${money(r ? r.usd : null)} · ${r && r.date ? day(r.date).replace(/, \d{4}$/, '') : 'no date'}${r && r.status === 'draft' ? ' · draft' : ''}`, r && r.status === 'draft' ? 'sub' : 'amt');
    }
    // tapping a node = the records of every flow touching it
    const hit = el('rect', { x: n.col === 2 ? n.x - 2 : n.x - 2, y: n.ly, width: n.col === 2 ? W - n.x + 2 : Math.min(130, (X[n.col + 1] || W) - n.x - 6), height: (n.y + n.h) - n.ly, class: 'hit' }, gNodes);
    hit.addEventListener('click', () => openNode(n, flows, recs, pays, svg));
  }
  return { svg, unit };
}

function nodeWord(n, flows) {
  if (n.id === 'payouts') return 'none recorded yet';
  if (n.id === 'revenue' || n.id === 'savings') return 'not recorded';
  if (n.id === 'tools') return 'none recorded';
  if (n.id === 'tax') return 'nothing set aside yet';
  if (n.id === 'reinvest') return 'none yet';
  return STATE_WORD[n.state] || 'not recorded';
}

function focusFlow(svg, id) {
  svg.classList.add('focus');
  svg.querySelectorAll('g.flow').forEach((g) => g.classList.toggle('on', g.dataset.flow === id));
}

// one-time draw-in (left to right) on load; reduced = a short fade; static = drawn at once. Never repeats.
function drawIn(svg) {
  const m = motion.get();
  if (m === 'static') return;
  if (m === 'reduced') { svg.style.opacity = '0'; requestAnimationFrame(() => { svg.style.transition = 'opacity 160ms'; svg.style.opacity = '1'; }); return; }
  const r = svg._clip, W = svg._W, t0 = performance.now(), dur = 900;
  r.setAttribute('width', '0');
  const step = (t) => {
    const p = Math.max(0, Math.min(1, (t - t0) / dur)), e = 1 - Math.pow(1 - p, 3);
    r.setAttribute('width', String(W * e));
    if (p < 1 && document.visibilityState === 'visible') requestAnimationFrame(step); else r.setAttribute('width', String(W));
  };
  requestAnimationFrame(step);
}

// ---- inspectors ---------------------------------------------------------------------------------------------------------
function recordHtml(r) {
  const rows = [];
  if (r.what) rows.push(['What', esc(r.what)]);
  if (r.account) rows.push(['Account', `${esc(r.account)}${r.plan ? ` · ${esc(r.plan)}` : ''}`]);
  rows.push(['Date', esc(day(r.date))]);
  rows.push(['Amount', `<b>${esc(money(r.usd))}</b>${r.status ? ` · ${esc(STATE_WORD[r.status] || r.status)}` : ''}`]);
  if (r.owner_price) rows.push(['Your price list', `${r.owner_price.map((p) => esc(money(p))).join(' / ')}${r.price_ok === true ? ' · matches' : r.price_ok === false ? ' · <b>differs</b> (shown as recorded, not corrected)' : ''}`]);
  if (r.code) rows.push(['Code', esc(r.code)]);
  if (r.method) rows.push(['Method', esc(r.method)]);
  if (r.note) rows.push(['Note', esc(r.note)]);
  if (r.src) rows.push(['Record', `<code>${esc(r.src.file)}:${esc(r.src.line)}</code>`]);
  return rows.map(([k, v]) => `<div class="cap-rec"><span class="k">${k}</span><br>${v}</div>`).join('');
}
function openRecord(r) {
  openSheet(acctPlan(r), (r.status === 'draft' ? '<p class="cap-note">A draft: written from STATE and the price list, waiting for your yes. It is not in the spent total.</p>' : '') + recordHtml(r));
}
function openFlow(f, recs, pays) {
  const items = (f.records || []).map((id) => recs.get(id) || pays.get(id)).filter(Boolean);
  let body = `<p class="cap-note">${esc(STATE_WORD[f.state] || f.state)}${f.usd != null ? ` · <b>${esc(money(f.usd))}</b>` : ''}</p>`;
  if (f.note) body += `<p class="cap-note">${esc(f.note)}</p>`;
  if (!items.length && f.usd == null) body += '<p class="cap-note">No file records this flow yet, so nothing is drawn or estimated for it.</p>';
  body += items.map((r) => `<div class="cap-rec"><b>${esc(r.account || 'Payout')}</b> · ${esc(money(r.usd))} · ${esc(day(r.date))} · ${esc(STATE_WORD[r.status] || 'recorded')}<br><code>${esc(r.src.file)}:${esc(r.src.line)}</code></div>`).join('');
  openSheet(f.label, body);
}
function openNode(n, flows, recs, pays, svg) {
  const fs = flows.filter((f) => f.from === n.id || f.to === n.id);
  if (n.col === 2) { const r = recs.get(n.id); if (r) { focusFlow(svg, `f_${n.id}`); openRecord(r); } return; }
  let body = `<p class="cap-note">${esc(n.sub || '')}${n.val > 0 ? ` · <b>${esc(money(n.val))}</b> recorded` : ` · ${esc(nodeWord(n, flows))}`}</p>`;
  body += fs.map((f) => `<div class="cap-rec"><b>${esc(f.label)}</b><br><span class="k">${esc(STATE_WORD[f.state] || f.state)}${f.usd != null ? ' · ' + esc(money(f.usd)) : ''}</span>${f.note ? `<br><span class="k">${esc(f.note)}</span>` : ''}</div>`).join('');
  openSheet(n.label, body);
}

// ---- the sim / eval block: its own frame, never added to real money ------------------------------------------------------
function simBlock(S, truthDoc) {
  const box = h('section', { class: 'cap-sim', 'aria-label': 'Simulated and evaluation balances, not money' });
  box.append(h('div', { class: 'cap-kicker' }, `<h2>${icon('analyze')}Simulated &amp; evaluation</h2><span class="cap-simtag">SIM · NOT MONEY</span>`));
  if (!S) { box.append(h('div', { class: 'dp-empty' }, 'No sim / eval snapshot in the capital file.')); return box; }
  let accts = S.accounts || [], src = S.source, asof = S.asof;
  const op = truthDoc && truthDoc.open;
  if (op && op.state === 'ok' && Array.isArray(op.items) && op.items.length && String(op.asof || '').slice(0, 10) > String(asof || '')) {
    accts = op.items.map((i) => ({ name: i.name, plan: i.plan, stage: i.stage, start: i.start, balance: i.balance, profit: i.profit,
      mffu_balance: i.stage === 'funded' && i.start === 0 ? i.balance : (i.stage === 'funded' ? i.profit : null) }));
    src = 'money/truth.json (the site build, from the PC report)'; asof = String(op.asof).slice(0, 10);
  }
  box.append(h('p', { class: 'cap-sub' }, esc(S.rule || '')));
  for (const a of accts) {
    const row = h('div', { class: 'cap-acct' });
    if (a.balance == null) {
      row.innerHTML = `<div class="top"><span class="nm">${esc(a.name)}</span><span class="bal dp-muted">missing</span></div><div class="meta">${esc(a.plan || '')} · ${esc(a.missing || 'no balance in this snapshot')}</div>`;
    } else if (a.stage === 'funded') {
      const p = a.mffu_balance != null ? a.mffu_balance : a.profit;
      const pct = a.first_payout_at ? Math.max(0, Math.min(100, (p / a.first_payout_at) * 100)) : null;
      row.innerHTML = `<div class="top"><span class="nm">${esc(a.name)} <span class="dp-badge">funded</span></span><span class="bal">${esc(money(p, false))}</span></div>
        <div class="meta">MFFU shows it from $0${a.first_payout_at ? ` · first payout possible at ${esc(money(a.first_payout_at, false))} (MFFU minimum)` : ''}${a.room != null ? ` · room ${esc(money(a.room, false))}` : ''}</div>
        ${pct != null ? `<div class="cap-track" aria-hidden="true"><i style="width:${pct.toFixed(1)}%"></i></div>` : ''}`;
    } else {
      const pct = a.target ? Math.max(0, Math.min(100, (a.profit / a.target) * 100)) : null;
      row.innerHTML = `<div class="top"><span class="nm">${esc(a.name)} <span class="dp-badge">${esc(a.stage || 'eval')}</span></span><span class="bal">${esc(money(a.balance, false))}</span></div>
        <div class="meta">${a.profit >= 0 ? '+' : ''}${esc(money(a.profit, false))} since the start${a.target ? ` · target +${esc(money(a.target, false))} (${esc(money(a.to_target, false))} to go)` : ''}</div>
        ${pct != null ? `<div class="cap-track" aria-hidden="true"><i style="width:${pct.toFixed(1)}%"></i></div>` : ''}`;
    }
    box.append(row);
  }
  box.insertAdjacentHTML('beforeend', sourceLine([src], asof));
  if ((S.estimates || []).length) {
    box.append(h('p', { class: 'dp-kicker', style: 'margin:12px 0 2px' }, 'Estimates · not a promise'));
    for (const e of S.estimates) {
      box.append(h('div', { class: 'cap-est' }, `<b>${esc(e.name)}</b>: first payout about ${esc(day(e.first_pay_med))}${e.usd ? `, about ${esc(money(e.usd, false))} to you` : ''}${e.p_no_pay_6m != null ? ` · ${esc(e.p_no_pay_6m)}% of runs pay nothing in 6 months` : ''}`));
    }
    box.insertAdjacentHTML('beforeend', `<p class="dp-src">ESTIMATE: middle of 1,000 simulated runs of a Jul-Oct 2026-like market. Source: <code>${esc(S.estimates_src)}</code>${S.estimates_asof ? ` · as of ${esc(S.estimates_asof)}` : ''}</p>`);
  }
  return box;
}

window.DP_CAPITAL = { ready: () => !!document.querySelector('.cap-svg') || !!document.querySelector('.dp-empty') };
