/* MARKETS view (day-ascend-mkt 2026-12-09, PROJECT ASCEND 3.4). Rules in mktcore.js (pure, node-tested: tests/test_nq_markets.py).
   Reads (GET only): markets_daily.json, news_week.json, econ_calendar.json, data_health.json (site files), the shared PC status post
   (window.NQ_FEED, its age only) and, ONLY on the private link (/site/... or ?priv=1), /api/next/markets/snapshot every 5 s while the
   page is visible. Never a made-up price: no data = a plain sentence. textContent only. */
(function () {
  'use strict';
  var M = window.MKTCORE, $ = function (id) { return document.getElementById(id); };
  var S = { priv: /^\/site\//.test(location.pathname) || /[?&]priv=1\b/.test(location.search), daily: null, week: null, econ: null, dh: null,
    snap: null, snapAt: 0, snapErr: '', polls: 0, ready: false, timer: 0, drawn: 0 };
  window.MARKETS = { ready: function () { return S.ready; }, state: function () { return { priv: S.priv, polls: S.polls, snap: !!S.snap, rows: S.rows || [], fixture: !!(S.snap && S.snap.fixture) }; } };

  function el(tag, cls, txt) { var e = document.createElement(tag); if (cls) e.className = cls; if (txt != null) e.textContent = txt; return e; }
  function clear(n) { while (n.firstChild) n.removeChild(n.firstChild); return n; }
  function getJSON(url, ms) {
    var ac = typeof AbortController === 'function' ? new AbortController() : null, t = ac ? setTimeout(function () { ac.abort(); }, ms || 8000) : 0;
    return fetch(url, { cache: 'no-store', signal: ac ? ac.signal : undefined }).then(function (r) { return r.ok ? r.json() : { ok: false, why: 'HTTP ' + r.status }; })
      .catch(function () { return null; }).then(function (v) { clearTimeout(t); return v; });
  }
  function nowS() { return Date.now() / 1000; }
  function builtT(s) {
    var m = /^(\d{4})-(\d\d)-(\d\d)(?:[ T](\d\d):(\d\d))?/.exec(String(s || ''));
    if (!m) return null;
    if (/Z$|[+-]\d\d:?\d\d$/.test(String(s))) { var t = Date.parse(s); return isFinite(t) ? t / 1000 : null; }
    return M.fromET(+m[1], +m[2], +m[3], m[4] ? +m[4] : 12, m[5] ? +m[5] : 0);
  }

  // ---------------------------------------------------------------- the clock, CME, roll, sessions (every second)
  function ringSvg(frac, open) {
    var ns = 'http://www.w3.org/2000/svg', svg = document.createElementNS(ns, 'svg'), r = 26, c = 2 * Math.PI * r;
    svg.setAttribute('viewBox', '0 0 64 64'); svg.setAttribute('aria-hidden', 'true');
    var a = document.createElementNS(ns, 'circle'); a.setAttribute('cx', 32); a.setAttribute('cy', 32); a.setAttribute('r', r); a.setAttribute('fill', 'none'); a.setAttribute('stroke', '#2f3236'); a.setAttribute('stroke-width', 6);
    var b = document.createElementNS(ns, 'circle'); b.setAttribute('cx', 32); b.setAttribute('cy', 32); b.setAttribute('r', r); b.setAttribute('fill', 'none');
    b.setAttribute('stroke', open ? '#77db89' : '#3c3f43'); b.setAttribute('stroke-width', 6); b.setAttribute('stroke-linecap', 'round');
    b.setAttribute('stroke-dasharray', (c * Math.max(0, Math.min(1, frac))).toFixed(1) + ' ' + c.toFixed(1)); b.setAttribute('transform', 'rotate(-90 32 32)');
    svg.appendChild(a); svg.appendChild(b); return svg;
  }
  function tick() {
    var t = nowS(), p = M.etParts(t), z = function (n) { return (n < 10 ? '0' : '') + n; };
    $('mkClock').textContent = z(p.h) + ':' + z(p.mi) + ':' + z(p.s);
    $('mkDay').textContent = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'][p.wd] + ' ' + p.mo + '/' + p.d + ' · New York time';
    var g = M.globex(t), gx = $('mkGx');
    gx.dataset.s = g; gx.textContent = g === 'open' ? 'CME open' : g === 'halt' ? 'CME daily halt' : 'CME closed';
    var r = M.roll(t), rl = $('mkRoll');
    if (r) {
      clear(rl); rl.appendChild(document.createTextNode('NQ front: ')); rl.appendChild(el('b', '', M.symLabel(r.front)));
      rl.appendChild(document.createTextNode(' · ' + r.text + ' · ' + r.rule + '.'));
      if (r.days <= 2) rl.dataset.soon = '1'; else delete rl.dataset.soon;
    }
    if (t - S.drawn >= 15 || !$('mkSess').firstChild) {
      S.drawn = t;
      var box = clear($('mkSess'));
      M.sessions(t).forEach(function (s) {
        var dur = ((s.to - s.from + 1440) % 1440) * 60, frac = s.open && s.at ? 1 - (s.at - t) / dur : 0;
        var d = el('div', 'ring'); if (s.open) d.dataset.open = '1';
        d.appendChild(ringSvg(frac, s.open)); d.appendChild(el('b', '', s.name)); d.appendChild(el('span', '', s.hours)); d.appendChild(el('em', '', s.text));
        box.appendChild(d);
      });
      drawCal(t);
    }
  }

  // ---------------------------------------------------------------- the data cards
  /** file names out, dates a person reads (q-charts 12-26); mktcore keeps the exact source strings */
  var MO = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'], WD = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
  function say(s) {
    return String(s == null ? '' : s).replace(/\s*\([\w./-]+\.(?:json|csv)\)/g, '').replace(/(?:[\w.-]+\/)*[\w.-]+\.(?:json|csv)\s*/g, '')
      .replace(/\b(\d{4})-(\d\d)-(\d\d)\b/g, function (m, y, o, d) { return WD[new Date(Date.UTC(+y, +o - 1, +d)).getUTCDay()] + ' ' + MO[+o - 1] + ' ' + (+d); })
      .replace(/^\((.*)\)$/, '$1').replace(/TradingView CME (?:NQ1!|ES1!)/g, 'TradingView').replace(/ ?\+ the PC's NinjaTrader bars/, ' and your PC').replace(/session\(s\)/g, 'session').replace(/\. : 1 session with holes/, '. 1 session has a hole').replace(/(\d+) amber of (\d+) checks/, '$1 of $2 checks need a look').trim();
  }
  function drawRows(t) {
    var rows = M.rows({ priv: S.priv, snap: S.snap, snapAt: S.snapAt, snapErr: S.snapErr, daily: S.daily }, t), box = clear($('mkRows'));
    S.rows = rows.map(function (r) { return { root: r.root, state: r.state, px: r.px }; });
    var groups = {}, order = [];                       // markets without a price for the SAME reason: one compact block, the reason once
    rows.forEach(function (r) { if ((r.state === 'off' || r.state === 'private') && r.reason) { if (!groups[r.reason]) { groups[r.reason] = []; order.push(r.reason); } groups[r.reason].push(r); } });
    rows.forEach(function (r) {
      if ((r.state === 'off' || r.state === 'private') && r.reason && groups[r.reason].length > 1) return;
      var d = el('div', 'row'); d.dataset.state = r.state; d.dataset.root = r.root;
      d.appendChild(el('span', 'r', r.label));
      d.appendChild(el('span', 'n', r.name));
      var pv = el('span', 'p', r.px);
      var pill = el('span', 'pill', r.state === 'live' ? 'LIVE' : r.state === 'recent' ? 'RECENT' : r.state === 'stale' ? 'OLD' : r.state === 'daily' ? 'DAILY' : r.state === 'private' ? 'PRIVATE' : 'NOT CONNECTED');
      pill.dataset.s = r.state === 'recent' || r.state === 'stale' ? 'daily' : r.state; pv.appendChild(pill); d.appendChild(pv);
      if (r.chg) d.appendChild(el('span', 'c ' + (r.tone || 'flat'), r.chg + ' (' + r.chgPct + ')'));
      var f = [r.sym, r.fresh, r.vs, r.spread, r.why, r.src ? 'source: ' + say(r.src) : ''].filter(Boolean).join(' · ');
      if (r.state === 'daily') f = say(r.fresh).replace(/^daily close (.*) \(complete session, delayed\)$/, 'Close of $1') + (r.vs ? ', ' + say(r.vs).replace(/ close /, ' on ') : '') + '. From ' + say(r.src) + '.';
      d.appendChild(el('span', 'f', f));
      box.appendChild(d);
    });
    order.forEach(function (k) {
      var g = groups[k]; if (g.length < 2) return;
      var d = el('div', 'grp'); d.dataset.state = g[0].state;
      g.forEach(function (r) { var b = el('b', '', r.root); b.title = r.name + (r.sym ? ' · ' + r.sym : ''); d.appendChild(b); });
      d.appendChild(el('p', '', g[0].state === 'private' ? g.map(function (r) { return r.name; }).join(', ') + ': live prices only on your PC link, once the PC records them. No free source for them here.' : 'Not connected: ' + k + ' (' + g.map(function (r) { return r.name; }).join(', ') + ')'));
      box.appendChild(d);
    });
    $('insSub').textContent = S.priv ? 'Live from your PC’s NinjaTrader recorders (private link). Change = vs the last trade before 17:00 ET, not the official settlement.'
      : 'Closes of finished days. For live prices, open this page over your PC link.';
  }
  function tile(box, o) {
    var d = el('div', 'tile'); d.dataset.state = o.state || 'ok';
    d.appendChild(el('h3', '', o.name)); d.appendChild(el('div', 'v', o.v));
    if (o.chg || o.note) d.appendChild(el('div', 'w ' + (o.tone || ''), o.chg || o.note));
    var s = [o.date ? 'Close of ' + say(o.date) : '', say(o.src)].filter(Boolean).join(' · '); if (s) d.appendChild(el('div', 's', s));
    box.appendChild(d);
  }
  function drawVol(t) { var box = clear($('mkVol')); M.vol(S.daily, S.snap, t).forEach(function (o) { tile(box, o); }); }
  function drawLiq(t) {
    var box = clear($('mkLiq')), L = M.liquidity(S.snap, t, S.priv);
    if (L.state === 'private' || L.state === 'off') { tile(box, { name: 'NQ spread', v: '-', state: 'missing', note: L.state === 'private' ? 'private link only' : 'not connected' }); tile(box, { name: 'Top-5 depth', v: '-', state: 'missing', note: L.state === 'private' ? 'private link only' : 'not connected' }); $('mkLiqSrc').textContent = L.text; return; }
    tile(box, { name: 'NQ spread', v: L.spread, state: L.state === 'stale' ? 'old' : 'ok', note: 'best ask − best bid' });
    tile(box, { name: 'Top-5 bid / ask', v: (L.bid5 == null ? '-' : L.bid5) + ' / ' + (L.ask5 == null ? '-' : L.ask5), state: L.state === 'stale' ? 'old' : 'ok', note: 'contracts resting' });
    tile(box, { name: 'Book imbalance', v: L.imbText, state: L.state === 'stale' ? 'old' : 'ok', note: '(bid5 − ask5) ÷ (bid5 + ask5)', tone: L.imb > 0 ? 'up' : L.imb < 0 ? 'down' : 'flat' });
    $('mkLiqSrc').textContent = L.text;
  }
  function drawCal(t) {
    var c = M.calendar(S.week, S.econ, t), box = clear($('mkCal'));
    if (!S.week && !S.econ) box.appendChild(el('li', '', 'The calendar files did not load.'));
    else if (!c.events.length) box.appendChild(el('li', '', 'No high-impact US release in the next 7 days on file.'));
    c.events.forEach(function (e) {
      var li = el('li'); if (e.soon) li.dataset.soon = '1';
      li.appendChild(el('b', '', e.title)); li.appendChild(el('span', 'i', e.in)); li.appendChild(el('span', 'w', e.when));
      box.appendChild(li);
    });
    $('mkCalSrc').textContent = (c.sources.length ? 'From the US release calendars.' : 'No calendar on file.') + (c.medium ? ' ' + c.medium + ' smaller release' + (c.medium === 1 ? '' : 's') + ' not listed.' : '') + (c.short ? ' ' + say(c.short).replace(/^./, function (x) { return x.toUpperCase(); }) + '.' : '');
  }
  function drawHealth(t) {
    var F = window.NQ_FEED, post = null; try { post = F && F.cached(); } catch (e) { post = null; }
    var d = S.daily, src = [
      { name: 'PC report', t: post && +post.t || null, maxAge: 30 * 60, why: 'no PC report read yet' },
      { name: 'Daily closes', t: d && builtT(d.built), maxAge: 36 * 3600, why: 'did not load', note: d && d.nq && d.nq.rows && d.nq.rows.length ? 'NQ to ' + say(d.nq.rows[d.nq.rows.length - 1][0]) : '' },
      { name: 'US release calendar', t: S.week && builtT(S.week.built), maxAge: 8 * 86400, why: 'did not load' },
      { name: 'Economic calendar', t: S.econ && builtT(S.econ.built), maxAge: 8 * 86400, why: 'did not load' },
      { name: 'Price files check', t: S.dh && (+S.dh.built_t || builtT(S.dh.built)), maxAge: 3 * 86400, why: 'did not load', note: S.dh && say(S.dh.say) }
    ];
    if (S.priv) {
      src.unshift({ name: 'Private link: PC markets snapshot', t: S.snap ? S.snapAt / 1000 : null, maxAge: 30, why: S.snapErr || 'the PC did not answer' });
      var rec = S.snap && S.snap.recorders;
      if (rec) {
        src.push({ name: 'Tick recorder (LE_TickRec)', t: rec.ticks_flag ? t : null, maxAge: 60, why: 'switched off (python -m engine.tickrec enable)', note: (rec.instruments || []).join(', ') });
        var dr = rec.depth || {};
        src.push({ name: 'Book recorder (LE_DepthRec)', t: dr.t ? Date.parse(dr.t) / 1000 : null, maxAge: 120, why: 'no status line: not installed or NinjaTrader closed (python -X utf8 -m engine.wsbrain setup, then F5)', note: dr.depth ? 'depth ' + dr.depth + (dr.low_disk === '1' ? ' · LOW DISK' : '') : '' });
      }
    } else src.unshift({ name: 'Private link', t: null, why: 'not used on the public site (open this page over your PC link for live prices)' });
    var box = clear($('mkHealth'));
    M.health(src, t).forEach(function (h) { var li = el('li'); li.dataset.s = h.state; var w = el('span', '', h.name); w.appendChild(el('small', '', h.text)); li.appendChild(w); box.appendChild(li); });
  }
  function drawNa() {
    var box = clear($('mkNa'));
    M.unavailable().forEach(function (u) { var li = el('li'); li.dataset.s = 'off'; var w = el('span', '', u.name); w.appendChild(el('small', '', u.why)); li.appendChild(w); box.appendChild(li); });
  }
  function drawAll() {
    var t = nowS();
    drawRows(t); drawVol(t); drawLiq(t); drawCal(t); drawHealth(t);
    var mode = $('mkMode'); mode.dataset.mode = S.priv ? 'priv' : 'pub';
    mode.textContent = S.priv ? (S.snap ? 'Private link · live' : 'Private link · no answer') : 'Public · daily only';
    $('mkFixture').hidden = !(S.snap && S.snap.fixture);
  }

  // ---------------------------------------------------------------- the private link
  function poll() {
    if (!S.priv) return;
    if (document.hidden) { S.timer = setTimeout(poll, 5000); return; }
    getJSON('/api/next/markets/snapshot', 8000).then(function (j) {
      S.polls++;
      if (j && j.ok) { S.snap = j; S.snapAt = Date.now(); S.snapErr = ''; }
      else { S.snapErr = j ? (j.why || 'the PC said no') : 'the PC did not answer (Tailscale on? the bot server running?)'; if (S.snap && Date.now() - S.snapAt > 60000) S.snap = null; }
      drawAll();
      $('mkStatus').textContent = S.snap ? 'PC answered ' + M.ageText((Date.now() - S.snapAt) / 1000) : S.snapErr;
      S.timer = setTimeout(poll, 5000);
    });
  }

  function start() {
    drawNa(); tick();
    setInterval(tick, 1000);
    setInterval(function () { drawAll(); }, 15000);
    Promise.all(['markets_daily.json', 'news_week.json', 'econ_calendar.json', 'data_health.json'].map(function (f) { return getJSON(f, 8000); })).then(function (v) {
      S.daily = v[0] && v[0].kind === 'markets-daily' ? v[0] : null; S.week = v[1]; S.econ = v[2]; S.dh = v[3];
      drawAll(); S.ready = true; $('mk').dataset.state = 'ready';
      $('mkStatus').textContent = S.priv ? 'Asking your PC...' : 'Public site: no live price is requested.';
      poll();
    });
    window.addEventListener('nq-feed', function () { drawHealth(nowS()); });
    var F = window.NQ_FEED; if (F && F.on) { try { F.on(function () { drawHealth(nowS()); }); } catch (e) { /* none */ } }
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
})();
