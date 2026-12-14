// Intelligence Matrix (dp-research 2026-12-14, docs/DATAPORT.md). Five heatmaps from dp/data/matrix.json (tools/dp/matrix_build.py):
// strategy x VIX regime, strategy x session, research family x market year, execution quality (published leak aggregates only) and
// data coverage (file metadata only). Every cell opens its sample size, units, dates, calculation and the records behind it. Missing
// is hatched (never 0), small samples are marked, and colour is described as an association, never as proof.
import { mountShell, load, esc, fmt, usd, icon, h, sourceLine } from './dpshell.js?v=1';

const { main } = mountShell({ id: 'matrix' });
const sgn = (v) => (v == null ? '—' : (v > 0 ? '+' : '') + usd(v));
const kusd = (v) => (v == null ? '—' : (v < 0 ? '−$' : v > 0 ? '+$' : '$') + (Math.abs(v) >= 1000 ? fmt(Math.abs(v) / 1000, Math.abs(v) >= 10000 ? 0 : 1) + 'k' : fmt(Math.abs(v))));
const kn = (v) => (v == null ? '—' : v >= 10000 ? fmt(v / 1000, 0) + 'k' : v >= 1000 ? fmt(v / 1000, 1) + 'k' : fmt(v));
const rr = (v) => (v == null ? '—' : (v > 0 ? '+' : '') + fmt(v, 2) + 'R');
const TM = {   // trade matrices: the metric chips
  net: { label: 'Net $', cell: kusd, full: sgn, scale: 'div' },
  pf: { label: 'PF', cell: (v, c) => (v == null ? (c && c.n ? 'no loss' : '—') : fmt(v, 2)), full: (v) => (v == null ? 'no losing trade' : fmt(v, 2)), scale: 'pf' },
  avg_r: { label: 'Avg R', cell: rr, full: (v) => (v == null ? '—' : (v > 0 ? '+' : '') + fmt(v, 3) + ' R'), scale: 'div' },
  win: { label: 'Win %', cell: (v) => (v == null ? '—' : fmt(v, 0) + '%'), full: (v) => (v == null ? '—' : fmt(v, 1) + '%'), scale: 'seq' },
  n: { label: 'Trades', cell: kn, full: (v) => fmt(v), scale: 'seq' },
};
const RM = {   // research matrix
  med_pf: { label: 'Median PF', cell: (v) => (v == null ? '—' : fmt(v, 2)), scale: 'pf' },
  pos: { label: 'Runs net > 0', cell: (v) => (v == null ? '—' : fmt(v, 0) + '%'), scale: 'seq100' },
  n: { label: 'Runs', cell: kn, scale: 'seq' },
};
const CM = { days: { label: 'Days', cell: kn, scale: 'seqd' }, rows: { label: 'Rows', cell: kn, scale: 'seq' } };
const SRCOF = { LIT: 'lit-autopsy', 'ATLAS EMA': 'atlas-ema', 'ATLAS MACD': 'atlas-macd', 'ATLAS NY reclaim': 'atlas-ny' };
const MKT = { LIT: 's:LIT', 'ATLAS EMA': 's:ATLAS EMA', 'ATLAS MACD': 's:ATLAS MACD', 'ATLAS NY reclaim': 's:ATLAS NY reclaim' };
const TABW = { regime: 'Regime', session: 'Session', research: 'Research', execution: 'Execution', coverage: 'Coverage' };

function tint(v, scale, max) {
  if (v == null) return '';
  let t;
  if (scale === 'pf') t = Math.max(-1, Math.min(1, Math.log(Math.max(v, 0.05)) / Math.log(3)));
  else if (scale === 'seq100') t = v / 100;
  else if (scale === 'seqd') t = Math.min(1, v / 260);
  else t = max ? Math.max(-1, Math.min(1, v / max)) : 0;
  const a = Math.sqrt(Math.abs(t)), c = t >= 0 ? '141,215,234' : '224,122,111';
  return `rgba(${c},${(0.05 + 0.5 * a).toFixed(3)})`;
}
function agg(rows) {   // = tools/dp/matrix_build.py agg(): the margins are computed here from the same records
  if (!rows.length) return null;
  let gw = 0, gl = 0, w = 0, net = 0, r = 0;
  for (const x of rows) { if (x.u > 0) { gw += x.u; w++; } else if (x.u < 0) gl -= x.u; net += x.u; r += x.r; }
  return { n: rows.length, win: Math.round(1000 * w / rows.length) / 10, pf: gl > 0 ? Math.round(100 * gw / gl) / 100 : null, net: Math.round(net),
    avg_r: Math.round(1000 * r / rows.length) / 1000, first: rows[0].t.slice(0, 10), last: rows[rows.length - 1].t.slice(0, 10), low: rows.length < doc.low };
}
const inPer = (t, p) => p === 'all' || (p === '2026' && t.startsWith('2026')) || (p === '2021-25' && t.slice(0, 4) >= '2021' && t.slice(0, 4) <= '2025');

