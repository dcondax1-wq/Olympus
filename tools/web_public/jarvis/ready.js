/* JARVIS READY (12-30 night): his own data is in memory before he asks, and nothing can make a question wait long. The first script of renaissance/more.html; it sits in front of fetch().
 *
 *   one fetch per file       every reader of a site's .json file shares one answer, whatever ?t= or cache option it asks with (they used to load home.json three times on every open)
 *   ready before he asks     HOT, the files behind most questions, are fetched once JARVIS can answer, four at a time, and once more when he comes back to the page after two minutes
 *   while a question runs    a file that is here answers at once and is looked at again behind it when it is over a minute old; a file that is late or cannot come (LIMIT) = the copy from memory or, with
 *                            no signal, the last good copy on this phone; an outside address (the PC's posts on ntfy, GitHub) gets OUT ms, and one that did not answer just now is not waited for again
 *   no question running      everything as before: a ?t= request is a fresh one, two within 15 seconds share it
 * Never touched: requests with a body or their own headers (keys, his private notes), streams, other kinds of files. status_feed.json and live.json never come from an old copy: they would look live.
 * No timer runs here, so a page nobody looks at costs nothing. Tests: tests/test_jarvis_ready.mjs; how fast: node tools/speed/jarvis_speed.cjs --far hang
 *   window.JREADY = { asking() -> n, files() -> how many are in memory, warm() -> Promise, ready: Promise (the first time all of them were asked for), stats: { net, mem, kept, late } } */
