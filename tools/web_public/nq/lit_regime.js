// LIT regime meter card (team-droughtcard 2026-11-28). Mounts into #litRegime; reads lit_regime.json (tools/lit_regime.py, nightly).
// Used by strat.html?s=lit and trading_home.html. Plain words, OLYMPUS NIGHT, 390 px first, text >= 12 px.
(function () {
  var CSS = '.lrm{background:#16131e;border:1px solid #3e255e;border-radius:14px;padding:14px 16px;margin:12px 0;color:#f2eefb;box-shadow:0 0 18px rgba(157,89,238,.18);font:14px/1.45 system-ui,sans-serif}' +
    '.lrm h2{font-size:16px;margin:0 0 4px;color:#f1c14b}.lrm .lrs{font-size:12px;color:#b9aed0;margin:0 0 10px}' +
    '.lrm .lrg{display:grid;grid-template-columns:1fr;gap:10px}@media(min-width:520px){.lrm .lrg{grid-template-columns:repeat(3,1fr)}}' +
    '.lrm .lrt{background:#000;border:1px solid #4d2e76;border-radius:10px;padding:10px 12px}.lrm .lrt b{display:block;font-size:22px;color:#f1c14b}' +
    '.lrm .lrt.ok b{color:#77db89}.lrm .lrt span{font-size:12px;color:#b9aed0}.lrm .lrbar{height:8px;border-radius:4px;background:#2a2238;margin:6px 0 2px;overflow:hidden}' +
    '.lrm .lrbar i{display:block;height:100%;background:#9d59ee}.lrm .lrl{margin:12px 0 0;font-size:14px;color:#f2eefb}.lrm svg{display:block;width:100%;height:44px;margin-top:8px}';
  function el(t, c, x) { var e = document.createElement(t); if (c) e.className = c; if (x != null) e.textContent = x; return e; }
  function tile(big, small, ok, pct) {
    var t = el('div', 'lrt' + (ok ? ' ok' : '')); t.appendChild(el('b', '', big));
    if (pct != null) { var b = el('div', 'lrbar'), i = el('i'); i.style.width = Math.max(2, Math.min(100, pct)) + '%'; b.appendChild(i); t.appendChild(b); }
    t.appendChild(el('span', '', small)); return t;
  }
  function spark(series, normal) {
    var ns = 'http://www.w3.org/2000/svg', s = document.createElementNS(ns, 'svg'), W = 300, H = 44, mx = Math.max.apply(null, series.map(function (p) { return p[1]; }).concat([normal * 1.2]));
    s.setAttribute('viewBox', '0 0 ' + W + ' ' + H); s.setAttribute('preserveAspectRatio', 'none'); s.setAttribute('role', 'img'); s.setAttribute('aria-label', 'Daily 5 minute ATR, last 20 sessions');
    var y = function (v) { return (H - 3 - (v / mx) * (H - 6)).toFixed(1); };
    var l = document.createElementNS(ns, 'line'); l.setAttribute('x1', 0); l.setAttribute('x2', W); l.setAttribute('y1', y(normal)); l.setAttribute('y2', y(normal)); l.setAttribute('stroke', '#77db89'); l.setAttribute('stroke-dasharray', '4 3'); s.appendChild(l);
    var p = document.createElementNS(ns, 'polyline'); p.setAttribute('fill', 'none'); p.setAttribute('stroke', '#f1c14b'); p.setAttribute('stroke-width', 2);
    p.setAttribute('points', series.map(function (q, i) { return (i * W / Math.max(series.length - 1, 1)).toFixed(1) + ',' + y(q[1]); }).join(' ')); s.appendChild(p); return s;
  }
  function render(host, d) {
    host.textContent = ''; host.className = 'lrm'; host.setAttribute('data-regime', d.regime || '');
    host.appendChild(el('h2', '', 'LIT regime meter'));
    host.appendChild(el('p', 'lrs', 'As of ' + d.asof + ' · ATR = ' + (d.atr_basis || 'recent') + ' · normal = 2026 before the drought'));
    var g = el('div', 'lrg');
    g.appendChild(tile(d.atr_today + ' pts', 'Swings now vs ' + d.atr_normal + ' normal (' + d.atr_ratio + 'x, ' + d.regime + ')', d.atr_ratio < 1.25, d.atr_ratio * 50));
    g.appendChild(tile(Math.round(d.killed_pct) + '%', 'of the last ' + d.sessions + ' sessions\' setups killed by the stop rule (normal ~' + Math.round(d.killed_normal_pct) + '%)', d.killed_pct < 30, d.killed_pct));
    g.appendChild(tile(d.tpw + ' / wk', 'LIT trades now vs ' + d.design_lo + '-' + d.design_hi + ' by design (' + d.trades_20 + ' in ' + d.sessions + ' sessions)', d.tpw >= d.design_lo, d.tpw / d.design_hi * 100));
    host.appendChild(g);
    if (d.atr_series && d.atr_series.length > 1) host.appendChild(spark(d.atr_series, d.atr_normal));
    host.appendChild(el('p', 'lrl', d.line));
  }
  function init() {
    var host = document.getElementById('litRegime'); if (!host) return;
    if (!document.getElementById('lrmCss')) { var st = el('style', '', CSS); st.id = 'lrmCss'; document.head.appendChild(st); }
    fetch('lit_regime.json', { cache: 'no-cache' }).then(function (r) { return r.ok ? r.json() : null; }).then(function (d) {
      if (d && d.atr_today != null) render(host, d); else host.hidden = true;
    }, function () { host.hidden = true; });
  }
  window.LIT_REGIME = { render: render, init: init };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init); else init();
})();
