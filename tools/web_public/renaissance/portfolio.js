/* SPIDER PICKS page (owner 2026-12-21: "I need accurate data of what the spiders are thinking"). Draws nq/hubs/portfolio.json
   (tools/money/portfolio.py, nightly): the picks (buy zone, stop, target, horizon, weight, risk to the stop, conviction; tap one for WHY with
   the exact data), what each spider is thinking even when it does not count yet, the background proof (every pick followed vs QQQ (NQ futures until QQQ closes come)),
   the stock lab's factor record and the spiders' graded records. Percentages only. Every value from data goes in as text. window.PORTFOLIO. */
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
  var price = function (v) { v = num(v); return v == null ? 'pending' : v.toLocaleString('en-US', { maximumFractionDigits: 2 }); };
  var cap = function (s) { s = String(s || ''); return s.charAt(0).toUpperCase() + s.slice(1); };
  var DOC = null;

  function chart(box, curve) {
    box.textContent = '';
    if (!curve || curve.length < 2) { box.appendChild(el('div', 'pf-empty', 'The line starts with the first pick.')); return; }
    var Wd = 600, H = 160, pl = 2, pr = 44, pt = 8, pb = 20;
    var ys = []; curve.forEach(function (r) { ys.push(r[1] - 100, r[2] - 100); }); ys.push(0);
    var lo = Math.min.apply(null, ys), hi = Math.max.apply(null, ys), pad = Math.max(0.4, (hi - lo) * 0.12); lo -= pad; hi += pad;
    var X = function (i) { return pl + (Wd - pl - pr) * i / (curve.length - 1); };
    var Y = function (v) { return pt + (H - pt - pb) * (1 - (v - lo) / (hi - lo)); };
    var s = sv('svg', { viewBox: '0 0 ' + Wd + ' ' + H, preserveAspectRatio: 'none', role: 'img',
      'aria-label': 'Every pick followed ' + pct(curve[curve.length - 1][1] - 100) + ' vs the benchmark ' + pct(curve[curve.length - 1][2] - 100) + ' since ' + day(curve[0][0]) });
    s.appendChild(sv('line', { class: 'zero', x1: pl, x2: Wd - pr, y1: Y(0), y2: Y(0), 'vector-effect': 'non-scaling-stroke' }));
    var path = function (k) { return curve.map(function (r, i) { return (i ? 'L' : 'M') + X(i).toFixed(1) + ' ' + Y(r[k] - 100).toFixed(1); }).join(' '); };
    s.appendChild(sv('path', { class: 'ln-b', d: path(2), 'vector-effect': 'non-scaling-stroke' }));
    s.appendChild(sv('path', { class: 'ln-p', d: path(1), 'vector-effect': 'non-scaling-stroke' }));
    var tx = function (x, y, t, anchor) { var n = sv('text', { class: 'ax', x: x, y: y, 'text-anchor': anchor || 'start' }); n.textContent = t; s.appendChild(n); };
    tx(Wd - pr + 6, Y(hi - pad) + 4, pct(hi - pad)); tx(Wd - pr + 6, Y(lo + pad) + 4, pct(lo + pad)); tx(Wd - pr + 6, Y(0) + 4, '0%');
    tx(pl, H - 3, day(curve[0][0])); tx(Wd - pr, H - 3, day(curve[curve.length - 1][0]), 'end');
    box.appendChild(s);
  }

  function stat(v, l) { var d = el('div', 'pf-stat'); d.appendChild(el('b', null, v)); d.appendChild(el('span', null, l)); return d; }
  function lvl(label, v, cls) { var d = el('div', 'lv ' + (cls || '')); d.appendChild(el('span', null, label)); d.appendChild(el('b', null, v)); return d; }

  function evLine(e) {
    var l = el('li'); l.appendChild(el('b', null, cap(e.src))); l.appendChild(D.createTextNode(': ' + e.text));
    var rec = e.n != null && e.hit_rate != null ? 'Graded ' + (e.hits != null ? e.hits + ' of ' : '') + e.n + (e.hits != null ? '' : ' tests') + ' right ' + e.hit_rate + '%' + (e.base != null ? ' (base rate ' + e.base + '%)' : '') : '';
    var meta = [e.value ? 'Value ' + e.value : '', rec, day(e.date), e.source, e.ref, e.price ? 'Form 4 price ' + price(e.price) : ''].filter(Boolean).join(' \u00b7 ');
    l.appendChild(el('span', null, meta));
    return l;
  }

  function pick(x) {
    var li = el('li'), det = el('details', 'idea'), sm = el('summary');
    var tk = el('div', 'tk'); tk.appendChild(el('b', null, x.ticker)); tk.appendChild(el('em', null, x.name || ''));
    var pend = x.price === 'pending';
    var res = el('div', 'res ' + (pend ? 'pend' : tone(x.result_pct)), pend ? 'price pending' : pct(x.result_pct, 1));
    var meta = el('div', 'meta');
    meta.appendChild(el('span', 'chip ' + x.direction, x.action));
    meta.appendChild(el('span', 'chip', x.horizon));
    if (x.untested) meta.appendChild(el('span', 'chip warn', 'not price-tested yet'));
    var wt = el('div', 'wt', x.weight_pct.toFixed(1) + '% weight');
    var lv = el('div', 'lvs');
    lv.appendChild(lvl('Buy within', '\u00b1' + x.buy_within_pct + '%'));
    lv.appendChild(lvl('Stop', (x.direction === 'long' ? '\u2212' : '+') + x.stop_pct + '%', 'neg'));
    lv.appendChild(lvl('Target', (x.direction === 'long' ? '+' : '\u2212') + x.target_pct + '%', 'pos'));
    lv.appendChild(lvl('At risk', x.risk_to_stop_pct.toFixed(2) + '%'));
    var cv = el('div', 'conv'), bar = el('span', 'bar'), fill = el('i');
    fill.style.width = Math.max(0, Math.min(100, x.conviction || 0)) + '%'; bar.appendChild(fill);
    cv.appendChild(el('span', null, 'Conviction')); cv.appendChild(bar); cv.appendChild(el('span', null, String(x.conviction)));
    [tk, res, meta, wt, lv, cv].forEach(function (n) { sm.appendChild(n); });
    sm.setAttribute('aria-label', x.action + ' ' + x.ticker + ', ' + x.horizon + ', buy within ' + x.buy_within_pct + '%, stop ' + x.stop_pct + '%, target ' + x.target_pct + '%, weight ' + x.weight_pct + '%, conviction ' + x.conviction + '. Tap for why.');
    var body = el('div', 'body');
    var h = el('div'); h.appendChild(el('h3', null, 'Why'));
    var ul = el('ul', 'ev'); (x.evidence || []).forEach(function (e) { ul.appendChild(evLine(e)); }); h.appendChild(ul); body.appendChild(h);
    var w = el('div'); w.appendChild(el('h3', null, 'Wrong if')); w.appendChild(el('p', null, x.wrong_if)); body.appendChild(w);
    var r = el('div'); r.appendChild(el('h3', null, 'Risk')); r.appendChild(el('p', null, x.risk)); body.appendChild(r);
    var kv = el('div', 'kv');
    [['Entry close', price(x.entry_ref) + ' \u00b7 ' + day(x.entry_date)], ['Last close', price(x.last) + (x.last_date ? ' \u00b7 ' + day(x.last_date) : '')], ['Window ends', day(x.exit_by)]].forEach(function (p) {
      var d = el('div', null, p[0]); d.appendChild(el('b', null, p[1])); kv.appendChild(d);
    });
    body.appendChild(kv);
    body.appendChild(el('p', 'tiny', 'Levels from ' + x.levels_from + '. Prices: ' + x.price_src + (x.form4_price ? ' \u00b7 SEC Form 4 price ' + price(x.form4_price) : '') + '.'));
    det.appendChild(sm); det.appendChild(body); li.appendChild(det);
    return li;
  }

  function render(d) {
    DOC = d;
    var s = d.summary || {}, tr = d.track || {}, picks = d.picks || [];
    $('#pfRisk').textContent = d.risk_line || 'Picks can lose money · every pick has a stop';
    $('#pfNum').textContent = picks.length ? String(picks.length) : 'No pick yet';
    $('#pfNum').className = 'pf-num' + (picks.length ? '' : ' small');
    $('#pfVs').textContent = picks.length ? (picks.length === 1 ? 'pick today' : 'picks today') : '';
    $('#pfLab').textContent = 'Today \u00b7 ' + day(d.today);
    $('#pfNote').textContent = d.note || '';
    var st = $('#pfStats'); st.textContent = '';
    st.appendChild(stat(picks.length ? (s.weight_pct || 0).toFixed(0) + '%' : '0%', 'in picks'));
    st.appendChild(stat(picks.length ? (s.risk_to_stops_pct || 0).toFixed(1) + '%' : '0%', 'risk to stops'));
    st.appendChild(stat(String((d.watching || []).length), 'watched'));

    var ul = $('#pfIdeas'); ul.textContent = '';
    picks.forEach(function (x) { ul.appendChild(pick(x)); });
    $('#pfPicksCard').hidden = !picks.length;
    $('#pfIdeasN').textContent = picks.length ? 'tap one for why' : '';

    var wl = $('#pfWatch'); wl.textContent = '';
    (d.watching || []).forEach(function (w) {
      var li = el('li'); li.appendChild(el('span', null, w.asset + ' \u00b7 ' + (w.direction === 'both sides' ? 'both sides' : w.direction === 'long' ? 'up' : 'down')));
      li.appendChild(el('span', 'r', cap(w.spider || '')));
      li.appendChild(el('span', 'q', w.why || ''));
      li.appendChild(el('span', 's', [w.value ? 'Value ' + w.value : '', day(w.date), w.source, w.ref, w.price ? 'Form 4 price ' + price(w.price) : '', w.reason].filter(Boolean).join(' \u00b7 ')));
      wl.appendChild(li);
    });
    var nW = (d.watching || []).length, all = $('#pfWatchAll');       /* the first three, then one tap for the rest */
    var fold = function (open) { wl.classList.toggle('short', !open); all.setAttribute('aria-expanded', String(open)); all.textContent = open ? 'Show fewer' : 'Show all ' + nW; };
    all.hidden = nW <= 3; fold(all.hidden); all.onclick = function () { fold(all.getAttribute('aria-expanded') !== 'true'); };
    $('#pfWatchCard').hidden = !nW;

    $('#pfTrack').textContent = tr.line || '';
    $('#pfBench').textContent = tr.bench === 'NQ' ? 'NQ futures' : (tr.bench || 'QQQ');
    chart($('#pfChart'), d.curve);
    $('#pfTrackNote').textContent = tr.note || '';
    var cl = $('#pfClosed'); cl.textContent = '';
    (d.closed || []).forEach(function (c) {
      var li = el('li'); li.appendChild(el('span', null, c.ticker + ' ' + (c.direction === 'long' ? 'buy' : 'sell') + ' \u00b7 ' + day(c.entry_date) + ' to ' + day(c.exit_date)));
      li.appendChild(el('span', 'r ' + tone(c.result_pct), c.result_pct == null ? 'pending' : pct(c.result_pct, 1)));
      li.appendChild(el('span', 's', c.why_closed || '')); cl.appendChild(li);
    });

    var lab = d.lab || {};
    $('#pfLabS').textContent = lab.status === 'ok' ? (lab.works + ' factor' + (lab.works === 1 ? '' : 's') + ' work') : lab.status === 'pending_prices' ? 'not price-tested yet' : 'not here yet';
    $('#pfLabNote').textContent = lab.status === 'missing' ? 'The stock lab tests stock signals over 10 years, walk-forward. Its file is not here yet.' : String(lab.note || '').replace(/HTTP \d+\s*\{[^}]*\}/g, 'the price feed refused the key');
    var fl = $('#pfFactors'); fl.textContent = '';
    (lab.factors || []).forEach(function (f) {
      var li = el('li'); li.appendChild(el('span', null, f.name || f.id));
      li.appendChild(el('span', 'r' + (f.verdict === 'works' ? ' pos' : ''), f.verdict === 'works' ? 'works' : f.tested === false ? 'not tested yet' : f.verdict));
      var bits = [];
      if (f.annual_excess_pct != null) bits.push(pct(f.annual_excess_pct, 1) + '/yr over the market');
      if (f.oos_years) bits.push(f.oos_years + ' years out of sample');
      if (f.hit_rate != null) bits.push('right ' + f.hit_rate + '% of ' + f.n);
      if (bits.length) li.appendChild(el('span', 's', bits.join(' \u00b7 ')));
      fl.appendChild(li);
    });

    var gr = $('#pfGrades'); gr.textContent = '';
    (d.grades || []).forEach(function (g) {
      var li = el('li'); li.appendChild(el('span', null, cap(g.spider)));
      li.appendChild(el('span', 'r' + (g.used ? ' pos' : ''), g.n ? g.hits + ' of ' + g.n + ' (' + g.hit_rate + '%)' : 'not graded yet'));
      li.appendChild(el('span', 's', g.used ? 'counts toward picks' + (g.base != null ? ' \u00b7 base rate ' + g.base + '%' : '') : g.why)); gr.appendChild(li);
    });
    $('#pfGradesCard').hidden = !(d.grades || []).length;
    var ls = $('#pfLessons'); ls.textContent = '';
    (d.lessons || []).concat(d.context || []).forEach(function (t) { ls.appendChild(el('li', null, t)); });
    $('#pfMethod').textContent = d.method || '';
    var sig = d.signals || {};
    $('#pfAsof').textContent = 'Built ' + day(d.today) + ' from ' + (sig.n || 0) + ' spider signals' + (sig.asof ? ' (' + day(sig.asof) + ')' : '') + ', the stock lab (' + (lab.status || 'missing') + ') and the ' + (d.hubs_used || []).join(', ') + ' hubs. Closes to ' + day(s.last_close) + '.';
    D.documentElement.setAttribute('data-pf-ready', '1');
  }

  function fail() {
    $('#pfNote').textContent = 'The picks file did not load. It is rebuilt every night.';
    chart($('#pfChart'), null);
    D.documentElement.setAttribute('data-pf-ready', '0');
  }

  function load() {
    var src = new URLSearchParams(location.search).get('src') || '../nq/hubs/portfolio.json';
    if (!/^(\.\.\/)?[\w./-]+\.json$/.test(src)) src = '../nq/hubs/portfolio.json';
    fetch(src + '?t=' + Math.floor(Date.now() / 600000), { cache: 'no-cache' })
      .then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); })
      .then(function (d) { if (!d || d.id !== 'portfolio') throw new Error('shape'); render(d); })
      .catch(fail);
  }
  W.PORTFOLIO = { doc: function () { return DOC; }, render: render };
  if (D.readyState === 'loading') D.addEventListener('DOMContentLoaded', load); else load();
})();