let ready = false;
const doc = await load('matrix');
if (!doc || !Array.isArray(doc.matrices) || !doc.matrices.length) {
  main.append(h('div', { class: 'dp-empty' }, 'The Intelligence Matrix file (dp/data/matrix.json) is missing or empty. It is written by <code>tools/dp/matrix_build.py</code> from the WAVE 1211 backtest ledgers, research/runs, trading/leaks.json and the data/ file list; nothing is shown until it exists.'));
  window.DP_MATRIX = { ready: () => true, empty: true };
} else {
  build();
}

function build() {
  const M = new Map(doc.matrices.map((m) => [m.id, m]));
  const q = new URLSearchParams(location.search);
  let saved = {};
  try { saved = JSON.parse(localStorage.getItem('dp.matrix') || '{}') || {}; } catch (e) { saved = {}; }
  const st = {
    m: M.has(q.get('m')) ? q.get('m') : (M.has(saved.m) ? saved.m : 'regime'),
    p: (doc.periods || []).some((x) => x.id === q.get('p')) ? q.get('p') : (saved.p || 'all'),
    k: { trade: TM[saved.kt] ? saved.kt : 'net', research: RM[saved.kr] ? saved.kr : 'med_pf', coverage: 'days' },
  };
  if (q.get('k') && TM[q.get('k')]) st.k.trade = q.get('k');
  const keep = () => { try { localStorage.setItem('dp.matrix', JSON.stringify({ m: st.m, p: st.p, kt: st.k.trade, kr: st.k.research })); } catch (e) { /* private window */ } };
  const strategies = [...new Set(doc.trades.map((t) => t.s))];
  const research = M.get('research'), coverage = M.get('coverage');

  main.insertAdjacentHTML('beforeend', `
    <div class="rg-strip" role="list">
      <div class="rg-stat" role="listitem"><b>${fmt(doc.trades.length)}</b><span>backtest trades</span></div>
      <div class="rg-stat" role="listitem"><b>${fmt(strategies.length)}</b><span>strategies</span></div>
      <div class="rg-stat" role="listitem"><b>${fmt(research?.rows?.length)}</b><span>research families</span></div>
      <div class="rg-stat" role="listitem"><b>${fmt(coverage?.rows?.length)}</b><span>data files</span></div>
    </div>
    <div class="mx-tabs" role="tablist" aria-label="Matrices">${doc.matrices.map((m) => `<button type="button" role="tab" data-m="${m.id}" aria-selected="false">${esc(TABW[m.id] || m.title)}</button>`).join('')}</div>
    <div class="mx-layout">
      <section class="dp-panel mx-panel" id="mxpanel" aria-live="polite"></section>
      <aside class="dp-panel mx-about" id="mxabout"></aside>
    </div>
    ${sourceLine(doc.src, doc.asof)}`);
  const sheet = h('aside', { class: 'dp-sheet rg-sheet', role: 'dialog', 'aria-modal': 'false', 'aria-label': 'Cell details', tabindex: '-1' });
  document.body.append(sheet);
  const $ = (id) => document.getElementById(id);
  const panel = $('mxpanel'), about = $('mxabout');
  let picked = null;

  // ---------------------------------------------------------------------------------------------- the grid
  function cellsOf(m) {
    if (m.id === 'regime' || m.id === 'session') return m.cells[st.p] || m.cells.all;
    return m.cells;
  }
  function render() {
    const m = M.get(st.m);
    document.querySelectorAll('.mx-tabs [role=tab]').forEach((b) => b.setAttribute('aria-selected', String(b.dataset.m === st.m)));
    const trade = m.id === 'regime' || m.id === 'session';
    const metrics = trade ? TM : m.id === 'research' ? RM : m.id === 'coverage' ? CM : { usd: { label: '$ live − backtest', cell: kusd, scale: 'div' } };
    const mk = trade ? st.k.trade : m.id === 'research' ? st.k.research : m.id === 'coverage' ? st.k.coverage : 'usd';
    const MD = metrics[mk];
    const cells = cellsOf(m);
    const cols = m.cols.map((c) => (typeof c === 'string' ? { id: c, label: c } : c));
    const rows = m.rows;
    let max = 0, maxN = 0;
    for (const row of cells) for (const c of row) if (c) { max = Math.max(max, Math.abs(c[mk] ?? 0)); maxN = Math.max(maxN, c.n || c.days || 0); }
    // margins (trade matrices): every row's and column's trades in the period, recomputed from the records
    let rowM = null, colM = null, allM = null;
    if (trade) {
      const tr = doc.trades.filter((t) => inPer(t.t, st.p));
      rowM = rows.map((s) => agg(tr.filter((t) => t.s === s)));
      colM = cols.map((c) => agg(tr.filter((t) => t[m.key] === c.id)));
      allM = agg(tr);
    }
    const ncols = cols.length + (trade ? 1 : 0);
    const avail = panel.clientWidth - 2 * 8;
    const stack = (avail - 92) / ncols < 47;
    const isCov = m.id === 'coverage';
    const chips = trade ? `
      <div class="mx-chips" role="group" aria-label="Period">${doc.periods.map((p) => `<button type="button" class="dp-chip" data-p="${p.id}" aria-pressed="${p.id === st.p}">${esc(p.label)}</button>`).join('')}</div>
      <div class="mx-chips" role="group" aria-label="Colour by">${Object.entries(TM).map(([k, d]) => `<button type="button" class="dp-chip" data-k="${k}" aria-pressed="${k === mk}">${esc(d.label)}</button>`).join('')}</div>`
      : m.id === 'research' ? `<div class="mx-chips" role="group" aria-label="Colour by">${Object.entries(RM).map(([k, d]) => `<button type="button" class="dp-chip" data-k="${k}" aria-pressed="${k === mk}">${esc(d.label)}</button>`).join('')}</div>`
        : isCov ? `<div class="mx-chips" role="group" aria-label="Show">${Object.entries(CM).map(([k, d]) => `<button type="button" class="dp-chip" data-k="${k}" aria-pressed="${k === mk}">${esc(d.label)}</button>`).join('')}</div>` : '';
    const lab = (r, i) => {
      if (m.id === 'research') return `<span class="t">${esc(r)}</span><span class="s">${fmt(m.rows_n?.[i])} runs</span>`;
      if (isCov) { const f = covMeta(r); return `<span class="t">${esc(shortFile(r))}</span><span class="s">${esc(f?.kind || '')}${f?.first ? ' · ' + esc(f.first.slice(0, 4)) + '–' + esc((f.last || '').slice(0, 4)) : ''}</span>`; }
      if (m.id === 'execution') return `<span class="t">${esc(r)}</span>`;
      return `<span class="t">${esc(r)}</span><span class="s">${rowM?.[i] ? fmt(rowM[i].n) + ' trades' : 'no trades'}</span>`;
    };
    const cellHtml = (c, ri, ci, margin) => {
      const v = c ? c[mk] : null;
      const nn = c ? (c.n ?? c.days ?? null) : null;
      const sub = !c ? 'none' : trade ? `n ${fmt(c.n)}` : m.id === 'research' ? `${fmt(c.n)} runs` : isCov ? (mk === 'days' ? `${kn(c.rows)} rows` : `${fmt(c.days)} d`) : (c.day ? c.day.slice(5) : 'week');
      const low = c && (c.low === true);
      const bg = margin ? '' : tint(v, MD.scale, max);
      const label = `${rows[ri] ?? 'all'} × ${ci < cols.length ? cols[ci].label : 'all'}: ${c ? MD.cell(v, c) + ', ' + sub : 'no records (missing, not zero)'}${low ? ', small sample' : ''}`;
      const inner = c ? `<b>${esc(MD.cell(v, c))}</b><small>${esc(sub)}${low ? ' · low' : ''}</small>${nn != null && maxN && !isCov ? `<i class="nb" style="width:${Math.max(4, Math.round(100 * Math.sqrt(Math.min(1, nn / maxN))))}%"></i>` : ''}`
        : '<b class="na">—</b><small>none</small>';
      const cls = `mx-cell${c ? '' : ' miss'}${low ? ' low' : ''}${margin ? ' mg' : ''}`;
      if (isCov) return `<span class="${cls}" data-c="${ci}" style="${bg ? '--bg:' + bg : ''}">${inner}</span>`;
      return `<button type="button" class="${cls}" data-r="${ri}" data-c="${ci}"${margin ? ` data-mg="${margin}"` : ''} style="${bg ? '--bg:' + bg : ''}" aria-label="${esc(label)}">${inner}</button>`;
    };
    let grid = '';
    if (isCov) grid += `<div class="mx-covhead" aria-hidden="true"><span class="sp"></span>${cols.map((c) => `<span class="mx-ch">${esc(c.label)}</span>`).join('')}</div>`;
    else if (!stack) grid += '<span class="mx-corner"></span>';
    if (!isCov) grid += cols.map((c) => `<span class="mx-ch">${esc(c.label)}</span>`).join('') + (trade ? '<span class="mx-ch mg">all</span>' : '');
    rows.forEach((r, ri) => {
      if (isCov) {
        grid += `<button type="button" class="mx-covrow" data-r="${ri}" aria-label="${esc(r)}: coverage by year"><span class="mx-rl">${lab(r, ri)}</span>${cells[ri].map((c, ci) => cellHtml(c, ri, ci)).join('')}</button>`;
        return;
      }
      grid += `<span class="mx-rl" data-row="${ri}">${lab(r, ri)}</span>` + cells[ri].map((c, ci) => cellHtml(c, ri, ci)).join('') + (trade ? cellHtml(rowM[ri], ri, cols.length, 'row') : '');
    });
    if (trade) grid += `<span class="mx-rl mg"><span class="t">all strategies</span></span>` + colM.map((c, ci) => cellHtml(c, rows.length, ci, 'col')).join('') + cellHtml(allM, rows.length, cols.length, 'all');
    panel.innerHTML = `
      <div class="mx-head"><h2>${icon('matrix')} ${esc(m.title)}</h2><p>${esc(m.sub || '')}</p></div>
      ${chips}
      <div class="mx-grid${stack ? ' stack' : ''}${isCov ? ' cov' : ''}" style="--cols:${ncols}" role="group" aria-label="${esc(m.title)}">${grid}</div>
      ${legend(m, MD, max, mk)}
      ${m.id === 'execution' ? `<p class="mx-line">${esc(m.line || '')}</p>` : ''}
      <p class="mx-caution">${esc(doc.caution)}</p>`;
    about.innerHTML = aboutHtml(m);
    panel.querySelectorAll('[data-p]').forEach((b) => b.onclick = () => { st.p = b.dataset.p; keep(); render(); });
    panel.querySelectorAll('[data-k]').forEach((b) => b.onclick = () => { if (trade) st.k.trade = b.dataset.k; else if (m.id === 'research') st.k.research = b.dataset.k; else st.k.coverage = b.dataset.k; keep(); render(); });
    mark();
  }
  const covMeta = (f) => (coverage?.files || []).find((x) => x.file === f);
  const shortFile = (f) => f.replace(/^data\//, '').replace(/\.csv$/, '').replace(/_/g, ' ');
  function legend(m, MD, max, mk) {
    const sc = MD.scale;
    const ends = sc === 'pf' ? ['PF 0.33', '1', '3+'] : sc === 'div' ? [MD.cell(-max), '0', MD.cell(max)] : sc === 'seq100' ? ['0%', '', '100%'] : sc === 'seqd' ? ['0 days', '', '260+'] : ['0', '', MD.cell(max)];
    const grad = sc === 'pf' || sc === 'div' ? 'linear-gradient(90deg, rgba(224,122,111,.55), rgba(224,122,111,.05) 48%, rgba(141,215,234,.05) 52%, rgba(141,215,234,.55))'
      : 'linear-gradient(90deg, rgba(141,215,234,.05), rgba(141,215,234,.55))';
    return `<div class="mx-legend" aria-label="Legend">
      <div class="lg"><span class="bar" style="background:${grad}"></span><span class="e"><span>${esc(ends[0])}</span><span>${esc(ends[1])}</span><span>${esc(ends[2])}</span></span></div>
      <div class="kk"><span class="mx-sw miss"></span>missing (no records, not zero)</div>
      ${m.id === 'coverage' || m.id === 'execution' ? '' : `<div class="kk"><span class="mx-sw low"></span>small sample (${m.id === 'research' ? 'under 5 runs' : 'under ' + doc.low + ' trades'})</div>`}
      ${m.id === 'regime' || m.id === 'session' || m.id === 'research' ? '<div class="kk"><span class="mx-sw nbs"></span>bar = sample size</div>' : ''}
    </div>`;
  }
  function aboutHtml(m) {
    const basis = (m.id === 'regime' || m.id === 'session') ? `<div class="rg-sec"><h4>Sizing basis ($)</h4><ul class="mx-basis">${Object.entries(doc.basis || {}).map(([k, v]) => `<li><b>${esc(k)}</b> ${esc(v)}</li>`).join('')}</ul></div>` : '';
    return `<h2>${icon('evidence')} How this matrix is made</h2>
      <div class="rg-sec"><h4>Unit</h4><p>${esc(m.unit || '')}</p></div>
      <div class="rg-sec"><h4>Calculation</h4><p>${esc(m.calc || '')}</p></div>
      <div class="rg-sec"><h4>Grouping</h4><p>${esc(m.how || '')}</p></div>
      ${basis}
      ${m.id === 'research' && m.built ? `<div class="rg-sec"><h4>Runs built</h4><p>${esc(m.built[0])} to ${esc(m.built[1])}</p></div>` : ''}
      ${m.id === 'execution' ? `<div class="rg-sec"><h4>Source</h4><p class="rg-path">${esc(m.src || '')} · made ${esc(m.made || '')}</p></div>` : ''}
      <p class="dp-src">${esc(doc.caution)}</p>`;
  }

  // ---------------------------------------------------------------------------------------------- the cell sheet
  function openSheet(html) {
    sheet.innerHTML = html;
    sheet.classList.add('open');
    sheet.scrollTop = 0;
    sheet.querySelector('.rg-close')?.addEventListener('click', closeSheet);
  }
  function closeSheet() { sheet.classList.remove('open'); panel.querySelectorAll('.sel').forEach((x) => x.classList.remove('sel')); picked = null; }
  addEventListener('keydown', (e) => { if (e.key === 'Escape') closeSheet(); });
  const top = (kicker, title, badge) => `<div class="rg-sheet-top"><div class="tt"><div class="dp-kicker">${esc(kicker)}</div><h3>${esc(title)}</h3>${badge || ''}</div>
      <button type="button" class="rg-close" aria-label="Close">${icon('close')}</button></div>`;
  const sec = (title, body) => (body ? `<div class="rg-sec"><h4>${esc(title)}</h4>${body}</div>` : '');
  const kv = (rows) => `<table class="rg-kv"><tbody>${rows.filter(Boolean).map(([k, v]) => `<tr><td>${esc(k)}</td>${v == null || v === '—' ? '<td class="na">not recorded</td>' : `<td>${esc(v)}</td>`}</tr>`).join('')}</tbody></table>`;
  function curve(rows) {   // cumulative $ of the cell's trades, in time order (real records; no smoothing)
    if (rows.length < 2) return '';
    const W = 320, H = 86, P = 4;
    let c = 0; const ys = rows.map((x) => (c += x.u));
    const lo = Math.min(0, ...ys), hi = Math.max(0, ...ys), sy = (v) => P + (H - 2 * P) * (1 - (v - lo) / Math.max(1, hi - lo));
    const pts = ys.map((v, i) => `${(P + (W - 2 * P) * i / (ys.length - 1)).toFixed(1)},${sy(v).toFixed(1)}`).join(' ');
    const end = ys[ys.length - 1];
    return `<figure class="mx-fig"><svg viewBox="0 0 ${W} ${H}" preserveAspectRatio="none" role="img" aria-label="Cumulative dollars of these ${rows.length} trades, ending ${sgn(end)}">
      <line x1="0" x2="${W}" y1="${sy(0).toFixed(1)}" y2="${sy(0).toFixed(1)}" class="z"/><polyline points="${pts}" class="${end >= 0 ? 'up' : 'dn'}"/></svg>
      <figcaption><span>${esc(rows[0].t.slice(0, 10))}</span><span>cumulative $ · ${esc(sgn(end))}</span><span>${esc(rows[rows.length - 1].t.slice(0, 10))}</span></figcaption></figure>`;
  }
  function tradeTable(rows, lim) {
    const head = '<thead><tr><th>Date (ET)</th><th>Side</th><th>R</th><th>$</th><th>Exit</th><th>VIX</th></tr></thead>';
    const body = rows.slice(0, lim).map((x) => `<tr><td>${esc(x.t)}</td><td>${esc(x.d || '')}</td><td>${esc(rr(x.r))}</td><td>${esc(sgn(Math.round(x.u)))}</td><td>${esc(x.x || '')}</td><td>${x.v == null ? '<span class="na">—</span>' : fmt(x.v, 1)}</td></tr>`).join('');
    return `<div class="mx-tscroll"><table class="rg-kv mx-trades">${head}<tbody>${body}</tbody></table></div>`;
  }
  const colsOf = (m) => m.cols.map((x) => (typeof x === 'string' ? { id: x, label: x } : x));
  function mark() {
    panel.querySelectorAll('.sel').forEach((x) => x.classList.remove('sel'));
    if (!picked || picked.m !== st.m) return;
    const el = st.m === 'coverage' ? panel.querySelector(`.mx-covrow[data-r="${picked.r}"]`) : panel.querySelector(`.mx-cell[data-r="${picked.r}"][data-c="${picked.c}"]`);
    el?.classList.add('sel');
  }
  // r = row index (a trade matrix's rows.length / null = every strategy); c = column index (cols.length = every column)
  function openCell(r, c) {
    const m = M.get(st.m), cols = colsOf(m), trade = m.id === 'regime' || m.id === 'session';
    if (r != null && r >= m.rows.length) r = null;
    picked = { m: st.m, r: r == null ? m.rows.length : r, c };
    mark();
    const u = new URL(location.href); u.searchParams.set('m', st.m); u.searchParams.set('row', r == null ? 'all' : String(m.rows[r]));
    u.searchParams.set('col', c >= 0 && c < cols.length ? String(cols[c].id) : 'all');
    if (trade) u.searchParams.set('p', st.p); else u.searchParams.delete('p');
    try { history.replaceState(null, '', u); } catch (e) { /* file:// */ }
    if (trade) return tradeCell(m, cols, r, c >= cols.length ? null : c);
    if (r == null) return;
    if (m.id === 'research') return researchCell(m, cols, r, c);
    if (m.id === 'execution') return execCell(m, cols, r, c);
    if (m.id === 'coverage') return covRow(m, cols, r, c);
  }
  function tradeCell(m, cols, r, c) {
    const per = doc.periods.find((p) => p.id === st.p)?.label || st.p;
    const s = m.rows[r], col = cols[c];
    const recs = doc.trades.filter((t) => inPer(t.t, st.p) && (s == null || t.s === s) && (col == null || t[m.key] === col.id));
    const a = agg(recs);
    const title = `${s ?? 'All strategies'} × ${col ? col.label : 'all ' + (m.id === 'regime' ? 'VIX bands' : 'sessions')}`;
    if (!a) {
      return openSheet(top(`${m.title} · ${per}`, title, '<span class="dp-badge">missing, not zero</span>')
        + sec('Sample', '<p>No trade is recorded in this cell for this period, so it has no value at all (it is not a zero result).</p>')
        + sec('Why it can be empty', `<p>${esc(m.how || '')}</p>`));
    }
    const srcs = s ? (doc.src || []).filter((f) => f.includes(SRCOF[s] || '\u0000')) : (doc.src || []).filter((f) => /wave1211/.test(f));
    const LIM = 40;
    openSheet(top(`${m.title} · ${per}`, title, a.low ? `<span class="dp-badge warn">small sample: ${fmt(a.n)} trades (under ${doc.low})</span>` : '')
      + sec('Sample', kv([['Trades (n)', fmt(a.n)], ['Dates', `${a.first} to ${a.last}`], ['Win %', TM.win.full(a.win)], ['Profit factor', TM.pf.full(a.pf)], ['Net $', sgn(a.net)], ['Average R', TM.avg_r.full(a.avg_r)]]))
      + curve(recs)
      + sec('Units', `<p>${esc(m.unit)}; $ after costs at each study's own size${s ? ': ' + esc(doc.basis?.[s] || '') : ' (sizes differ by strategy, so compare in R)'}.</p>`)
      + sec('Calculation', `<p>${esc(m.calc)}</p><p class="dp-src">${esc(m.how)}</p>`)
      + sec(`Records behind it (${fmt(recs.length)} trades)`, tradeTable(recs, LIM) + (recs.length > LIM ? `<button type="button" class="dp-btn rg-more" data-all="1">Show all ${fmt(recs.length)} trades</button>` : ''))
      + sec('Source files', srcs.map((f) => `<div class="rg-path">${esc(f)}</div>`).join(''))
      + `<div class="rg-sec rg-links">${s && MKT[s] ? `<a class="dp-btn" href="market.html?n=${encodeURIComponent(MKT[s])}">${esc(s)} in Market Intelligence</a>` : ''}${m.id === 'regime' && col ? `<a class="dp-btn" href="market.html?n=${encodeURIComponent('r:' + col.id)}">This regime in Market Intelligence</a>` : ''}</div>`
      + `<p class="dp-src">${esc(doc.caution)}</p>`);
    const all = sheet.querySelector('[data-all]');
    if (all) all.onclick = () => { all.previousElementSibling.outerHTML = tradeTable(recs, recs.length); all.remove(); };
  }
  function researchCell(m, cols, r, c) {
    const cell = m.cells[r][c], fam = m.rows[r], yr = cols[c];
    if (!cell) {
      return openSheet(top(`${m.title} · ${yr.label}`, fam, '<span class="dp-badge">missing, not zero</span>')
        + sec('Sample', `<p>No stored ${esc(fam)} run traded in ${esc(yr.label)}, so there is no value (not a zero).</p>`)
        + `<div class="rg-sec rg-links"><a class="dp-btn" href="genome.html?id=${encodeURIComponent('f:' + fam)}">${esc(fam)} in the Research Genome</a></div>`);
    }
    const ci = Object.fromEntries((m.rcols || ['id', 'trades', 'net', 'pf']).map((k, i) => [k, i]));
    const recs = cell.recs || [];
    const half = Math.ceil(Math.min(recs.length, cell.shown || recs.length) / 2);
    const lo = Math.min(0, ...recs.map((x) => x[ci.net])), hi = Math.max(0, ...recs.map((x) => x[ci.net]));
    const xp = (v) => 4 + 312 * (v - lo) / Math.max(1, hi - lo);
    const strip = recs.length ? `<figure class="mx-fig"><svg viewBox="0 0 320 34" role="img" aria-label="Net dollars of the ${recs.length} listed runs">
      <line x1="${xp(0).toFixed(1)}" x2="${xp(0).toFixed(1)}" y1="2" y2="32" class="z"/>${recs.map((x) => `<circle cx="${xp(x[ci.net]).toFixed(1)}" cy="17" r="3.2" class="${x[ci.net] >= 0 ? 'up' : 'dn'}"/>`).join('')}</svg>
      <figcaption><span>${esc(sgn(lo))}</span><span>net $ of each listed run in ${esc(yr.label)}</span><span>${esc(sgn(hi))}</span></figcaption></figure>` : '';
    const li = (x) => `<li><a href="genome.html?id=${encodeURIComponent(x[ci.id])}"><span class="grow">${esc(x[ci.id])}</span><span class="m">${fmt(x[ci.trades])} tr · ${esc(sgn(x[ci.net]))} · PF ${x[ci.pf] == null ? '—' : fmt(x[ci.pf], 2)}</span></a></li>`;
    const listed = recs.length < cell.n ? `${fmt(recs.length)} of ${fmt(cell.n)} runs listed (the ${fmt(half)} strongest and the weakest by net $); every run is in the Research Genome.` : `all ${fmt(cell.n)} runs listed.`;
    openSheet(top(`${m.title} · ${yr.label}`, fam, cell.low ? `<span class="dp-badge warn">small sample: ${fmt(cell.n)} runs (under 5)</span>` : '')
      + sec('Sample', kv([['Runs with trades that year (n)', fmt(cell.n)], ['Median PF of those runs', cell.med_pf == null ? null : fmt(cell.med_pf, 2)], ['Runs net > 0', cell.pos == null ? null : fmt(cell.pos, 1) + '%'], ['Trades across those runs', fmt(cell.trades)], ['Market year', yr.label]]))
      + strip
      + sec('Units', `<p>${esc(m.unit)} (stored backtests); $ after costs, each run at its own size.</p>`)
      + sec('Calculation', `<p>${esc(m.calc)}</p><p class="dp-src">${esc(m.how)}</p>`)
      + sec('Records behind it', `<p class="dp-src" style="margin:0 0 4px">${esc(listed)}</p><ul class="rg-list">${recs.slice(0, half).map(li).join('')}</ul>${recs.length > half ? `<p class="dp-src" style="margin:8px 0 4px">Weakest</p><ul class="rg-list">${recs.slice(half).map(li).join('')}</ul>` : ''}`)
      + sec('Source', `<div class="rg-path">research/runs/&lt;id&gt;.json (years block)</div>`)
      + `<div class="rg-sec rg-links"><a class="dp-btn" href="genome.html?id=${encodeURIComponent('f:' + fam)}">${esc(fam)} in the Research Genome</a><a class="dp-btn" href="evidence.html?q=${encodeURIComponent(fam)}">Claims about it</a></div>`
      + `<p class="dp-src">${esc(doc.caution)} A good year for many variants of an idea is not proof the idea will keep working.</p>`);
  }
  function execCell(m, cols, r, c) {
    const cell = m.cells[r][c], b = m.rows[r], col = cols[c], T = m.totals || {};
    openSheet(top(`${m.title} · ${col.label}`, b, cell ? '' : '<span class="dp-badge">missing, not zero</span>')
      + sec('Value', cell ? kv([['$ live − backtest', sgn(cell.usd)], cell.day ? ['Day', cell.day] : null, ['Column', col.label]]) : `<p>No ${esc(b)} amount is published for "${esc(col.label)}", so the cell is empty (not $0).</p>`)
      + sec('This week (published)', kv([['Net vs backtest', sgn(T.week_net)], ['Leaked', sgn(T.week_leaked)], ['Came the other way', sgn(T.week_windfall)]]))
      + sec('Since live (published)', kv([['Net vs backtest', sgn(T.live_net)], ['Leaked', sgn(T.live_leaked)], ['Came the other way', sgn(T.live_windfall)]]))
      + sec('What the site says', `<p>${esc(m.line || '')}</p>`)
      + sec('Calculation', `<p>${esc(m.calc)} Method: ${esc(m.method || '')}</p><p class="dp-src">${esc(m.how)}</p>`)
      + sec('Source', `<div class="rg-path">${esc(m.src || '')} · made ${esc(m.made || '')}</div>`)
      + '<p class="dp-src">A positive amount means the live trade did better than its backtest: luck, not a plan. Per-trade fills are private and are never shown here.</p>');
  }
  function covRow(m, cols, r, c) {
    const f = m.rows[r], meta = covMeta(f) || {}, row = m.cells[r];
    const mx = Math.max(1, ...row.map((x) => (x ? x.days : 0)));
    const bars = `<figure class="mx-fig"><div class="mx-bars">${row.map((x, i) => `<div class="b${i === c ? ' on' : ''}"><i style="height:${x ? Math.max(3, Math.round(56 * x.days / mx)) : 0}px"></i><span>${esc(cols[i].label)}</span></div>`).join('')}</div>
      <figcaption><span>days with data per year</span></figcaption></figure>`;
    const tbl = `<table class="rg-kv"><thead><tr><th>Year</th><th>Days</th><th>Rows</th><th>First</th><th>Last</th></tr></thead><tbody>${row.map((x, i) => `<tr${i === c ? ' class="on"' : ''}><td>${esc(cols[i].label)}</td>${x ? `<td>${fmt(x.days)}</td><td>${fmt(x.rows)}</td><td>${esc(x.first)}</td><td>${esc(x.last)}</td>` : '<td class="na" colspan="4">no rows (missing)</td>'}</tr>`).join('')}</tbody></table>`;
    openSheet(top(`${m.title}`, f, meta.kind ? `<span class="dp-badge">${esc(meta.kind)}</span>` : '')
      + sec('File', kv([['Source', meta.source || null], ['First row', meta.first || null], ['Last row', meta.last || null], ['Rows', meta.rows == null ? null : fmt(meta.rows)], ['Columns', (meta.cols || []).join(', ') || null]]))
      + bars + sec('By year', tbl)
      + sec('Calculation', `<p>${esc(m.calc)}</p><p class="dp-src">${esc(m.how)}</p>`)
      + '<p class="dp-src">Only dates and counts are read; no price, volume or bar from the file is published.</p>');
  }

  // ---------------------------------------------------------------------------------------------- events + start
  document.querySelector('.mx-tabs').addEventListener('click', (e) => {
    const b = e.target.closest('[data-m]'); if (!b) return;
    st.m = b.dataset.m; keep(); closeSheet(); render();
    const u = new URL(location.href); ['row', 'col', 'p'].forEach((k) => u.searchParams.delete(k)); u.searchParams.set('m', st.m);
    try { history.replaceState(null, '', u); } catch (err) { /* file:// */ }
  });
  panel.addEventListener('click', (e) => {
    const b = e.target.closest('.mx-cell[data-r], .mx-covrow');
    if (!b) return;
    if (b.classList.contains('mx-covrow')) { const sp = e.target.closest('[data-c]'); openCell(+b.dataset.r, sp ? +sp.dataset.c : -1); return; }
    openCell(+b.dataset.r, +b.dataset.c);
  });
  let lastW = 0;
  new ResizeObserver(() => { const w = panel.clientWidth; if (Math.abs(w - lastW) > 2) { lastW = w; render(); } }).observe(panel);
  render();
  // deep link: ?m=<matrix>&row=<row label | all>&col=<col id | all>&p=<period>
  if (q.get('row') || q.get('col')) {
    const m = M.get(st.m), cols = colsOf(m);
    const r = q.get('row') === 'all' || !q.get('row') ? null : m.rows.indexOf(q.get('row'));
    const c = q.get('col') === 'all' || !q.get('col') ? (m.id === 'coverage' ? -1 : cols.length) : cols.findIndex((x) => String(x.id) === q.get('col'));
    if ((r == null || r >= 0) && (c >= 0 || m.id === 'coverage')) openCell(r, c);
  }
  ready = true;
  window.DP_MATRIX = { ready: () => ready, state: () => ({ ...st, picked }), open: (m, r, c) => { st.m = m; render(); openCell(r, c); return sheet.classList.contains('open'); }, agg };
}
