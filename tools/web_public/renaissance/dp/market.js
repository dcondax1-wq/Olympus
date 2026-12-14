// Market Intelligence (dp-research 2026-12-14, docs/DATAPORT.md). One connected flow from dp/data/market.json (tools/dp/market_build.py):
// futures + inputs -> liquidity events LIT swept -> VIX regimes -> strategies -> how the trades ended (+ the published live-vs-backtest
// aggregate). Ribbon widths = trade counts in the WAVE 1211 backtest ledgers; a node's size = its own trade count (inputs without a
// count are drawn as rings). No dealer positioning is inferred; GEX appears only as the real file's numbers, as an association.
import { mountShell, load, esc, fmt, usd, icon, h, sourceLine } from './dpshell.js?v=1';

const { main } = mountShell({ id: 'market' });
const sgn = (v) => (v == null ? '—' : (v > 0 ? '+' : '') + usd(v));
const SHORT = { 'i:NQ': 'NQ', 'i:MNQ': 'MNQ', 'i:ES': 'ES', 'i:VIX': 'VIX · VXN', 'i:GEX': 'GEX · DIX', 'l:buildup': 'Equal H/L', 'l:asia': 'Asia', 'l:london': 'London',
  'l:ny': 'NY', 'l:prior': 'Prior D/W/M', 'l:gaps': 'Gaps', 'r:lt15': 'VIX < 15', 'r:15_20': 'VIX 15–20', 'r:20_25': 'VIX 20–25', 'r:ge25': 'VIX 25+', 's:LIT': 'LIT',
  's:ATLAS EMA': 'ATLAS EMA', 's:ATLAS MACD': 'ATLAS MACD', 's:ATLAS NY reclaim': 'ATLAS NY', 'o:target': 'Target', 'o:stop': 'Stop', 'o:be': 'Breakeven',
  'o:time': 'Time / EOD', 'o:live': 'Live vs BT' };
const STC = { live: '#d8f8ff', tested: '#8dd7ea', rejected: '#e07a6f', insufficient: '#e0b45a' };

let ready = false;
const doc = await load('market');
if (!doc || !Array.isArray(doc.nodes) || !doc.nodes.length) {
  main.append(h('div', { class: 'dp-empty' }, 'The Market Intelligence file (dp/data/market.json) is missing or empty. It is written by <code>tools/dp/market_build.py</code> from the WAVE 1211 ledgers, research/lab/backtest_live.json, data/ and trading/leaks.json; nothing is shown until it exists.'));
  window.DP_MARKET = { ready: () => true, empty: true };
} else {
  build();
}