(function (W) {
  'use strict';
  var F = W.fetch; if (!F || !W.Response || W.JREADY) return;
  var LIMIT = 900, OUT = 700, LONG = 3500, SHARE = 15e3, AGAIN = 6e4, OLD = 6e5, REST = 3e4, M = {}, X = {}, asking = 0, stats = { net: 0, mem: 0, kept: 0, late: 0 }, HERE = W.location;
  var SITE = new URL('../', (document.currentScript && document.currentScript.src) || HERE.href).pathname, LIVE = /\/(?:status_feed|live)\.json$/, OUTSIDE = /^https:\/\/(?:ntfy\.sh\/[\w-]+\/json\?(?:.*&)?poll=1|raw\.githubusercontent\.com\/|api\.github\.com\/repos\/[^?]*\/contents\/live\.json)/;
  var HOT = ('home.json board/board.json money/truth.json business/decisions.json trading/trades.json business/accounts.json renaissance/trading_state.json pc_off.json nq/news_week.json nq/week_review.json business/goals.json business/plan.json '
    + 'kalshi.json nq/hubs/index.json nq/hubs/dayplan.json nq/hubs/today_grade.json nq/hubs/scores.json nq/hubs/news.json nq/hubs/bell.json nq/hubs/earnings.json nq/hubs/rates.json nq/hubs/vol.json nq/hubs/gamma.json nq/hubs/liquidity.json '
    + 'nq/hubs/intermarket.json nq/hubs/twin_days.json nq/hubs/twins.json nq/hubs/edge.json nq/hubs/orderflow.json nq/hubs/crawler.json nq/hubs/brain_summary.json nq/hubs/events.json nq/hubs/terrain.json nq/hubs/spider_signals.json nq/hubs/liq_walls.json '
    + 'nq/hubs/portfolio.json nq/hubs/research.json nq/hubs/stock_factors.json nq/data_health.json nq/roi.json nq/missed_ledger.json nq/brief.json jarvis/meaning-ask.json jarvis/strategy-facts.json business/atlas_only.json business/forecast.json business/dash.json '
    + 'business/work.json ledger/rules.json edge.json money/index.json odeon/trades_lite.json fates/jarvis.json kalshi/k8.json kalshi/cloud_paper.json kalshicity/edges.json kalshicity/ledger.json research/hub.json renaissance/agency_bot.json '
    + 'agency/offers/offers.json agency/portal/price.json agency/portal/scripts.json agency/callscript.json agency/callrules.json agency/expert/playbook.json agency/leads/summary.json agency/demos/summary.json agency/showcase/brand.json videos/list.json videos/videos.json').split(' ');
  function now() { return Date.now(); }
  function same(h) { return new Response(h.buf.slice(0), { status: 200, headers: h.head }); }
  function late(ms) { return new Promise(function (ok) { setTimeout(function () { ok(null); }, ms); }); }
  function keep(href, r) {                                          // a ?t= request is never stored by the site's worker (sw.js): the plain address gets a copy for the times with no signal
    try { if (!W.caches || !navigator.serviceWorker || !navigator.serviceWorker.controller || LIVE.test(href)) return; caches.keys().then(function (k) { k = k.filter(function (x) { return /^le-public-/.test(x); }).pop(); return k && caches.open(k).then(function (c) { return c.put(href, r); }); }).catch(function () {}); } catch (e) { /* no copy */ }
  }
  /** the last good copy on this phone, when neither memory nor the site has it */
  function saved(href) { return !W.caches || LIVE.test(href) ? Promise.resolve(null) : caches.match(href, { ignoreSearch: true }).then(function (r) { if (r) stats.kept++; return r || null; }).catch(function () { return null; }); }
  /** asks the site; whoever wants the file meanwhile gets this one. The caller's own time limit never ends it for the others */
  function load(a, u, o, t) {
    var k = a.pathname, h = M[k] || (M[k] = {}), c = {}, n; for (n in o || {}) if (n !== 'signal') c[n] = o[n];
    stats.net++; var p = F.call(W, u, c).then(function (r) { return r.ok ? r.arrayBuffer().then(function (b) {
      h.buf = b; h.head = { 'content-type': r.headers.get('content-type') || 'application/json' }; if (r.headers.get('x-le-cache')) h.head['x-le-cache'] = '1'; h.at = now(); h.fresh = t; h.gone = 0; if (t && !h.kept) { h.kept = 1; keep(a.origin + k, same(h)); } return null; }) : ((h.gone = now()), r); });
    var mine = h.p = p.then(function (r) { if (h.p === mine) h.p = null; return r || same(h); }, function (e) { if (h.p === mine) h.p = null; h.gone = now(); throw e; }); h.pt = t; h.ps = now(); mine.catch(function () {}); return mine;
  }
  function give(p) { return p.then(function (r) { return r.clone(); }); }
  function stop(s, p) {
    if (!s) return p; return new Promise(function (ok, no) { function off() { no(new DOMException('Aborted', 'AbortError')); } if (s.aborted) return off(); s.addEventListener('abort', off, { once: true }); p.then(ok, no); });
  }
  function site(a, u, o, t) {
    var h = M[a.pathname], age = h && h.buf ? now() - h.at : Infinity;
    if (age < SHARE && (h.fresh || !t)) { stats.mem++; return Promise.resolve(same(h)); }
    if (asking && age < (LIVE.test(a.pathname) ? AGAIN : OLD)) { stats.mem++; if (age > AGAIN && !h.p) load(a, a.pathname, { cache: 'no-cache' }, true); return Promise.resolve(same(h)); }
    if (asking && h && !h.buf && h.gone && now() - h.gone < REST && !h.p) return saved(a.href).then(function (r) { return r || new Response('', { status: 404 }); });      // it was not there a moment ago: not asked for again in every answer
    var p = h && h.p && (h.pt || !t || asking) ? h.p : load(a, u, o, t); if (!asking) return give(p);
    var old = function () { stats.late++; h = M[a.pathname]; return h && h.buf && !LIVE.test(a.pathname) ? same(h) : saved(a.href); };
    return Promise.race([give(p).then(function (r) { return r.ok ? r : old().then ? old().then(function (s) { return s || r; }) : r; }, function (e) { return Promise.resolve(old()).then(function (s) { if (s) return s; throw e; }); }),
      late(LIMIT).then(function () { return Promise.resolve(old()).then(function (s) { return s || give(p); }); })]);
  }
  /** an outside address: one request however many ask; what came in the last 20 s is used again. In a question it gets OUT ms, also when it was asked before the question began, then the answer goes on without
   *  it (what arrives later is there for the next one). No question: LONG ms. A host that failed just now is not asked again under its next address: the four tries of pc_feed.js used to wait one after another */
  var waits = [];                                                   // the readers of outside addresses that wait right now: { no, host }
  function hurry() { setTimeout(function () { if (!asking) return; waits.splice(0).forEach(function (w) { stats.late++; w.H.slow = now(); w.no(new TypeError('no answer yet from ' + w.host)); }); }, OUT); }
  function out(u, o) {
    var h = X[u] || (X[u] = {}), host = u.split('/')[2], H = X[host] || (X[host] = {}), t = now(); if (h.buf && t - h.at < 2e4) { stats.mem++; return Promise.resolve(same(h)); }
    if (t - (H.bad || 0) < (asking ? REST : 8e3) || (asking && t - (H.slow || 0) < REST)) return Promise.reject(new TypeError('no answer from ' + host));
    if (!h.p) {
      var c = {}, n; for (n in o || {}) if (n !== 'signal') c[n] = o[n]; stats.net++; var mine = h.p = F.call(W, u, c).then(function (r) { return r.arrayBuffer().then(function (b) { H.bad = H.slow = 0; if (!r.ok) return new Response(b, { status: r.status }); h.buf = b; h.head = { 'content-type': r.headers.get('content-type') || 'application/json' }; h.at = now(); return same(h); }); });
      mine.catch(function () { H.bad = now(); }).then(function () { if (h.p === mine) h.p = null; });
    }
    return new Promise(function (ok, no) {
      var w = { no: no, host: host, H: H }, end = function () { var i = waits.indexOf(w); if (i >= 0) waits.splice(i, 1); clearTimeout(tm); }, tm = setTimeout(function () { end(); stats.late++; H[asking ? 'slow' : 'bad'] = now(); no(new TypeError('no answer yet from ' + host)); }, asking ? OUT : LONG);
      waits.push(w); give(h.p).then(function (r) { end(); ok(r); }, function (e) { end(); no(e); });
    });
  }
  function plain(u, h) { return OUTSIDE.test(u) && Object.keys(h).every(function (k) { return k.toLowerCase() === 'accept'; }); }      // no key in it: data.js asks GitHub for live.json this way
  W.fetch = function (u, o) {
    try {
      if (typeof u !== 'string' && !(u instanceof URL)) return F.apply(W, arguments); u = String(u); if (o && ((o.headers && !plain(u, o.headers)) || o.body || (o.method && o.method !== 'GET'))) return F.apply(W, arguments);
      var a = new URL(u, HERE.href), t = /^\?t=\d+$/.test(a.search); if (OUTSIDE.test(a.href)) return stop(o && o.signal, out(a.href, o));
      if (a.origin !== HERE.origin || !/\.json$/.test(a.pathname) || (a.search && !t)) return F.apply(W, arguments); return stop(o && o.signal, site(a, u, o, t));
    } catch (e) { return F.apply(W, arguments); }
  };
  /* ---- before he asks */
  var warmed = 0, again = null, done, first = new Promise(function (ok) { done = ok; });
  function warm() {
    if (again) return again; warmed = now(); var L = HOT.slice(), one = function () { var f = L.shift(); if (!f || document.hidden || navigator.onLine === false) return Promise.resolve(); var a = new URL(SITE + f, HERE.origin), h = M[a.pathname]; if (h && (h.p || (h.buf && now() - h.at < AGAIN))) return one(); return load(a, a.pathname, { cache: 'no-cache', priority: 'low' }, true).then(one, one); };
    return (again = Promise.all([one(), one(), one(), one()]).then(function () { again = null; }));
  }
  document.addEventListener('visibilitychange', function () { if (!document.hidden && warmed && now() - warmed > 12e4) setTimeout(warm, 300); });
  /* ---- while a question runs */
  function wrap(J) {
    if (!J || !J.ask || J.ready_) return; J.ready_ = true; var was = J.ask;
    J.ask = function () { if (!asking++) { hurry(); try { W.dispatchEvent(new Event('jarvis:asking')); } catch (e) { /* an old browser */ } } var p; try { p = Promise.resolve(was.apply(J, arguments)); } catch (e) { asking--; throw e; } return p.finally(function () { asking--; }); };
  }
  var smart = W.JARVIS_SMART; wrap(smart);                          // wrapped the moment chain.js puts it there, so a question asked at once counts too
  try { Object.defineProperty(W, 'JARVIS_SMART', { configurable: true, enumerable: true, get: function () { return smart; }, set: function (J) { wrap(J); smart = J; } }); } catch (e) { /* below */ }
  addEventListener('jarvis:smart', function () { wrap(W.JARVIS_SMART); setTimeout(function () { warm().then(done, done); }, 60); });
  W.JREADY = { asking: function () { return asking; }, files: function () { return Object.keys(M).filter(function (k) { return M[k].buf; }).length; }, warm: warm, ready: first, stats: stats };
})(window);
