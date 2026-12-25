/* HOME: the Spider Picks card above the wallet (owner 2026-12-21: "a portfolio card on the main screen ... I need accurate data of what
   the spiders are thinking"). Reads nq/hubs/portfolio.json (tools/money/portfolio.py, nightly): the picks line ("3 picks · NVDA, AVGO, NQ"
   or "Not enough evidence yet · 8 signals watched"), the background proof line under it and a small line of every pick followed vs QQQ (NQ futures until QQQ closes come).
   Tap = renaissance/portfolio.html. Text as text only.
   No file = "waiting for data". window.PFCARD = { ready, line } for the tests. */
(function () {
  'use strict';
  var D = document, NS = 'http://www.w3.org/2000/svg', box = D.getElementById('pfcard');
  var state = { ready: false, line: '' };
  window.PFCARD = { ready: function () { return state.ready; }, line: function () { return state.line; } };
  if (!box) return;
  var lineEl = D.getElementById('pfcLine'), spark = D.getElementById('pfcSpark'), trackEl = D.getElementById('pfcTrack');
  var sgn = function (v) { return (v > 0.05 ? '+' : v < -0.05 ? '\u2212' : '') + Math.abs(v).toFixed(1) + '%'; };
  var num = function (v) { return typeof v === 'number' && isFinite(v) ? v : null; };

  function setLine(d) {
    var s = d.summary || {}, picks = d.picks || [];
    var old = lineEl.querySelector('span'); if (old) old.remove();   /* keep the proof slot and the chevron */
    var t = D.createElement('span');
    if (picks.length) {   /* "3 picks · NVDA buy, ..." with the first tickers bold */
      t.appendChild(D.createTextNode(picks.length + (picks.length === 1 ? ' pick \u00b7 ' : ' picks \u00b7 ')));
      picks.slice(0, 3).forEach(function (p, i) {
        if (i) t.appendChild(D.createTextNode(', '));
        var b = D.createElement('b'); b.textContent = p.ticker; b.className = p.direction === 'long' ? 'pos' : 'neg'; t.appendChild(b);
      });
      if (picks.length > 3) t.appendChild(D.createTextNode(' +' + (picks.length - 3)));
    } else t.textContent = (s.line || 'No pick yet').replace(/^Not enough evidence yet/, 'No pick yet');   /* the short words fit one phone line; the full line stays in the label */
    lineEl.insertBefore(t, lineEl.firstChild);
    var tr = d.track || {};
    if (trackEl && num(tr.followed_pct) != null && num(tr.bench_pct) != null) {   /* the background proof, short: followed vs the benchmark */
      trackEl.textContent = sgn(tr.followed_pct) + ' vs ' + (tr.bench || 'QQQ') + ' ' + sgn(tr.bench_pct);
      trackEl.title = tr.line || '';
    }
    state.line = s.line || '';
    box.setAttribute('aria-label', 'Spider Picks: ' + (s.line || 'no pick yet') + '. ' + ((d.track && d.track.line) || '') + '. Picks can lose money · every pick has a stop. Tap to open.');
  }

  function drawSpark(curve) {
    spark.textContent = '';
    if (!curve || curve.length < 2) return;
    var W = 44, H = 30, ys = [];
    curve.forEach(function (r) { ys.push(r[1], r[2]); });
    var lo = Math.min.apply(null, ys), hi = Math.max.apply(null, ys); if (hi - lo < 0.2) { hi += 0.1; lo -= 0.1; }
    var path = function (k) { return curve.map(function (r, i) { return (i ? 'L' : 'M') + (W * i / (curve.length - 1)).toFixed(1) + ' ' + (2 + (H - 4) * (1 - (r[k] - lo) / (hi - lo))).toFixed(1); }).join(' '); };
    [['b', 2], ['p', 1]].forEach(function (x) { var pth = D.createElementNS(NS, 'path'); pth.setAttribute('class', x[0]); pth.setAttribute('d', path(x[1])); spark.appendChild(pth); });
  }

  fetch('../nq/hubs/portfolio.json?t=' + Math.floor(Date.now() / 600000), { cache: 'no-cache' })
    .then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); })
    .then(function (d) {
      if (!d || d.id !== 'portfolio') throw new Error('shape');
      setLine(d); drawSpark(d.curve); state.ready = true;
    })
    .catch(function () { var t = lineEl.querySelector('span'); if (t) t.textContent = 'waiting for data'; state.ready = true; });
})();
