/* PORTFOLIO page (owner 2026-12-21): draws nq/hubs/portfolio.json (tools/money/portfolio.py, rebuilt every night from the spiders' graded
   signals). One big number (the paper book since its first idea), a small line vs the benchmark, the ideas (tap one for its evidence,
   what would prove it wrong and the risk), then what it is watching, closed ideas and what the spiders learned.
   Percentages only, end-of-day prices only. Every value from data goes in as text (no markup from data). window.PORTFOLIO for tests. */
(function () {
  'use strict';
  var D = document, W = window, NS = 'http://www.w3.org/2000/svg';
  var $ = function (s) { return D.querySelector(s); };
  var el = function (tag, cls, text) { var n = D.createElement(tag); if (cls) n.className = cls; if (text != null) n.textContent = text; return n; };
  var sv = function (tag, attrs) { var n = D.createElementNS(NS, tag); for (var k in attrs) n.setAttribute(k, attrs[k]); return n; };
  var num = function (v) { return typeof v === 'number' && isFinite(v) ? v : null; };
  var pct = function (v, nd) { v = num(v); if (v == null) return '-'; var a = Math.abs(v).toFixed(nd == null ? 1 : nd); return (v > 0 && +a ? '+' : v < 0 && +a ? '\u2212' : '') + a + '%'; };
  var tone = function (v) { v = num(v); return v == null || Math.abs(v) < 0.005 ? '' : v > 0 ? 'pos' : 'neg'; };
  var MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  var day = function (s) { if (!s) return '-'; var p = String(s).slice(0, 10).split('-'); return p.length === 3 ? MON[+p[1] - 1] + ' ' + (+p[2]) : s; };
  var price = function (v) { v = num(v); return v == null ? 'pending' : v.toLocaleString('en-US', { maximumFractionDigits: v < 100 ? 2 : 2 }); };
  var DOC = null;

  function chart(box, curve, bench) {
    box.textContent = '';
    if (!curve || curve.length < 2) { box.appendChild(el('div', 'pf-empty', 'The line starts once the book holds its first idea.')); return; }
    var Wd = 600, H = 200, pl = 2, pr = 44, pt = 10, pb = 22;
    var ys = []; curve.forEach(function (r) { ys.push(r[1] - 100, r[2] - 100); }); ys.push(0);
    var lo = Math.min.apply(null, ys), hi = Math.max.apply(null, ys), pad = Math.max(0.4, (hi - lo) * 0.12); lo -= pad; hi += pad;
    var X = function (i) { return pl + (Wd - pl - pr) * i / (curve.length - 1); };
    var Y = function (v) { return pt + (H - pt - pb) * (1 - (v - lo) / (hi - lo)); };
    var s = sv('svg', { viewBox: '0 0 ' + Wd + ' ' + H, preserveAspectRatio: 'none', role: 'img',
      'aria-label': 'Paper book ' + pct(curve[curve.length - 1][1] - 100) + ' vs ' + bench + ' ' + pct(curve[curve.length - 1][2] - 100) + ' since ' + day(curve[0][0]) });
    var defs = sv('defs', {}), g = sv('linearGradient', { id: 'pfFill', x1: 0, y1: 0, x2: 0, y2: 1 });
    g.appendChild(sv('stop', { offset: '0', 'stop-color': 'var(--accent)', 'stop-opacity': '.28' }));
    g.appendChild(sv('stop', { offset: '1', 'stop-color': 'var(--accent)', 'stop-opacity': '0' }));
    defs.appendChild(g); s.appendChild(defs);
    s.appendChild(sv('line', { class: 'zero', x1: pl, x2: Wd - pr, y1: Y(0), y2: Y(0), 'vector-effect': 'non-scaling-stroke' }));
    var path = function (k) { return curve.map(function (r, i) { return (i ? 'L' : 'M') + X(i).toFixed(1) + ' ' + Y(r[k] - 100).toFixed(1); }).join(' '); };
    var pp = path(1);
    s.appendChild(sv('path', { class: 'area', d: pp + ' L' + X(curve.length - 1).toFixed(1) + ' ' + Y(lo) + ' L' + X(0) + ' ' + Y(lo) + ' Z', fill: 'url(#pfFill)' }));
    s.appendChild(sv('path', { class: 'ln-b', d: path(2), 'vector-effect': 'non-scaling-stroke' }));
    s.appendChild(sv('path', { class: 'ln-p', d: pp, 'vector-effect': 'non-scaling-stroke' }));
    var tx = function (x, y, t, anchor) { var n = sv('text', { class: 'ax', x: x, y: y, 'text-anchor': anchor || 'start' }); n.textContent = t; s.appendChild(n); };
    tx(Wd - pr + 6, Y(hi - pad) + 4, pct(hi - pad)); tx(Wd - pr + 6, Y(lo + pad) + 4, pct(lo + pad)); tx(Wd - pr + 6, Y(0) + 4, '0%');
    tx(pl, H - 4, day(curve[0][0])); tx(Wd - pr, H - 4, day(curve[curve.length - 1][0]), 'end');
    box.appendChild(s);
  }

  function stat(v, l) { var d = el('div', 'pf-stat'); d.appendChild(el('b', null, v)); d.appendChild(el('span', null, l)); return d; }

  function idea(x) {
    var li = el('li'), det = el('details', 'idea'), sm = el('summary');
    var tk = el('div', 'tk'); tk.appendChild(el('b', null, x.asset)); tk.appendChild(el('em', null, x.name || ''));
    var res = el('div', 'res ' + (x.price === 'pending' ? 'pend' : tone(x.result_pct)), x.price === 'pending' ? 'price pending' : pct(x.result_pct, 1));
    var meta = el('div', 'meta');
    meta.appendChild(el('span', 'chip ' + x.direction, x.direction === 'long' ? 'Long' : 'Short'));
    meta.appendChild(el('span', 'chip', x.horizon));
    meta.appendChild(el('span', null, 'since ' + day(x.entry_date)));
    var wt = el('div', 'wt', (num(x.weight_pct) != null ? x.weight_pct.toFixed(1) : '-') + '% of book');
    var cv = el('div', 'conv'), bar = el('span', 'bar'), fill = el('i');
    fill.style.width = Math.max(0, Math.min(100, x.conviction || 0)) + '%'; bar.appendChild(fill);
    cv.appendChild(el('span', null, 'Conviction')); cv.appendChild(bar); cv.appendChild(el('span', null, String(x.conviction)));
    [tk, res, meta, wt, cv].forEach(function (n) { sm.appendChild(n); });
    sm.setAttribute('aria-label', x.asset + ' ' + x.direction + ', ' + x.horizon + ', ' + (x.price === 'pending' ? 'price pending' : pct(x.result_pct, 1) + ' since ' + day(x.entry_date)) + ', conviction ' + x.conviction + '. Tap for the evidence.');
    var body = el('div', 'body');
    var h = el('div'); h.appendChild(el('h3', null, 'Evidence'));
    var ul = el('ul', 'ev');
    (x.evidence || []).forEach(function (e) {
      var l = el('li'); l.appendChild(el('b', null, e.src)); l.appendChild(D.createTextNode(': ' + e.text));
      l.appendChild(el('span', null, 'Graded ' + e.hits + ' of ' + e.n + ' right (' + e.hit_rate + '%) \u00b7 ' + day(e.date) + (e.source ? ' \u00b7 ' + e.source : '')));
      ul.appendChild(l);
    });
    h.appendChild(ul); body.appendChild(h);
    var w = el('div'); w.appendChild(el('h3', null, 'Wrong if')); w.appendChild(el('p', null, x.wrong_if)); body.appendChild(w);
    var r = el('div'); r.appendChild(el('h3', null, 'Risk')); r.appendChild(el('p', null, x.risk)); body.appendChild(r);
    var kv = el('div', 'kv');
    [['Entry close', price(x.entry_ref) + ' \u00b7 ' + day(x.entry_date)], ['Last close', price(x.last) + (x.last_date ? ' \u00b7 ' + day(x.last_date) : '')], ['Window ends', day(x.exit_by)]].forEach(function (p) {
      var d = el('div', null, p[0]); d.appendChild(el('b', null, p[1])); kv.appendChild(d);
    });
    body.appendChild(kv);
    det.appendChild(sm); det.appendChild(body); li.appendChild(det);
    return li;
  }

  function render(d) {
    DOC = d;
    var s = d.summary || {}, rec = d.record || {};
    var big = $('#pfNum'), n = num(s.paper_pct);
    big.textContent = n == null ? '-' : pct(n, 1);
    big.className = 'pf-num ' + tone(n);
    $('#pfLab').textContent = s.since ? 'Paper book since ' + day(s.since) : 'Paper book';
    var vs = $('#pfVs'); vs.textContent = '';
    if (num(s.bench_pct) != null) { vs.appendChild(D.createTextNode('vs ' + s.bench + ' ')); vs.appendChild(el('b', null, pct(s.bench_pct, 1))); }
    $('#pfNote').textContent = d.note || '';
    $('#pfBench').textContent = s.bench || 'benchmark';
    chart($('#pfChart'), d.curve, s.bench || 'benchmark');
    var st = $('#pfStats'); st.textContent = '';
    st.appendChild(stat(String(s.ideas || 0), (s.ideas === 1 ? 'idea' : 'ideas') + ' open'));
    st.appendChild(stat(num(s.cash_pct) != null ? s.cash_pct.toFixed(0) + '%' : '-', 'in cash'));
    st.appendChild(stat(rec.closed_n ? rec.win_rate + '%' : '-', rec.closed_n ? 'won, ' + rec.closed_n + ' closed' : 'none closed yet'));

    var ul = $('#pfIdeas'); ul.textContent = '';
    (d.ideas || []).forEach(function (x) { ul.appendChild(idea(x)); });
    if (!(d.ideas || []).length) ul.appendChild(el('li', 'pf-empty', 'Not enough evidence yet. The book stays in cash until a graded spider makes the case.'));
    $('#pfIdeasN').textContent = (d.ideas || []).length ? (d.ideas.length + ' \u00b7 tap one for the evidence') : '';

    var wl = $('#pfWatch'); wl.textContent = '';
    (d.watching || []).forEach(function (w) {
      var li = el('li'); li.appendChild(el('span', null, w.asset + ' ' + w.direction)); li.appendChild(el('span', 'r', w.spider || ''));
      li.appendChild(el('span', 's', w.reason + '. ' + (w.why || ''))); wl.appendChild(li);
    });
    $('#pfWatchCard').hidden = !(d.watching || []).length;

    var cl = $('#pfClosed'); cl.textContent = '';
    (d.closed || []).forEach(function (c) {
      var li = el('li'); li.appendChild(el('span', null, c.asset + ' ' + c.direction + ' \u00b7 ' + day(c.entry_date) + ' to ' + day(c.exit_date)));
      li.appendChild(el('span', 'r ' + tone(c.result_pct), c.result_pct == null ? 'pending' : pct(c.result_pct, 1)));
      li.appendChild(el('span', 's', c.why_closed || '')); cl.appendChild(li);
    });
    $('#pfRec').textContent = rec.closed_n ? rec.closed_n + ' closed \u00b7 ' + rec.wins + ' won (' + rec.win_rate + '%) \u00b7 average ' + pct(rec.avg_pct, 2) : 'No closed ideas yet.';

    var ls = $('#pfLessons'); ls.textContent = '';
    (d.lessons || []).concat(d.context || []).forEach(function (t) { ls.appendChild(el('li', null, t)); });
    var gr = $('#pfGrades'); gr.textContent = '';
    (d.grades || []).forEach(function (g) {
      var li = el('li'); li.appendChild(el('span', null, g.spider.charAt(0).toUpperCase() + g.spider.slice(1)));
      li.appendChild(el('span', 'r', g.hits + ' of ' + g.n + ' (' + g.hit_rate + '%)'));
      li.appendChild(el('span', 's', g.used ? 'counts toward ideas' : 'not enough evidence yet: does not count')); gr.appendChild(li);
    });
    $('#pfGradesCard').hidden = !(d.grades || []).length;
    $('#pfMethod').textContent = d.method || '';
    var sig = d.signals || {};
    $('#pfAsof').textContent = 'Built ' + day(d.today) + ' from ' + (sig.n || 0) + ' spider signals' + (sig.asof ? ' (' + day(sig.asof) + ')' : '') + ' and the ' + (d.hubs_used || []).join(', ') + ' hubs. Closes to ' + day(s.last_close) + '.';
    D.documentElement.setAttribute('data-pf-ready', '1');
  }

  function fail() {
    $('#pfNote').textContent = 'The portfolio file did not load. It is rebuilt every night.';
    chart($('#pfChart'), null, '');
    D.documentElement.setAttribute('data-pf-ready', '0');
  }

  function load() {
    var src = (new URLSearchParams(location.search).get('src')) || '../nq/hubs/portfolio.json';
    if (!/^(\.\.\/)?[\w./-]+\.json$/.test(src)) src = '../nq/hubs/portfolio.json';
    fetch(src + (src.indexOf('?') < 0 ? '?t=' + Math.floor(Date.now() / 600000) : ''), { cache: 'no-cache' })
      .then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); })
      .then(function (d) { if (!d || d.id !== 'portfolio') throw new Error('shape'); render(d); })
      .catch(fail);
  }
  W.PORTFOLIO = { doc: function () { return DOC; }, render: render };
  if (D.readyState === 'loading') D.addEventListener('DOMContentLoaded', load); else load();
})();
