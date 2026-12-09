/* POSEIDON LAB view (day-ascend-mkt 2026-12-09, PROJECT ASCEND 3.5). Rules in oflab.js (pure, node-tested: tests/test_nq_markets.py).
   Private link only (/site/... or ?priv=1):
     trades  GET /api/next/ticks/history?base=tick&n=20000 then EventSource /api/next/ticks/stream (engine/tickstream.py): numbered
             prints; a seq gap reconnects from the last seq (the PC replays), a reset reloads the history
     book    GET /api/next/depth/history then /api/next/depth/since every second (engine/depthstream.py)
     a day   GET /api/next/depth/days, /api/next/depth/day?day=&start=&mins= (the PC's stores)
     research  the embedded study list + (private only) the PC status post's "ods" block (nightly order-flow tests)
   Public site: NO request at all; the notice + the embedded research list. Painting is throttled to twice a second. textContent only. */
(function () {
  'use strict';
  var O = window.OFLAB, $ = function (id) { return document.getElementById(id); };
  var S = { priv: /^\/site\//.test(location.pathname) || /[?&]priv=1\b/.test(location.search), mode: 'live', lab: O.create(), sym: '', fixture: false,
    tEpoch: '', tSeq: 0, es: null, dEpoch: '', dSeq: 0, dTimer: 0, backoff: 1000, painted: 0, pending: 0, ready: false, gaps: 0, resets: 0, err: '',
    lastHb: 0, src: { t: '', d: '' }, reqs: 0 };
  window.POSEIDONLAB = { ready: function () { return S.ready; }, state: function () { var z = S.lab.size(); return { priv: S.priv, mode: S.mode, trades: z.trades, book: z.book, seq: S.tSeq, gaps: S.gaps, resets: S.resets, fixture: S.fixture, reqs: S.reqs }; },
    view: function () { return S.last || null; } };

  function el(tag, cls, txt) { var e = document.createElement(tag); if (cls) e.className = cls; if (txt != null) e.textContent = txt; return e; }
  function clear(n) { while (n.firstChild) n.removeChild(n.firstChild); return n; }
  function getJSON(url, ms) {
    S.reqs++;
    var ac = typeof AbortController === 'function' ? new AbortController() : null, t = ac ? setTimeout(function () { ac.abort(); }, ms || 10000) : 0;
    return fetch(url, { cache: 'no-store', signal: ac ? ac.signal : undefined }).then(function (r) { return r.ok ? r.json() : { ok: false, why: 'HTTP ' + r.status }; })
      .catch(function () { return { ok: false, why: 'the PC did not answer (Tailscale on? the bot server running?)' }; }).then(function (v) { clearTimeout(t); if (v && v.fixture) S.fixture = true; return v; });
  }
  var FMT = null;
  function hms(ms) { try { FMT = FMT || new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', hour: '2-digit', minute: '2-digit', second: '2-digit', hourCycle: 'h23' }); return FMT.format(new Date(ms)); } catch (e) { return new Date(ms).toISOString().slice(11, 19); } }
  function pxT(v) { return v == null ? '-' : v.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 }); }
  function sgn(v) { return v == null ? '-' : (v > 0 ? '+' : v < 0 ? '−' : '') + Math.abs(Math.round(v)).toLocaleString('en-US'); }
  function status(t) { $('labStatus').textContent = t || ''; }

  // ---------------------------------------------------------------- research (both modes, no request on the public site)
  function research(ods) {
    var data = {}; try { data = JSON.parse($('labResearch').textContent); } catch (e) { data = {}; }
    var R = O.research(ods), head = data.headline || '';
    if (R.anyPass) head = 'One PC nightly test shows a pass on its frozen bar (paper only): it still needs the full proof protocol and your yes. ' + head.replace(/^None has passed\.\s*/, '');
    $('rsHead').textContent = head + (data.t ? ' Studies list as of ' + data.t + '.' : '');
    var pc = clear($('rsPc'));
    if (R.rows.length) {
      var h = el('li'); h.dataset.s = 'ok'; var hs = el('span', '', 'The PC’s nightly order-flow tests (status post, ' + (R.t ? new Date(R.t * 1000).toISOString().slice(0, 10) : 'date not stated') + ')'); h.appendChild(hs); pc.appendChild(h);
      R.rows.forEach(function (r) { var li = el('li'); li.dataset.s = r.v === 'P' ? 'ok' : r.v === 'F' ? 'rej' : 'cand'; var w = el('span', '', r.name); w.appendChild(el('span', 'rsv', r.verdict)); w.appendChild(el('small', '', (r.group ? r.group + ' · ' : '') + r.line)); li.appendChild(w); pc.appendChild(li); });
    } else if (S.priv) { var n = el('li'); n.dataset.s = 'missing'; n.appendChild(el('span', '', 'The PC’s nightly order-flow tests: not in the latest status post yet.')); pc.appendChild(n); }
    var box = clear($('rsList'));
    (data.rows || []).forEach(function (r) {
      var li = el('li'); li.dataset.s = /CANDIDATE/.test(r.verdict) ? 'cand' : 'rej';
      var w = el('span', '', r.name); w.appendChild(el('span', 'rsv', r.verdict)); w.appendChild(el('small', '', r.date + ' · ' + r.line + ' · ' + r.src)); li.appendChild(w); box.appendChild(li);
    });
  }

  // ---------------------------------------------------------------- canvas
  function ctx2(cv) {
    var dpr = Math.min(2, window.devicePixelRatio || 1), w = cv.clientWidth || 300, h = cv.clientHeight || 130;
    if (cv.width !== Math.round(w * dpr) || cv.height !== Math.round(h * dpr)) { cv.width = Math.round(w * dpr); cv.height = Math.round(h * dpr); }
    var c = cv.getContext('2d'); c.setTransform(dpr, 0, 0, dpr, 0, 0); c.clearRect(0, 0, w, h); c.font = '10px ui-monospace, Menlo, monospace'; return { c: c, w: w, h: h };
  }
  function label(c, txt, x, y, col, align) { c.fillStyle = col || '#a99cc0'; c.textAlign = align || 'left'; c.fillText(txt, x, y); }
  function empty(cv, why) { var g = ctx2(cv); label(g.c, why, g.w / 2, g.h / 2, '#a99cc0', 'center'); }
  function timeAxis(g, ser) { if (!ser.length) return; label(g.c, hms(ser[0].t).slice(0, 5), 4, g.h - 4); label(g.c, hms(ser[ser.length - 1].t).slice(0, 5), g.w - 4, g.h - 4, '#a99cc0', 'right'); }
  function bars(cv, ser, up, down, why) {
    if (!ser.length) return empty(cv, why || 'no data');
    var g = ctx2(cv), c = g.c, n = ser.length, mx = 1e-9, pad = 14;
    var pos = !down && ser.every(function (s) { return (up(s) || 0) >= 0; }), mid = pos ? g.h - pad : (g.h - pad) / 2;   // all >= 0: the baseline at the bottom
    ser.forEach(function (s) { mx = Math.max(mx, Math.abs(up(s) || 0), Math.abs(down ? down(s) || 0 : 0)); });
    var fmt = function (v) { return v >= 10 ? Math.round(v).toLocaleString('en-US') : v.toFixed(1); };
    var bw = Math.max(1, (g.w - 2) / n - 1), room = pos ? mid - 15 : mid - 2;   // room: the top label never sits on a bar
    c.strokeStyle = '#3e255e'; c.beginPath(); c.moveTo(0, mid); c.lineTo(g.w, mid); c.stroke();
    ser.forEach(function (s, i) {
      var x = 1 + i * (g.w - 2) / n, u = up(s) || 0, d = down ? down(s) || 0 : 0;
      if (down) { c.fillStyle = '#77db89'; c.fillRect(x, mid - u / mx * room, bw, u / mx * room); c.fillStyle = '#ff5d73'; c.fillRect(x, mid, bw, d / mx * room); }
      else { c.fillStyle = u >= 0 ? '#77db89' : '#ff5d73'; var hh = Math.abs(u) / mx * room; c.fillRect(x, u >= 0 ? mid - hh : mid, bw, hh); }
    });
    label(c, (pos ? '' : '+') + fmt(mx), 4, 11); if (!pos) label(c, '−' + fmt(mx), 4, g.h - pad - 2); timeAxis(g, ser);
  }
  function line(cv, ser, f, col, opt) {
    var pts = ser.filter(function (s) { return f(s) != null; });
    if (!pts.length) return empty(cv, (opt && opt.why) || 'no data');
    var g = ctx2(cv), c = g.c, pad = 14, lo = Infinity, hi = -Infinity;
    pts.forEach(function (s) { lo = Math.min(lo, f(s), opt && opt.f2 ? opt.f2(s) : Infinity); hi = Math.max(hi, f(s), opt && opt.f2 ? opt.f2(s) : -Infinity); });
    if (opt && opt.zero) { lo = Math.min(lo, 0); hi = Math.max(hi, 0); }
    if (hi === lo) { hi += 1; lo -= 1; }
    var Y = function (v) { return 4 + (hi - v) / (hi - lo) * (g.h - pad - 8); }, X = function (i) { return 2 + i * (g.w - 4) / Math.max(1, ser.length - 1); };
    if (opt && opt.zero) { c.strokeStyle = '#3e255e'; c.beginPath(); c.moveTo(0, Y(0)); c.lineTo(g.w, Y(0)); c.stroke(); }
    [[f, col]].concat(opt && opt.f2 ? [[opt.f2, '#f1c14b']] : []).forEach(function (pair) {
      c.strokeStyle = pair[1]; c.lineWidth = 1.6; c.beginPath(); var started = false;
      ser.forEach(function (s, i) { var v = pair[0](s); if (v == null) return; if (!started) { c.moveTo(X(i), Y(v)); started = true; } else c.lineTo(X(i), Y(v)); });
      c.stroke();
    });
    c.shadowBlur = 0; label(c, (opt && opt.fmt ? opt.fmt(hi) : Math.round(hi).toLocaleString('en-US')), 4, 11); label(c, (opt && opt.fmt ? opt.fmt(lo) : Math.round(lo).toLocaleString('en-US')), 4, g.h - pad - 2); timeAxis(g, ser);
  }
  function vapChart(cv, vap, last) {
    if (!vap.rows.length) return empty(cv, 'no prints');
    var g = ctx2(cv), c = g.c, n = vap.rows.length, rh = Math.max(2, (g.h - 4) / n), lw = 66;
    var pocI = -1; vap.rows.forEach(function (r, i) { if (r.px === vap.poc) pocI = i; });
    vap.rows.forEach(function (r, i) {
      var y = 2 + i * rh, tot = r.buy + r.sell + r.unk, bw = (g.w - lw - 4) * tot / vap.max, b = tot ? r.buy / tot * bw : 0, s = tot ? r.sell / tot * bw : 0;
      c.fillStyle = r.px === vap.poc ? '#f1c14b' : '#77db89'; c.fillRect(lw, y, r.px === vap.poc ? bw : b, Math.max(1, rh - 1));
      if (r.px !== vap.poc) { c.fillStyle = '#ff5d73'; c.fillRect(lw + b, y, s, Math.max(1, rh - 1)); c.fillStyle = '#6b6080'; c.fillRect(lw + b + s, y, bw - b - s, Math.max(1, rh - 1)); }
      var every = Math.max(1, Math.ceil(11 / rh)), isLast = last != null && Math.abs(r.px - last) < 0.01;
      if ((i % every === 0 && (pocI < 0 || Math.abs(i - pocI) >= every)) || i === pocI) label(c, pxT(r.px), lw - 4, y + Math.min(rh, 10), r.px === vap.poc ? '#f1c14b' : '#a99cc0', 'right');
      if (isLast) { c.fillStyle = '#f1c14b'; c.beginPath(); c.moveTo(lw - 1, y + rh / 2); c.lineTo(lw - 6, y + rh / 2 - 3.5); c.lineTo(lw - 6, y + rh / 2 + 3.5); c.fill(); }   // the last price: a gold arrow
    });
  }
  function heatChart(cv, h) {
    if (!h || !h.cols) return empty(cv, 'no book snapshots');
    var g = ctx2(cv), c = g.c, lw = 66, cw = (g.w - lw - 2) / h.cols, rh = (g.h - 14) / h.rows;
    for (var r = 0; r < h.rows; r++) {
      for (var k = 0; k < h.cols; k++) {
        var v = h.cells[r][k];
        if (v == null) { c.fillStyle = '#05040a'; }
        else { var a = Math.min(1, Math.sqrt(v / h.max)); c.fillStyle = 'rgba(' + Math.round(62 + 179 * a) + ',' + Math.round(37 + 156 * a) + ',' + Math.round(94 - 19 * a) + ',' + (0.25 + 0.75 * a).toFixed(2) + ')'; }
        c.fillRect(lw + k * cw, r * rh, Math.ceil(cw), Math.ceil(rh));
      }
      if (r % 5 === 0) label(c, pxT(h.top - r * h.tick), lw - 4, r * rh + Math.min(rh, 10), '#a99cc0', 'right');
    }
    if (h.t.length) { label(c, hms(h.t[0]).slice(0, 5), lw, g.h - 3); label(c, hms(h.t[h.t.length - 1]).slice(0, 5), g.w - 2, g.h - 3, '#a99cc0', 'right'); }
  }

  // ---------------------------------------------------------------- paint
  function paint() {
    S.pending = 0; S.painted = Date.now();
    var bucket = +$('labBucket').value || 30, large = +$('labLarge').value || 20;
    var V = S.lab.view({ bucketS: bucket, largeMin: large, windowS: S.mode === 'live' ? 1800 : null, heatCols: 60, heatRows: 41 });
    S.last = V;
    $('labFixture').hidden = !S.fixture;
    $('sPx').textContent = pxT(V.lastPx); $('sPx').style.color = V.lastSide > 0 ? '#77db89' : V.lastSide < 0 ? '#ff5d73' : '';
    $('sDelta').textContent = sgn(V.totals.delta); $('sTps').textContent = V.totals.tps60.toFixed(1);
    $('sSpread').textContent = V.dom && V.dom.spread != null ? V.dom.spread + ' t' : '-';
    var span = V.from && V.to ? hms(V.from).slice(0, 5) + '–' + hms(V.to).slice(0, 8) + ' ET' : 'no data yet';
    $('sSrc').textContent = (S.sym ? S.sym + ' · ' : '') + span + ' · ' + V.totals.trades.toLocaleString('en-US') + ' prints, ' + V.totals.snapshots.toLocaleString('en-US') + ' book snapshots'
      + (V.sideShare != null && V.sideShare < 0.999 ? ' · ' + Math.round((1 - V.sideShare) * 100) + '% of volume unclassified' : '') + ' · trades: ' + (S.src.t || '-') + ' · book: ' + (S.src.d || '-');
    // DOM
    var dom = clear($('vDom'));
    if (!V.dom) dom.appendChild(el('p', 'sub', V.hasTrades ? 'No book snapshot: LE_DepthRec is off or not installed (Markets > Data health says which).' : 'No data yet.'));
    else {
      var firstBid = true;
      V.dom.rows.forEach(function (r) {
        var d = el('div', 'dl'); if (r.last) d.dataset.last = '1'; if (r.bid != null && firstBid) { d.dataset.best = '1'; firstBid = false; }
        var b = el('span', 'bq'), a = el('span', 'aq');
        if (r.bid != null) { var bi = el('i'); bi.style.width = Math.round(r.bid / V.dom.max * 100) + '%'; b.appendChild(bi); b.appendChild(el('em', '', String(r.bid))); }
        if (r.ask != null) { var ai = el('i'); ai.style.width = Math.round(r.ask / V.dom.max * 100) + '%'; a.appendChild(ai); a.appendChild(el('em', '', String(r.ask))); }
        d.appendChild(b); d.appendChild(el('span', 'px', pxT(r.px))); d.appendChild(a); d.appendChild(el('span', 'tv', r.traded ? String(r.traded) : ''));
        dom.appendChild(d);
      });
      dom.appendChild(el('p', 'src', 'Snapshot ' + hms(V.dom.t) + ' ET · top-5 bid ' + V.dom.bid5 + ' / ask ' + V.dom.ask5));
    }
    // tape + large
    var tp = clear($('vTape'));
    V.tape.forEach(function (x) { var li = el('li'); li.dataset.side = String(x.side); if (x.large) li.dataset.large = '1';
      li.appendChild(el('span', '', hms(x.t))); li.appendChild(el('span', '', pxT(x.px))); li.appendChild(el('span', '', String(x.sz))); li.appendChild(el('span', '', x.side > 0 ? 'buy' : x.side < 0 ? 'sell' : '?')); tp.appendChild(li); });
    if (!V.tape.length) tp.appendChild(el('li', '', 'No prints yet.'));
    $('lgSub').textContent = 'Prints of ' + large + '+ contracts in ONE print (' + V.large.length + ' in the window). A big order can fill as several smaller prints, so this undercounts.';
    var lg = clear($('vLarge'));
    V.large.slice(0, 30).forEach(function (x) { var li = el('li'); li.dataset.side = String(x.side); li.dataset.large = '1';
      li.appendChild(el('span', '', hms(x.t))); li.appendChild(el('span', '', pxT(x.px))); li.appendChild(el('span', '', String(x.sz))); li.appendChild(el('span', '', x.side > 0 ? 'buy' : x.side < 0 ? 'sell' : '?')); lg.appendChild(li); });
    if (!V.large.length) lg.appendChild(el('li', '', 'None of ' + large + '+ in the window.'));
    var ser = V.series;
    line($('cCvd'), ser, function (s) { return s.n ? s.cvd : null; }, '#9d59ee', { zero: true, why: 'no prints' });
    bars($('cAgg'), ser, function (s) { return s.buy; }, function (s) { return s.sell; }, 'no prints');
    bars($('cOfi'), V.hasBook ? ser : [], function (s) { return s.ofi; }, null, 'no book snapshots');
    line($('cImb'), ser, function (s) { return s.imb; }, '#77db89', { zero: true, fmt: function (v) { return (v * 100).toFixed(0) + '%'; }, why: 'no book snapshots' });
    bars($('cInt'), V.hasTrades ? ser : [], function (s) { return s.tps; }, null, 'no prints');
    vapChart($('cVap'), V.vap, V.lastPx);
    heatChart($('cHeat'), V.heat);
    line($('cSpread'), ser, function (s) { return s.spread; }, '#77db89', { f2: function (s) { return s.spreadMax; }, fmt: function (v) { return v.toFixed(1) + ' t'; }, why: 'no book snapshots' });
    bars($('cRep'), V.hasBook ? ser : [], function (s) { return s.bidAdd + s.askAdd; }, function (s) { return s.bidPull + s.askPull; }, 'no book snapshots');
    var e = V.est;
    $('rpSrc').textContent = V.hasBook ? 'Window: ' + Math.round(e.add).toLocaleString('en-US') + ' contracts added, ' + Math.round(e.pull).toLocaleString('en-US') + ' taken away without a print there, ' + Math.round(e.fill).toLocaleString('en-US')
      + ' matched by prints, over ' + e.intervals.toLocaleString('en-US') + ' snapshot gaps (estimated).' + (V.hasFlow ? ' LE_DepthRec also counted every depth event between rows (adds / removes in the top 10; a removal is a cancel OR a fill).' : '') : '';
    S.ready = true; $('lab').dataset.state = 'ready';
  }
  function schedule() { if (S.pending) return; var wait = Math.max(0, 500 - (Date.now() - S.painted)); S.pending = setTimeout(function () { requestAnimationFrame(paint); }, wait); }

  // ---------------------------------------------------------------- live: trades (SSE) + book (poll)
  function stopLive() { if (S.es) { try { S.es.close(); } catch (e) { /* none */ } S.es = null; } clearTimeout(S.dTimer); S.dTimer = 0; }
  function loadTrades() {
    return getJSON('/api/next/ticks/history?base=tick&n=20000', 15000).then(function (h) {
      if (S.mode !== 'live') return;
      if (!h || !h.ok) { S.src.t = 'not connected (' + ((h && h.why) || 'no answer') + ')'; schedule(); return retry(); }
      S.tEpoch = h.epoch; S.tSeq = h.seq || 0; S.sym = h.sym || S.sym; S.src.t = 'PC tick stream' + (h.sym ? ' · ' + h.sym : '');
      S.lab.addTrades((h.ticks || []).map(function (r) { return r.slice(1); }));
      schedule(); connect();
    });
  }
  function retry() { setTimeout(function () { if (S.mode === 'live') loadTrades(); }, S.backoff); S.backoff = Math.min(30000, S.backoff * 2); }
  function connect() {
    if (S.es) { try { S.es.close(); } catch (e) { /* none */ } }
    if (typeof EventSource !== 'function') { status('This browser cannot stream.'); return; }
    var es = new EventSource('/api/next/ticks/stream?epoch=' + encodeURIComponent(S.tEpoch) + '&since=' + S.tSeq); S.es = es; S.reqs++;
    es.addEventListener('t', function (ev) {
      var m; try { m = JSON.parse(ev.data); } catch (e) { return; }
      var first = +m.s, rows = Array.isArray(m.a) ? m.a : [];
      if (first > S.tSeq + 1) { S.gaps++; connect(); return; }                       // a hole: the PC replays from our last seq
      var fresh = rows.slice(Math.max(0, S.tSeq + 1 - first));
      if (fresh.length) { S.lab.addTrades(fresh); S.tSeq = first + rows.length - 1; schedule(); }
      S.backoff = 1000;
    });
    es.addEventListener('hb', function () { S.lastHb = Date.now(); });
    es.addEventListener('reset', function () { S.resets++; stopTrades(); S.lab.reset(); loadTrades(); loadBook(); });
    es.addEventListener('bye', function () { connect(); });
    es.onerror = function () { try { es.close(); } catch (e) { /* none */ } if (S.es === es) { S.es = null; setTimeout(function () { if (S.mode === 'live' && !S.es) connect(); }, S.backoff); S.backoff = Math.min(30000, S.backoff * 2); } };
  }
  function stopTrades() { if (S.es) { try { S.es.close(); } catch (e) { /* none */ } S.es = null; } }
  function loadBook() {
    clearTimeout(S.dTimer);
    return getJSON('/api/next/depth/history?n=2400', 10000).then(function (h) {
      if (S.mode !== 'live') return;
      if (!h || !h.ok) { S.src.d = 'not connected (' + ((h && h.why) || 'no answer') + ')'; schedule(); S.dTimer = setTimeout(loadBook, 15000); return; }
      S.dEpoch = h.epoch; S.dSeq = h.seq || 0; S.src.d = (h.src || 'no depth file today') + (h.file ? ' · ' + h.file : '');
      S.lab.addBook((h.rows || []).map(function (r) { return r.slice(1); }));
      schedule(); S.dTimer = setTimeout(pollBook, 1000);
    });
  }
  function pollBook() {
    if (S.mode !== 'live') return;
    if (document.hidden) { S.dTimer = setTimeout(pollBook, 3000); return; }
    getJSON('/api/next/depth/since?epoch=' + encodeURIComponent(S.dEpoch) + '&seq=' + S.dSeq, 8000).then(function (r) {
      if (S.mode !== 'live') return;
      if (r && r.reset) { S.resets++; return loadBook(); }
      if (r && r.ok && Array.isArray(r.rows)) { if (r.rows.length) { S.lab.addBook(r.rows.map(function (x) { return x.slice(1); })); S.dSeq = r.seq; schedule(); } }
      S.dTimer = setTimeout(pollBook, 1000);
    });
  }
  function live() {
    S.mode = 'live'; $('labLive').setAttribute('aria-pressed', 'true'); $('labDay').setAttribute('aria-pressed', 'false'); $('labDayRow').hidden = true;
    stopLive(); S.lab.reset(); S.tSeq = 0; S.dSeq = 0; status('Live from your PC: the last 30 minutes, updating.');
    loadTrades(); loadBook();
  }
  // ---------------------------------------------------------------- a recorded day
  function dayMode() {
    S.mode = 'day'; stopLive(); $('labLive').setAttribute('aria-pressed', 'false'); $('labDay').setAttribute('aria-pressed', 'true'); $('labDayRow').hidden = false;
    status('Asking the PC which days it has...');
    getJSON('/api/next/depth/days', 10000).then(function (r) {
      var sel = clear($('labDaySel'));
      if (!r || !r.ok || !r.days || !r.days.length) { sel.appendChild(el('option', '', 'none stored')); status('The PC has no recorded day: ' + ((r && r.why) || 'nothing stored yet')); return; }
      r.days.forEach(function (d) { var o = el('option', '', d.day + (d.depth ? '' : ' (prints only)') + (d.ticks ? '' : ' (book only)')); o.value = d.day; sel.appendChild(o); });
      status(r.days.length + ' recorded days on the PC. Pick one and press Load.');
    });
  }
  function loadDay() {
    var day = $('labDaySel').value, start = $('labStart').value, mins = $('labMins').value;
    if (!day) return;
    status('Loading ' + day + ' ' + start + ' ET for ' + mins + ' min (up to ~10 s)...');
    getJSON('/api/next/depth/day?day=' + encodeURIComponent(day) + '&start=' + encodeURIComponent(start) + '&mins=' + encodeURIComponent(mins), 60000).then(function (r) {
      if (S.mode !== 'day') return;
      if (!r || !r.ok) { status('Not loaded: ' + ((r && r.why) || 'the PC did not answer')); return; }
      S.lab.reset(); S.lab.addTrades(r.ticks || []); S.lab.addBook(r.depth || []); S.sym = r.sym ? r.sym + ' (by the roll rule)' : '';
      S.src.t = r.ticks_src || 'no prints stored for this window'; S.src.d = (r.depth_src || 'no book stored for this window') + (r.depth_step > 1 ? ' · every ' + r.depth_step + 'th snapshot (flow summed)' : '');
      status(day + ' ' + start + ' ET + ' + mins + ' min: ' + (r.ticks || []).length.toLocaleString('en-US') + ' prints' + (r.ticks_cut ? ' (cut to the last 60,000)' : '') + ', ' + (r.depth || []).length.toLocaleString('en-US') + ' book snapshots.');
      paint();
    });
  }

  function start() {
    var st = $('labStart'); for (var m = 0; m < 1440; m += 30) { var o = el('option', '', (m < 600 ? '0' : '') + Math.floor(m / 60) + ':' + (m % 60 ? '30' : '00')); o.value = o.textContent; if (m === 570) o.selected = true; st.appendChild(o); }
    research(null);
    if (!S.priv) {
      $('labOff').hidden = false; $('labMode').textContent = 'Public · private link only'; $('labMode').dataset.mode = 'pub';
      S.ready = true; $('lab').dataset.state = 'ready'; return;                                   // no request at all on the public site
    }
    $('labPriv').hidden = false; $('labMode').textContent = 'Private link'; $('labMode').dataset.mode = 'priv';
    $('labLive').addEventListener('click', live); $('labDay').addEventListener('click', dayMode); $('labLoad').addEventListener('click', loadDay);
    $('labBucket').addEventListener('change', paint); $('labLarge').addEventListener('change', paint);
    window.addEventListener('resize', schedule);
    // the PC's nightly order-flow verdicts ride the shared status post: loaded on the private link only
    ['../pc_feed.js?v=n14', 'nqfeed.js?v=3'].reduce(function (p, src) { return p.then(function () { return new Promise(function (res) { var s = document.createElement('script'); s.src = src; s.onload = s.onerror = function () { res(); }; document.head.appendChild(s); }); }); }, Promise.resolve())
      .then(function () { var F = window.NQ_FEED; if (!F) return; var draw = function (j) { if (j && j.ods) research(j.ods); }; try { draw(F.cached()); if (F.on) F.on(draw); } catch (e) { /* none */ } });
    live();
    setTimeout(function () { if (!S.ready) paint(); }, 4000);
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
})();
