/* BIAS MACHINE card: reads bias.json, draws the gauge + reason chips + draw + honest record. Mounts into #biasCard (nq/bias.html),
   or, on the NQ home, makes one right under #chartCard. No eval(), all text escaped. */
(function () {
  'use strict';
  var EMO = { 'Daily trend': '📈', 'Overnight direction': '🌙', 'Overnight liquidity taken': '💧' };
  var COL = { LONG: '#f1c14b', SHORT: '#ff7a93', NEUTRAL: '#9d59ee' };
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); }
  function num(v, d) { v = Number(v); return isFinite(v) ? v : d; }
  function gauge(b, conf) {
    var ang = b === 'LONG' ? 90 + 0.9 * conf : b === 'SHORT' ? 90 - 0.9 * conf : 90;   /* same angle scale as the arcs: 0 = SHORT end (left), 180 = LONG end (right) */
    var r = 4, rad = (180 - ang) * Math.PI / 180, x = 110 + 78 * Math.cos(rad), y = 110 - 78 * Math.sin(rad);
    function arc(a0, a1, col) { function p(a) { var q = (180 - a) * Math.PI / 180; return (110 + 90 * Math.cos(q)).toFixed(1) + ' ' + (110 - 90 * Math.sin(q)).toFixed(1); }
      return '<path d="M' + p(a0) + ' A90 90 0 0 1 ' + p(a1) + '" fill="none" stroke="' + col + '" stroke-width="16" opacity="' + (col === COL[b] ? 1 : .28) + '"/>'; }
    return '<svg class="bm-gauge" viewBox="0 0 220 124" role="img" aria-label="Bias gauge: ' + esc(b) + ', confidence ' + conf + ' of 100">' +
      arc(0, 58, COL.SHORT) + arc(62, 118, COL.NEUTRAL) + arc(122, 180, COL.LONG) +
      '<line x1="110" y1="110" x2="' + x.toFixed(1) + '" y2="' + y.toFixed(1) + '" stroke="#fff" stroke-width="4" stroke-linecap="round"/><circle cx="110" cy="110" r="' + (r + 3) + '" fill="#fff"/></svg>';
  }
  function html(d, full) {
    var b = /^(LONG|SHORT|NEUTRAL)$/.test(d.bias) ? d.bias : 'NEUTRAL', conf = Math.max(0, Math.min(100, num(d.conf, 0)));
    var h = '<div class="bm-top"><h2 id="biasH">🧭 BIAS MACHINE</h2><span class="bm-day">for ' + esc(d.day) + '</span></div>';
    h += gauge(b, conf) + '<div class="bm-call"><b>' + b + '</b><span>confidence ' + conf + ' of 100</span></div>';
    h += '<ul class="bm-chips">' + (d.reasons || []).map(function (r) {
      var s = /^(LONG|SHORT|NEUTRAL)$/.test(r.says) ? r.says : 'NEUTRAL';
      return '<li class="bm-chip"><i aria-hidden="true">' + (EMO[r.name] || '🔎') + '</i><div><b>' + esc(r.name) + '</b><br>' + esc(r.why || '') + '</div><em data-s="' + s + '">' + s + '</em></li>'; }).join('') + '</ul>';
    var w = d.draw;
    if (w && isFinite(Number(w.level))) h += '<p class="bm-draw">🎯 Nearest liquidity: <b>' + esc(w.name || 'level') + ' ' + Number(w.level).toLocaleString('en-US') + '</b>, ' + num(w.pts, 0) + ' pts ' + esc(w.side) + ' the ' + (d && d.data_through ? 'close of ' + esc(d.data_through) + ' (this card\'s data, not the live price)' : 'last price in this card\'s data') + '.</p>';   // day-appqa: it is not the live price
    var t = d.track && d.track.last20;
    if (t && num(t.n, 0) > 0) h += '<p class="bm-track">Last ' + num(t.days, 20) + ' days: <b>' + num(t.hit, 0) + ' of ' + num(t.n, 0) + ' right</b> (' + (num(t.days, 20) - num(t.n, 0)) + ' days it said neutral or had no data, not counted).</p>';
    else h += '<p class="bm-track">Record: no calls to score yet.</p>';
    h += '<p class="bm-warn">⚠️ Not a trade signal until research proves it.' + (d.placeholder ? ' These are placeholder rules, not researched.' : '') + '</p>';
    h += '<p class="bm-foot">Data through ' + esc(d.data_through || '?') + ' · built ' + esc(d.made || '?') + '</p>';
    if (!full) h += '<a class="bm-more" href="bias.html">Open the Bias Machine ›</a>';
    return h;
  }
  function mount() {
    var el = document.getElementById('biasCard'), full = !!el;
    if (!el) { var c = document.getElementById('chartCard'); if (!c || !c.parentNode) return; el = document.createElement('section'); el.id = 'biasCard'; el.setAttribute('aria-labelledby', 'biasH'); el.hidden = true; c.parentNode.insertBefore(el, c.nextSibling); }
    el.classList.add('bm'); var base = (document.currentScript && document.currentScript.src) ? document.currentScript.src.replace(/[^\/]*$/, '') : '';
    fetch(base + 'bias.json', { cache: 'no-cache' }).then(function (r) { return r.ok ? r.json() : null; }).then(function (d) {
      if (!d || !d.bias) { if (full) { el.innerHTML = '<p class="bm-warn">The bias file is not ready yet. Not a trade signal.</p>'; } return; }
      el.dataset.bias = d.bias; el.innerHTML = html(d, full); el.hidden = false;
    }).catch(function () { if (full) el.innerHTML = '<p class="bm-warn">Could not load the bias. Not a trade signal.</p>'; });
  }
  window.BiasCard = { html: html };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', mount); else mount();
})();