function build() {
  const byId = new Map(doc.nodes.map((n) => [n.id, n]));
  const cols = doc.columns || [];
  const colIx = new Map(cols.map((c, i) => [c.id, i]));
  const links = doc.links.filter((l) => byId.has(l.a) && byId.has(l.b));
  const maxL = Math.max(1, ...links.map((l) => l.n || 0));
  const maxS = Math.max(1, ...doc.nodes.map((n) => n.stats?.n || 0));
  const NS = 'http://www.w3.org/2000/svg';

  const lit = byId.get('s:LIT')?.stats || {};
  const levels = doc.nodes.filter((n) => n.col === 'liq').flatMap((n) => (n.levels || []).map((x) => ({ ...x, grp: n.id, glabel: n.label })));
  main.insertAdjacentHTML('beforeend', `
    <div class="rg-strip" role="list">
      <div class="rg-stat" role="listitem"><b>${fmt(doc.lit_trades)}</b><span>LIT trades read</span></div>
      <div class="rg-stat" role="listitem"><b>${fmt(levels.length)}</b><span>swept level kinds</span></div>
      <div class="rg-stat" role="listitem"><b>${fmt(doc.nodes.filter((n) => n.col === 'str').length)}</b><span>strategies</span></div>
      <div class="rg-stat" role="listitem"><b>${fmt(links.length)}</b><span>links</span></div>
    </div>
    <div class="mk-layout">
      <section class="mk-stage" id="mkstage" aria-label="Market flow: futures to liquidity events to regimes to strategies to outcomes">
        <svg id="mksvg" role="group" aria-label="Market flow"></svg>
        <div class="rg-sel" id="mksel"></div>
      </section>
      <p class="rg-hint">Ribbon width = backtest trades on that path (costs in); a node's size = its own trades; rings have no trade count. Tap a node.</p>
      <div class="mk-side">
        <section class="dp-panel" id="mklev"></section>
        <section class="dp-panel" id="mkgex"></section>
        <section class="dp-panel" id="mksmt"></section>
        <section class="dp-panel" id="mklive"></section>
      </div>
    </div>
    <p class="mx-caution">${esc(doc.caution || '')} ${esc(doc.how || '')}</p>
    ${sourceLine(doc.src, doc.asof)}`);
  const sheet = h('aside', { class: 'dp-sheet rg-sheet', role: 'dialog', 'aria-modal': 'false', 'aria-label': 'Node details', tabindex: '-1' });
  document.body.append(sheet);
  const $ = (id) => document.getElementById(id);
  const stage = $('mkstage'), svg = $('mksvg');
  let sel = null, P = new Map(), vert = true;

  // ---------------------------------------------------------------------------------------------- the flow (stable positions)
  function layout() {
    const W = stage.clientWidth;
    vert = W < 640;
    const byCol = cols.map((c) => doc.nodes.filter((n) => n.col === c.id));
    P = new Map();
    let H;
    if (vert) {
      const band = 124, top = 30;
      H = top + band * (cols.length - 1) + 64;
      byCol.forEach((ns, ci) => {
        const sp = (W - 16) / ns.length;
        ns.forEach((n, i) => P.set(n.id, { x: 8 + sp * (i + 0.5), y: top + ci * band, sp }));
      });
    } else {
      H = 560;
      const padL = 40, padR = 90, colW = (W - padL - padR) / (cols.length - 1);
      byCol.forEach((ns, ci) => {
        const sp = (H - 70) / ns.length;
        ns.forEach((n, i) => P.set(n.id, { x: padL + ci * colW, y: 44 + sp * (i + 0.5), sp, colW }));
      });
    }
    return { W, H };
  }
  const rad = (n) => (n.stats?.n ? 3.5 + 9 * Math.sqrt(n.stats.n / maxS) : 7);
  function wrap(s, max) {
    const words = s.split(' '), out = [''];
    for (const w of words) { const cur = out[out.length - 1]; if (cur && (cur + ' ' + w).length > max && out.length < 2) out.push(w); else out[out.length - 1] = cur ? cur + ' ' + w : w; }
    return out;
  }
  function draw() {
    const { W, H } = layout();
    svg.setAttribute('viewBox', `0 0 ${W} ${H}`);
    svg.setAttribute('width', W); svg.setAttribute('height', H);
    stage.style.height = H + 'px';
    const hot = new Set();
    if (sel) { hot.add(sel); for (const l of links) if (l.a === sel || l.b === sel) { hot.add(l.a); hot.add(l.b); } }
    let s = '';
    // band / column titles
    cols.forEach((c, ci) => {
      const any = doc.nodes.find((n) => n.col === c.id); if (!any) return;
      const p = P.get(any.id);
      s += vert ? `<text class="mk-band" x="10" y="${p.y - 18}">${esc(c.label.toUpperCase())}</text>`
        : `<text class="mk-band" x="${ci === 0 ? 8 : p.x}" y="18" text-anchor="${ci === 0 ? 'start' : 'middle'}">${esc(c.label.toUpperCase())}</text>`;
    });
    // where each node's label block ends (vertical: ribbons leave below the label, never through it)
    const foot = new Map();
    for (const n of doc.nodes) {
      const p = P.get(n.id), r = rad(n);
      const lines = vert ? wrap(SHORT[n.id] || n.label, Math.max(6, Math.floor(p.sp / 6.2))).length : 1;
      foot.set(n.id, vert ? p.y + r + 13 + (lines - 1) * 12 + 14 : p.y);
    }
    // ribbons
    s += '<g class="mk-links">';
    for (const l of links) {
      const a = P.get(l.a), b = P.get(l.b), na = byId.get(l.a), nb = byId.get(l.b);
      const skip = Math.abs(colIx.get(na.col) - colIx.get(nb.col)) > 1;
      const priv = !l.n;
      const w = priv ? 1 : Math.min(skip ? 2.5 : 99, Math.max(0.7, 11 * Math.sqrt(l.n / maxL)));
      let d;
      if (vert) { const y1 = foot.get(l.a), y2 = b.y - rad(nb) - 2, my = (y1 + y2) / 2; d = `M${a.x.toFixed(1)},${y1.toFixed(1)} C${a.x.toFixed(1)},${my.toFixed(1)} ${b.x.toFixed(1)},${my.toFixed(1)} ${b.x.toFixed(1)},${y2.toFixed(1)}`; }
      else { const x1 = a.x + rad(na), x2 = b.x - rad(nb), mx = (x1 + x2) / 2; d = `M${x1.toFixed(1)},${a.y.toFixed(1)} C${mx.toFixed(1)},${a.y.toFixed(1)} ${mx.toFixed(1)},${b.y.toFixed(1)} ${x2.toFixed(1)},${b.y.toFixed(1)}`; }
      const on = sel && (l.a === sel || l.b === sel), off = sel && !on;
      const cls = `${l.net != null && l.net < 0 ? 'neg' : 'pos'}${skip ? ' skip' : ''}${priv ? ' priv' : ''}${on ? ' on' : ''}${off ? ' off' : ''}`;
      s += `<path d="${d}" class="${cls}" style="stroke-width:${w.toFixed(2)}px"><title>${esc(na.label)} → ${esc(nb.label)}: ${priv ? esc(l.kind) : fmt(l.n) + ' ' + esc(l.kind)}${l.net != null ? ', net ' + esc(sgn(l.net)) : ''}</title></path>`;
    }
    s += '</g>';
    // nodes
    for (const n of doc.nodes) {
      const p = P.get(n.id), r = rad(n), on = n.id === sel, dim = sel && !hot.has(n.id);
      const lab = SHORT[n.id] || n.label;
      const lines = vert ? wrap(lab, Math.max(6, Math.floor(p.sp / 6.2))) : [lab];
      const hw = vert ? Math.max(44, Math.min(p.sp - 2, 90)) : Math.max(44, Math.min(p.colW - 30, 116)), hh = vert ? 58 : 44;
      const hx = vert ? p.x - hw / 2 : (colIx.get(n.col) === cols.length - 1 ? p.x - hw + 22 : p.x - 22), hy = vert ? p.y - 16 : p.y - 22;
      const cnt = n.stats?.n != null ? fmt(n.stats.n) : n.col === 'fut' ? (n.files?.length ? n.files.length + ' file' + (n.files.length > 1 ? 's' : '') : '') : n.live ? 'aggregate' : '';
      const last = colIx.get(n.col) === cols.length - 1;
      const tx = vert ? p.x : last ? p.x - r - 6 : p.x + r + 6, anchor = vert ? 'middle' : last ? 'end' : 'start';
      const ty = vert ? p.y + r + 13 : p.y + 4;
      s += `<g class="mk-node${on ? ' on' : ''}${dim ? ' dim' : ''}${n.stats?.n ? '' : ' ring'}${n.stats?.low ? ' low' : ''}" data-id="${esc(n.id)}" role="button" tabindex="0" aria-label="${esc(n.label)}${cnt ? ': ' + esc(cnt) + (n.stats?.n ? ' trades' : '') : ''}">
        <rect class="hit" x="${hx.toFixed(1)}" y="${hy.toFixed(1)}" width="${hw}" height="${hh}" rx="8"/>
        ${on ? `<circle class="halo" cx="${p.x.toFixed(1)}" cy="${p.y.toFixed(1)}" r="${(r + 7).toFixed(1)}"/>` : ''}
        <circle class="dot" cx="${p.x.toFixed(1)}" cy="${p.y.toFixed(1)}" r="${r.toFixed(1)}"/>
        <text class="lab" x="${tx.toFixed(1)}" y="${ty.toFixed(1)}" text-anchor="${anchor}">${lines.map((t, i) => `<tspan x="${tx.toFixed(1)}" dy="${i ? 12 : 0}">${esc(t)}</tspan>`).join('')}</text>
        ${cnt ? `<text class="cnt" x="${tx.toFixed(1)}" y="${(vert ? ty + lines.length * 12 : ty + 13).toFixed(1)}" text-anchor="${anchor}">${esc(cnt)}</text>` : ''}
      </g>`;
    }
    svg.innerHTML = s;
    $('mksel').textContent = sel ? byId.get(sel).label : '';
  }

  // ---------------------------------------------------------------------------------------------- side panels (real numbers)
  const pfBar = (pf) => {   // PF on a log axis around 1 (0.25 .. 4)
    if (pf == null) return '<span class="mk-pf na">no losing trade</span>';
    const t = Math.max(-1, Math.min(1, Math.log(Math.max(pf, 0.05)) / Math.log(4)));
    const w = Math.abs(t) * 50;
    return `<span class="mk-pf"><i class="${t >= 0 ? 'up' : 'dn'}" style="${t >= 0 ? 'left:50%' : `left:${(50 - w).toFixed(1)}%`};width:${Math.max(1, w).toFixed(1)}%"></i></span>`;
  };
  function panels() {
    const lv = [...levels].sort((a, b) => b.n - a.n);
    $('mklev').innerHTML = `<h2>${icon('market')} Liquidity events LIT swept</h2>
      <p class="mk-note">Each row = trades whose entry swept that level first (a trade can sweep several). PF bar: left of the centre line = lost money, right = made money (log scale).</p>
      <ul class="mk-rows">${lv.map((x) => `<li><button type="button" data-node="${esc(x.grp)}" data-lev="${esc(x.code)}" aria-label="${esc(x.name)}: ${fmt(x.n)} trades, PF ${x.pf == null ? 'none' : fmt(x.pf, 2)}">
        <span class="nm"><b>${esc(x.name)}</b><small>${esc(SHORT[x.grp] || x.glabel)} · ${fmt(x.n)} trades${x.low ? ' · small sample' : ''}</small></span>
        ${pfBar(x.pf)}<span class="v"><b>${x.pf == null ? '—' : fmt(x.pf, 2)}</b><small>${esc(sgn(x.net))}</small></span></button></li>`).join('')}</ul>`;
    const g = doc.gex;
    $('mkgex').innerHTML = g ? `<h2>${icon('matrix')} GEX thirds (from the real file)</h2>
      <p class="mk-note">${esc(g.how || '')}</p>
      <div class="mk-thirds">${g.buckets.map((b, i) => `<div class="mk-third${b.low ? ' low' : ''}"><span class="k">${esc(b.label)}</span><b>${b.pf == null ? '—' : 'PF ' + fmt(b.pf, 2)}</b>
        <span>${fmt(b.n)} trades · ${esc(sgn(b.net))}</span><span class="r">${i === 0 ? 'GEX < ' + fmt(g.cut_low, 2) : i === 2 ? 'GEX > ' + fmt(g.cut_high, 2) : fmt(g.cut_low, 2) + '–' + fmt(g.cut_high, 2)}</span></div>`).join('')}</div>
      <p class="dp-src">${esc(g.unit || '')} · ${esc(g.file || '')} ${esc(g.first || '')} to ${esc(g.last || '')} · ${fmt(g.matched)} LIT trades matched${g.unmatched ? ', ' + fmt(g.unmatched) + ' not' : ''}.</p>`
      : '<h2>GEX</h2><div class="dp-empty">No GEX file is in data/, so nothing is shown (never estimated).</div>';
    const m = doc.smt;
    $('mksmt').innerHTML = m ? `<h2>${icon('market')} ES / NQ divergence at the sweep</h2>
      <p class="mk-note">${esc(m.how || '')}</p>
      <ul class="mk-rows">${m.rows.map((x) => `<li><div class="mk-static"><span class="nm"><b>${esc(x.label)}</b><small>${fmt(x.n)} trades · ${esc(x.first)} to ${esc(x.last)}${x.low ? ' · small sample' : ''}</small></span>
        ${pfBar(x.pf)}<span class="v"><b>${x.pf == null ? '—' : fmt(x.pf, 2)}</b><small>${esc(sgn(x.net))}</small></span></div></li>`).join('')}</ul>
      <p class="dp-src">Counted from ${esc(m.from)} (the first ES bar in data/). An association in past trades, not proof.</p>` : '';
    const L = byId.get('o:live')?.live;
    $('mklive').innerHTML = L ? `<h2>${icon('evidence')} Live vs backtest (published aggregate)</h2>
      <p class="mk-note">${esc(L.line || '')}</p>
      <table class="rg-kv"><thead><tr><th>Bucket</th><th>${esc(L.week || 'this week')}</th></tr></thead><tbody>${L.buckets.map((b) => `<tr><td>${esc(b.bucket)}</td>${b.week == null ? '<td class="na">none recorded</td>' : `<td>${esc(sgn(b.week))}</td>`}</tr>`).join('')}</tbody></table>
      <table class="rg-kv" style="margin-top:6px"><tbody><tr><td>Since live: net vs backtest</td><td>${esc(sgn(L.live_net))}</td></tr><tr><td>Since live: leaked</td><td>${esc(sgn(L.live_leaked))}</td></tr><tr><td>Since live: came the other way</td><td>${esc(sgn(L.live_windfall))}</td></tr></tbody></table>
      <p class="dp-src">trading/leaks.json · made ${esc(L.made || '')}. Per-trade live fills are private and never shown.</p>` : '';
  }

  // ---------------------------------------------------------------------------------------------- the node sheet
  const top = (kicker, title, badge) => `<div class="rg-sheet-top"><div class="tt"><div class="dp-kicker">${esc(kicker)}</div><h3>${esc(title)}</h3>${badge || ''}</div>
      <button type="button" class="rg-close" aria-label="Close">${icon('close')}</button></div>`;
  const sec = (title, body) => (body ? `<div class="rg-sec"><h4>${esc(title)}</h4>${body}</div>` : '');
  const statKv = (x) => `<table class="rg-kv"><tbody>
      <tr><td>Trades (n)</td><td>${fmt(x.n)}</td></tr><tr><td>Dates</td><td>${esc(x.first)} to ${esc(x.last)}</td></tr>
      <tr><td>Win %</td><td>${x.win == null ? '—' : fmt(x.win, 1) + '%'}</td></tr><tr><td>Profit factor</td><td>${x.pf == null ? (x.n ? 'no losing trade' : '—') : fmt(x.pf, 2)}</td></tr>
      <tr><td>Net $</td><td>${esc(sgn(x.net))}</td></tr><tr><td>Average R</td><td>${x.avg_r == null ? '—' : (x.avg_r > 0 ? '+' : '') + fmt(x.avg_r, 3) + ' R'}</td></tr></tbody></table>`;
  function openNode(id, lev) {
    const n = byId.get(id); if (!n) return;
    sel = id; draw();
    const u = new URL(location.href); u.searchParams.set('n', id); try { history.replaceState(null, '', u); } catch (e) { /* file:// */ }
    const col = cols.find((c) => c.id === n.col)?.label || '';
    const ins = links.filter((l) => l.b === id), outs = links.filter((l) => l.a === id);
    const lk = (l, other) => `<li><button type="button" data-node="${esc(other)}"><span class="grow">${esc(byId.get(other).label)}</span><span class="m">${l.n ? fmt(l.n) + ' · ' : ''}${esc(l.kind)}${l.net != null ? ' · ' + esc(sgn(l.net)) : ''}</span></button></li>`;
    const conn = (ins.length ? `<p class="dp-src" style="margin:0">From</p><ul class="rg-list">${ins.map((l) => lk(l, l.a)).join('')}</ul>` : '') + (outs.length ? `<p class="dp-src" style="margin:6px 0 0">To</p><ul class="rg-list">${outs.map((l) => lk(l, l.b)).join('')}</ul>` : '');
    const levT = n.levels ? `<div class="mx-tscroll"><table class="rg-kv"><thead><tr><th>Level</th><th>n</th><th>PF</th><th>Net $</th><th>Win %</th></tr></thead><tbody>${n.levels.map((x) => `<tr${x.code === lev ? ' class="on"' : ''}><td>${esc(x.name)}${x.low ? ' <span class="dp-badge warn">low</span>' : ''}</td><td>${fmt(x.n)}</td><td>${x.pf == null ? '—' : fmt(x.pf, 2)}</td><td>${esc(sgn(x.net))}</td><td>${fmt(x.win, 1)}</td></tr>`).join('')}</tbody></table></div><p class="dp-src">Level names and codes from research/lab/backtest_live.json; trades from the LIT ledgers.</p>` : '';
    const files = n.files ? `<ul class="rg-list">${n.files.map((f) => `<li><a href="matrix.html?m=coverage&row=${encodeURIComponent(f.file)}"><span class="grow">${esc(f.file)}</span><span class="m">${esc(f.first)} → ${esc(f.last)} · ${fmt(f.rows)} rows</span></a></li>`).join('')}</ul><p class="dp-src">Coverage only (first column of each file); no price or bar is published.</p>` : '';
    const R = n.research;
    const res = R ? `<div class="mk-by">${Object.entries(R.by || {}).map(([k, v]) => `<span><i style="background:${STC[k]}"></i>${esc(k)} ${fmt(v)}</span>`).join('')}</div>
      <ul class="rg-list">${(R.top || []).map((x) => `<li><a href="genome.html?id=${encodeURIComponent(x.id)}"><span class="dot" style="width:8px;height:8px;border-radius:50%;flex:none;background:${STC[x.st] || '#8dd7ea'}"></span><span class="grow">${esc(x.text)}</span><span class="m">${esc(x.date || '')}</span></a></li>`).join('')}</ul>
      <p class="dp-src">${fmt(R.n)} Research Genome hypotheses mention it (word match, newest first); a mention is not a result.</p>` : '';
    const L = n.live;
    const live = L ? `<table class="rg-kv"><tbody>${L.buckets.map((b) => `<tr><td>${esc(b.bucket)}</td>${b.week == null ? '<td class="na">none recorded</td>' : `<td>${esc(sgn(b.week))}</td>`}</tr>`).join('')}
      <tr><td>Since live: net vs backtest</td><td>${esc(sgn(L.live_net))}</td></tr></tbody></table><p class="dp-src">${esc(L.line || '')}</p>` : '';
    const mx = n.col === 'reg' ? `<a class="dp-btn" href="matrix.html?m=regime&row=all&col=${encodeURIComponent(id.slice(2))}">This regime in the Matrix</a>`
      : n.col === 'str' ? `<a class="dp-btn" href="matrix.html?m=regime&row=${encodeURIComponent(n.label)}&col=all">${esc(n.label)} in the Matrix</a>` : '';
    sheet.innerHTML = top(col, n.label, n.stats?.low ? '<span class="dp-badge warn">small sample</span>' : '')
      + (n.sub ? `<p class="mk-sub">${esc(n.sub)}</p>` : '')
      + sec('Backtest trades through it', n.stats ? statKv(n.stats) : '')
      + sec('Levels in this group', levT)
      + sec('Files (futures data only)', files)
      + sec('Published live aggregate', live)
      + sec('Connections', conn)
      + sec('Research on it', res)
      + (mx ? `<div class="rg-sec rg-links">${mx}</div>` : '')
      + `<p class="dp-src">${esc(doc.caution || '')}</p>`;
    sheet.classList.add('open'); sheet.scrollTop = 0;
    sheet.querySelector('.rg-close').onclick = closeSheet;
  }
  function closeSheet() { sheet.classList.remove('open'); sel = null; draw(); const u = new URL(location.href); u.searchParams.delete('n'); try { history.replaceState(null, '', u); } catch (e) { /* */ } }
  addEventListener('keydown', (e) => { if (e.key === 'Escape') closeSheet(); });
  svg.addEventListener('click', (e) => { const g = e.target.closest('.mk-node'); if (g) openNode(g.dataset.id); });
  svg.addEventListener('keydown', (e) => { const g = e.target.closest('.mk-node'); if (g && (e.key === 'Enter' || e.key === ' ')) { e.preventDefault(); openNode(g.dataset.id); } });
  main.addEventListener('click', (e) => { const b = e.target.closest('[data-node]'); if (b && !sheet.contains(b)) openNode(b.dataset.node, b.dataset.lev); });
  sheet.addEventListener('click', (e) => { const b = e.target.closest('[data-node]'); if (b) openNode(b.dataset.node); });

  let lastW = 0;
  new ResizeObserver(() => { const w = stage.clientWidth; if (Math.abs(w - lastW) > 2) { lastW = w; draw(); } }).observe(stage);
  draw(); panels();
  const want = new URLSearchParams(location.search).get('n');
  if (want && byId.has(want)) openNode(want);
  ready = true;
  window.DP_MARKET = { ready: () => ready, open: (id) => { openNode(id); return sheet.classList.contains('open'); }, nodes: () => doc.nodes.length, links: () => links.length, vertical: () => vert };
}
