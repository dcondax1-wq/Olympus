/* MONEY TRUTH page (business/truth.html, CHARON ASC-001 / ASC-184, day-ascB 2026-12-07): fills the four bucket sections from
   ../money/truth.json via window.OlyMoneyTruth (../olympus/moneytruth.js). Never adds two buckets together; every estimate shows
   ESTIMATE + its source + asof. Text only through textContent. ES5. Test: python -X utf8 -m tests.test_money_truth */
(function () {
  'use strict';
  var M = window.OlyMoneyTruth, d = document;
  if (!M) return;
  function $(s, r) { return (r || d).querySelector(s); }
  function el(tag, cls, txt) { var e = d.createElement(tag); if (cls) e.className = cls; if (txt != null) e.textContent = txt; return e; }
  function row(name, sub, val, status) {
    var r = el('div', 'mt-row'), n = el('span', 'nm', name);
    if (sub) n.appendChild(el('small', null, sub));
    r.appendChild(n); r.appendChild(el('span', 'v', val));
    if (status) r.setAttribute('data-status', status);
    return r;
  }
  function big(sec, v, sign) {
    var b = $('.mt-big', sec); b.textContent = M.usd(v, sign); b.setAttribute('data-usd', v == null ? '' : String(v));
    if (v == null) b.setAttribute('data-wait', '1'); else b.removeAttribute('data-wait');
  }
  function when(s) { var x = String(s || ''), D = /^(\d{4})-(\d\d)-(\d\d)/.exec(x); return D ? ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'][+D[2] - 1] + ' ' + (+D[3]) + (x.length > 15 ? ', ' + x.slice(11, 16) + ' ET' : '') : x; }
  function src(sec, B) { $('.mt-src', sec).textContent = B && B.source ? 'From ' + B.source + (B.asof ? ', as of ' + when(B.asof) : '') : ''; }
  function fill(T) {
    var L = M.line(T), st = $('#status');
    if (!T) { st.textContent = 'Waiting for data: the money file is not built yet.'; }
    else st.textContent = (L.stale ? 'Old numbers: ' : '') + (L.foot || '');
    if (L.stale) $('#app').setAttribute('data-stale', '1');
    var net = L.cells[2], nv = $('#netV');
    nv.textContent = net.text; nv.setAttribute('data-usd', net.v == null ? '' : String(net.v));
    nv.style.color = net.v == null ? 'var(--muted)' : net.v < 0 ? 'var(--red)' : net.v > 0 ? 'var(--mint)' : '';
    var R = T && T.realized, O = T && T.open, S = T && T.spent, P = (T && T.projections) || [];
    var rs = $('[data-bucket="realized"]'), os = $('[data-bucket="open"]'), ss = $('[data-bucket="spent"]'), ps = $('[data-bucket="projections"]');
    big(rs, L.cells[0].v);
    (R && R.items || []).forEach(function (i) {
      $('.mt-list', rs).appendChild(row(i.firm || 'Payout', i.date + (i.requested != null ? ' · asked ' + M.usd(i.requested) : ''), M.usd(i.received)));
    });
    if (R && R.state === 'ok' && !R.n) $('.mt-list', rs).appendChild(el('p', 'note', 'No payout has reached your bank yet.'));
    src(rs, R);
    big(os, L.cells[3].v, true);
    (O && O.items || []).forEach(function (i) {
      $('.mt-list', os).appendChild(row(i.name, [i.plan, /funded/i.test(i.plan || '') ? '' : i.stage, i.stage === 'funded' ? 'MFFU counts it from $0' : 'balance ' + M.usd(i.balance)].filter(Boolean).join(' · '), M.usd(i.profit, true)));
    });
    if (O && O.note) $('.mt-list', os).appendChild(el('p', 'note', O.note));
    src(os, O);
    big(ss, L.cells[1].v);
    (S && S.items || []).forEach(function (i) { $('.mt-list', ss).appendChild(row(i.what, i.date + ' · confirmed', M.usd(i.usd), 'confirmed')); });
    var dr = (S && S.drafts || []).concat(S && S.questions || []);
    if (dr.length) {
      $('.mt-sub2', ss).hidden = false;
      dr.forEach(function (i) { $('.mt-drafts', ss).appendChild(row(i.what, (i.date || 'date ?') + ' · ' + i.status, M.usd(i.usd), i.status)); });
    }
    src(ss, S);
    P.forEach(function (p) {
      var rg = p.range || {}, span = rg.bad_market != null || rg.good_market != null ? 'Bad market ' + M.usd(rg.bad_market) + ', good market ' + M.usd(rg.good_market) + '. ' : '';
      var r = row(String(p.label).replace(/^ESTIMATE:\s*/, ''), span + p.basis + ' Source: ' + p.source + ', made ' + when(p.asof) + '.', M.usd(p.usd));
      r.setAttribute('data-estimate', '1'); $('.mt-list', ps).appendChild(r);
    });
    if (!P.length) $('.mt-list', ps).appendChild(el('p', 'note', 'No estimate in the file.'));
  }
  M.load('../').then(fill);
})();
