/* HOME: the Portfolio card above the wallet (owner 2026-12-21: "I want a portfolio card on the main screen. Make it look good, clean").
   Reads nq/hubs/portfolio.json (tools/money/portfolio.py, nightly): its live line ("7 ideas · paper +1.2% vs QQQ +1.2% since Dec 1"),
   a small line of the paper book vs the benchmark, and the honesty line. Tap = renaissance/portfolio.html. Text as text only.
   No file = "waiting for data". window.PFCARD = { ready, line } for the tests. */
(function () {
  'use strict';
  var D = document, NS = 'http://www.w3.org/2000/svg', box = D.getElementById('pfcard');
  var state = { ready: false, line: '' };
  window.PFCARD = { ready: function () { return state.ready; }, line: function () { return state.line; } };
  if (!box) return;
  var lineEl = D.getElementById('pfcLine'), spark = D.getElementById('pfcSpark');
  var num = function (v) { return typeof v === 'number' && isFinite(v) ? v : null; };

  function setLine(d) {
    var s = d.summary || {}, p = num(s.paper_pct);
    lineEl.textContent = '';
    var t = D.createElement('span');
    var m = /^(.*?paper )([+\u2212-]?[\d.]+%)(.*)$/.exec(s.line || '');
    if (m && p != null) {   /* the paper % in colour, the rest as written */
      t.appendChild(D.createTextNode(m[1]));
      var b = D.createElement('b'); b.textContent = m[2]; b.className = p > 0.005 ? 'pos' : p < -0.005 ? 'neg' : ''; t.appendChild(b);
      t.appendChild(D.createTextNode(m[3]));
    } else t.textContent = s.line || 'Not enough evidence yet';
    lineEl.insertBefore(t, lineEl.firstChild);
    state.line = s.line || '';
    box.setAttribute('aria-label', 'Portfolio: ' + (s.line || 'not enough evidence yet') + '. Paper portfolio, research, not advice. Tap to open.');
  }

  function drawSpark(curve) {
    spark.textContent = '';
    if (!curve || curve.length < 2) return;
    var W = 60, H = 32, ys = [];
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
