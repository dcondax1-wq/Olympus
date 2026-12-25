// CHART DATA (night-1225-chart-live): the one place the NQ chart gets its data from. Classic script (window.ChartData) + CommonJS for node tests
// (tests/test_chartdata.py). No DOM work, no trading, no account data. docs/CHART_LIVE_LINK.md.
//
//   var data = ChartData.create({ fetch, storage, now });      every option may be left out in a page
//   data.subscribe(function (state, why) { draw(state); });    why: 'reset' (a new picture) | 'bar' | 'tick' | 'age' (only the words / mode moved)
//   data.start(); ... data.stop();                             start() is safe to call twice; a hidden page stops asking by itself
//   data.state()                                               the shape of docs/CHART_1225.md, or null before the first picture
//   data.open('2026-12-22')  /  data.open(null)                one recorded session on purpose  /  back to "choose by itself"
//   data.setMock(list)                                         the plan lane's mock-ups (kept across updates of the same day)
//
// It chooses by itself: (a) the owner's private link to his PC when this phone has it (or the page is served by the PC itself, /site/),
// (b) the PC's public 5-minute candles, never newer than 10 minutes: OFF unless opts.publicPrices === 'delayed' (nq/terminal.js PUBLIC_PRICES:
// an open question for the owner, not decided here), (c) the last recorded session. Bars that did not change keep the same object, so a look can
// compare by identity. null = not recorded (v, d, cells of the hours without order flow): never a guess.
(function (root) {
  'use strict';
  var KEY = 'olympus.chartlink.v1', TF = 300, BUCKET = 2, DELAY_S = 600;
  var POLL_MS = 1000, TIMEOUT_MS = 4000, LOST_MS = 5000, AHEAD_S = 5, RETRY = [2000, 4000, 8000, 15000, 30000], DELAY_POLL_MS = 300000;
  var WD = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'], MO = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  var CLOSED = { '2026-12-25': 1, '2027-01-01': 1, '2027-03-26': 1, '2027-12-24': 1 };      // no Globex session (engine/tickrec.CME_CLOSED)
  var isObj = function (x) { return !!x && typeof x === 'object' && !Array.isArray(x); };
  var arr = function (x) { return Array.isArray(x) ? x : []; };
  var num = function (v) { return typeof v === 'number' && isFinite(v) ? v : null; };
  var two = function (n) { return ('0' + n).slice(-2); };

  // ------------------------------------------------------------------ New York wall time (as unix seconds, like nq/tqcore.js)
  var OFF = {}, DTF = null;
  function nyOffset(sec) {                                       // seconds to add to UTC; asked once per hour of data
    var k = Math.floor(sec / 3600);
    if (OFF[k] != null) return OFF[k];
    var o = {}, at = k * 3600;
    if (!DTF) DTF = new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', second: '2-digit', hourCycle: 'h23' });
    DTF.formatToParts(new Date(at * 1000)).forEach(function (p) { o[p.type] = +p.value; });
    return (OFF[k] = Date.UTC(o.year, o.month - 1, o.day, o.hour % 24, o.minute, o.second) / 1000 - at);
  }
  function wall(sec) { return sec + nyOffset(sec); }
  function dayOf(w) { return new Date(w * 1000).toISOString().slice(0, 10); }
  function sessionOf(w) { return dayOf(w + 6 * 3600); }          // 18:00 ET opens the next day's session
  function noon(day) { return Date.parse(day + 'T12:00:00Z') / 1000; }
  function weekday(day) { return WD[new Date(noon(day) * 1000).getUTCDay()]; }
  function minOf(w) { return Math.floor((w % 86400) / 60); }
  function clock(w) { var m = minOf(w), h = Math.floor(m / 60); return (h % 12 || 12) + ':' + two(m % 60) + (h < 12 ? ' AM' : ' PM'); }
  /** is the CME open at this New York wall time (Sun 18:00 to Fri 17:00, a break 17:00-18:00, no holiday sessions) */
  function marketOpen(w) {
    var dow = new Date(w * 1000).getUTCDay(), m = minOf(w);
    if (dow === 6 || (dow === 0 && m < 1080) || (dow === 5 && m >= 1020) || (m >= 1020 && m < 1080)) return false;
    return !CLOSED[sessionOf(w)];
  }
  function agoWords(s) { s = Math.max(0, Math.floor(s)); return s < 60 ? s + ' s' : s < 3600 ? Math.floor(s / 60) + ' min' : s < 86400 ? Math.floor(s / 3600) + ' h' : Math.floor(s / 86400) + (s < 172800 ? ' day' : ' days'); }

  // ------------------------------------------------------------------ bars
  function cellsOf(rows) {
    var out = [];
    arr(rows).forEach(function (r) { if (Array.isArray(r) && num(r[0]) != null && num(r[1]) != null && num(r[2]) != null && r[1] >= 0 && r[2] >= 0) out.push([r[0], r[1], r[2]]); });
    return out.sort(function (a, z) { return a[0] - z[0]; });
  }
  /** one bar from a row [t, o, h, l, c, v?, d?] (t already New York wall time), or null for junk */
  function bar(t, r, cells) {
    var p = [r[1], r[2], r[3], r[4]].map(num);
    if (num(t) == null || p.some(function (x) { return x == null || x <= 0; }) || p[1] < p[2] || p[0] > p[1] || p[0] < p[2] || p[3] > p[1] || p[3] < p[2]) return null;
    return { t: t, o: p[0], h: p[1], l: p[2], c: p[3], v: num(r[5]), d: num(r[6]), cells: cells || null };
  }
  function byTime(list) { return list.filter(Boolean).sort(function (a, z) { return a.t - z.t; }); }
  /** the footprint file (nq/of_strip.json) -> bars */
  function fromStrip(j) {
    if (!isObj(j) || !/^\d{4}-\d\d-\d\d$/.test(String(j.day))) return [];
    var t0 = Date.parse(j.day + 'T00:00:00Z') / 1000;
    return byTime(arr(j.bars).map(function (b) {
      var m = isObj(b) && /^(\d\d):(\d\d)$/.exec(String(b.t)); if (!m) return null;
      return bar(t0 + m[1] * 3600 + m[2] * 60, [0, b.o, b.h, b.l, b.c, b.v, b.d], cellsOf(b.cells));
    }));
  }
  /** a replay day file (true unix times, prices only) -> bars */
  function fromReplay(j) { return byTime(arr(j && j.bars).map(function (r) { return Array.isArray(r) && num(r[0]) != null ? bar(wall(r[0]), r) : null; })); }
  /** two sets of the same session: per bar the one that saw more volume wins (prices only always loses to order flow) */
  function merge(a, b) {
    var m = {}; a.forEach(function (x) { m[x.t] = x; });
    b.forEach(function (x) { var y = m[x.t]; if (!y || (x.v == null ? -1 : x.v) >= (y.v == null ? -1 : y.v)) m[x.t] = x; });
    return Object.keys(m).map(function (k) { return m[k]; }).sort(function (p, q) { return p.t - q.t; });
  }

  // ------------------------------------------------------------------ what the bars say
  function ext(list) { var h = -Infinity, l = Infinity; list.forEach(function (b) { if (b.h > h) h = b.h; if (b.l < l) l = b.l; }); return list.length ? { h: h, l: l } : null; }
  /** the day's levels: the day before (09:30-16:00), overnight (18:00-09:30), the first half hour. taken = the first bar that traded through it */
  function levels(bars, prev, prevDay) {
    var out = [], open = bars.length ? Date.parse(sessionOf(bars[bars.length - 1].t) + 'T00:00:00Z') / 1000 + 570 * 60 : 0, last = bars.length ? bars[bars.length - 1].t : 0;
    function add(id, name, x, from) {
      if (!x) return;
      [['h', 'high', 'above'], ['l', 'low', 'below']].forEach(function (k) {
        var px = x[k[0]], hit = null;
        for (var i = 0; i < bars.length && !hit; i++) if (bars[i].t >= from && (k[0] === 'h' ? bars[i].h > px : bars[i].l < px)) hit = bars[i];
        out.push({ id: id + k[0], name: name + ' ' + k[1], px: px, side: k[2], taken: hit ? hit.t : null });
      });
    }
    var rth = arr(prev).filter(function (b) { return minOf(b.t) >= 570 && minOf(b.t) < 960; });   // regular hours, as ATLAS and the order flow room read it
    if (prevDay && rth.length) add('pd', weekday(prevDay) + "'s", ext(rth), 0);
    if (last >= open) add('on', 'Overnight', ext(bars.filter(function (b) { return b.t < open; })), open);
    if (last >= open + 1800) add('or', 'First half hour', ext(bars.filter(function (b) { return b.t >= open && b.t < open + 1800; })), open + 1800);
    return out;
  }
  /** average price paid since the first recorded volume, and the volume at each price */
  function flow(bars) {
    var sv = 0, spv = 0, vw = [], m = {};
    bars.forEach(function (b) {
      if (b.cells) b.cells.forEach(function (r) { var v = r[1] + r[2]; sv += v; spv += (r[0] + BUCKET / 2) * v; m[r[0]] = (m[r[0]] || 0) + v; });
      if (sv > 0) vw.push([b.t, spv / sv]);
    });
    return { vwap: vw, profile: Object.keys(m).map(function (k) { return [+k, m[k]]; }).sort(function (a, z) { return a[0] - z[0]; }) };
  }
  /** the replay's trades: the bots' rules run on that day's real bars (src 'test'), not account fills. out = only when the file says stop or target */
  function trades(j) {
    var by = {}, out = [];
    arr(j && j.events).forEach(function (e) {
      if (!isObj(e) || !/^(LIT|ATLAS)$/.test(e.bot) || !e.id) return;
      if (e.kind === 'entry' && num(e.px) != null) out.push(by[e.id] = { bot: e.bot, side: e.side === 'short' ? 'short' : 'long', tIn: wall(e.t), in: e.px, stop: num(e.stop), target: num(e.target), tOut: null, out: null, r: null, src: 'test' });
      else if (e.kind === 'exit' && by[e.id]) { var x = by[e.id]; x.tOut = wall(e.t); x.r = num(e.r); x.out = e.how === 'STOP' ? x.stop : e.how === 'TARGET' ? x.target : null; }
    });
    return out;
  }

  // ------------------------------------------------------------------ the private link's address (kept on this phone only)
  var HOST = /^[a-z0-9](?:[a-z0-9-]{0,62})\.[a-z0-9](?:[a-z0-9-]{0,62})\.ts\.net$/;
  /** the PC's address from a pairing link, the QR's text or a typed address: 'https://<pc>.<tailnet>.ts.net[:port]', else null */
  function parsePair(text) {
    var s = String(text == null ? '' : text).trim(), m = /[#&?]pc=([^&\s]+)/.exec(s), u;
    if (m) { try { s = decodeURIComponent(m[1]); } catch (e) { return null; } }
    if (!/^[a-z]+:\/\//i.test(s)) s = 'https://' + s;
    try { u = new URL(s); } catch (e) { return null; }
    if (u.protocol !== 'https:' || u.username || u.password || !HOST.test(u.hostname)) return null;
    return 'https://' + u.hostname + (u.port ? ':' + u.port : '');
  }
  function store(s) { try { return s === undefined ? root.localStorage : s; } catch (e) { return null; } }
  function readPair(s) { try { var j = JSON.parse(store(s).getItem(KEY) || 'null'); return j ? parsePair(j.url) : null; } catch (e) { return null; } }
  function savePair(text, s) { var u = parsePair(text); if (!u) return null; try { store(s).setItem(KEY, JSON.stringify({ url: u })); return u; } catch (e) { return null; } }
  function clearPair(s) { try { store(s).removeItem(KEY); return true; } catch (e) { return false; } }

  // ------------------------------------------------------------------ the feed
  function create(opts) {
    var O = opts || {}, now = O.now || function () { return Date.now(); };
    var perf = root.performance, mono = O.mono || O.now || (perf && perf.now ? function () { return perf.now(); } : now);   // the phone's own watch: nobody can set it back
    var net = O.fetch || function (u, o) { return root.fetch(u, o); };
    var doc = O.document !== undefined ? O.document : (typeof document !== 'undefined' ? document : null);
    var win = O.window !== undefined ? O.window : (typeof window !== 'undefined' ? window : null);
    var later = O.setTimeout || function (f, ms) { return setTimeout(f, ms); }, cancel = O.clearTimeout || function (id) { clearTimeout(id); };
    var base = O.base || '';                                     // where of_strip.json and replay/ are (the page's own folder by default)
    var subs = [], cur = null, on = false, run = 0, timers = {}, picked = null, files = {};
    var core = null;                                             // the picture on screen: { src, day, bars, prev, prevDay, last, asOf, trades, sym }
    var mock = { day: null, list: [] };
    var L = { url: null, state: 'none', why: '', epoch: '', n: 0, off: 0, rtt: Infinity, okAt: 0, fails: 0, sym: '', busy: false, again: 0, okM: 0, lastMs: 0, newAt: 0, newM: 0 };
    function since(w, m) { return Math.max(now() - w, mono() - m); }                    // ms, by both clocks: the longer one counts (a phone's watch may stop while it sleeps)

    function hidden() { return !!(doc && doc.visibilityState === 'hidden'); }
    function linkUrl() {
      if (O.link !== undefined) return O.link;                   // tests / a page that hands it in
      if (win && win.location && /^\/site\//.test(win.location.pathname || '')) return '';   // the PC serves this page itself
      return readPair(O.storage);
    }
    function after(name, ms, f) { cancel(timers[name]); var r = run; timers[name] = later(function () { if (on && r === run && !hidden()) f(); }, ms); }

    // ---------------- telling the truth about age
    function truth(c) {
      var t = now() / 1000, open = marketOpen(wall(t));
      if (c.src === 'link') {
        var still = since(L.newAt, L.newM) / 1000, ahead = c.asOf - (t + L.off), age = Math.max(0, -ahead, still), heard = since(L.okAt, L.okM) <= LOST_MS;   // still = how long no NEW price came
        if (!heard) return { mode: age < DELAY_S && open ? 'delayed' : 'last', words: 'No answer from your PC. Last price ' + agoWords(age) + ' ago' };
        if (!open && age > 60) return { mode: 'last', words: 'Closed. ' + sessionWords(c.day, t) };
        if (ahead > AHEAD_S) return { mode: 'delayed', words: "Your PC's clock is slow, so the time is not sure. Last new price " + agoWords(still) + ' ago' };
        if (age > 60) return { mode: 'delayed', words: 'Your PC is on, but the last trade it saw is ' + agoWords(age) + ' old' };
        return { mode: 'live', words: age <= 10 ? 'Live, ' + agoWords(age) + ' ago' : 'Live but quiet, last trade ' + agoWords(age) + ' ago' };
      }
      if (c.src === 'post') return { mode: 'delayed', words: 'Delayed. Prices as of ' + clock(wall(c.asOf)) + ' ET, ' + agoWords(t - c.asOf) + ' ago' };
      return { mode: 'last', words: (open ? 'Not live. ' : 'Closed. ') + sessionWords(c.day, t) };
    }
    function sessionWords(day, t) {
      var x = new Date(noon(day) * 1000), back = (noon(sessionOf(wall(t))) - noon(day)) / 86400;
      return (back > 6 ? MO[x.getUTCMonth()] + ' ' + x.getUTCDate() : weekday(day)) + "'s session.";
    }

    // ---------------- one state object per change
    function emit(why) {
      if (!core) return;
      var c = core, tr = truth(c), s = cur;
      if (why === 'age') {
        if (s && s.words === tr.words && s.mode === tr.mode && s.link === L.state) return;
        s = Object.assign({}, s, { mode: tr.mode, words: tr.words, link: L.state, linkWhy: L.why });
      } else {
        var f = flow(c.bars);
        s = { mode: tr.mode, asOf: c.asOf, words: tr.words, day: c.day, tf: 5, tick: 0.25, bars: c.bars, last: c.last, levels: levels(c.bars, c.prev, c.prevDay), vwap: f.vwap,
          profile: f.profile, trades: c.trades || [], mock: mock.day === c.day ? mock.list : [], src: c.src, sym: c.sym || null, link: L.state, linkWhy: L.why };
      }
      cur = s;
      subs.slice().forEach(function (fn) { try { fn(s, why); } catch (e) { /* one listener never stops the data */ } });
    }
    function show(c) { core = c; emit('reset'); }
    function tick() { emit('age'); after('age', 1000 - (now() % 1000) + 5, tick); }

    // ---------------- files
    function getJSON(url, o) {
      var ac = typeof AbortController === 'function' ? new AbortController() : null, tm;
      var cut = new Promise(function (_, no) { tm = later(function () { if (ac) ac.abort(); no(new Error('timeout')); }, TIMEOUT_MS); });
      return Promise.race([Promise.resolve(net(url, Object.assign(ac ? { signal: ac.signal } : {}, o))).then(function (r) { if (r.ok) return r.json(); var e = new Error('http ' + r.status); e.status = r.status; throw e; }), cut])
        .then(function (j) { cancel(tm); return j; }, function (e) { cancel(tm); throw e; });
    }
    function file(name) {
      if (O.files && O.files[name] !== undefined) return Promise.resolve(O.files[name]);     // a page opened from a plain folder hands its files in
      if (files[name]) return files[name];
      var p = files[name] = getJSON(base + name, { cache: 'no-cache' }).catch(function () { return null; });
      p.then(function (j) { if (j == null) delete files[name]; });
      return p;
    }
    /** a recorded session as a picture, or null */
    function recorded(day) {
      return Promise.all([file('of_strip.json'), file('replay/index.json')]).then(function (r) {
        var strip = fromStrip(r[0]), sd = strip.length ? r[0].day : '', days = arr(r[1] && r[1].days).map(function (d) { return d && d.day; }).concat(sd).filter(Boolean).sort();
        var d = day || days[days.length - 1]; if (!d) return null;
        var before = days.filter(function (x) { return x < d; }).pop();
        return Promise.all([file('replay/' + d + '.json'), before ? file('replay/' + before + '.json') : null]).then(function (q) {
          var bars = merge(fromReplay(q[0]), d === sd ? strip : []); if (!bars.length) return null;
          var e = bars[bars.length - 1], end = e.t + TF;
          return { src: 'file', day: d, bars: bars, prev: fromReplay(q[1]), prevDay: before, last: e.c, asOf: end - nyOffset(end - nyOffset(end)), trades: trades(q[0]) };
        });
      });
    }

    // ---------------- (b) the PC's public candles, >= 10 minutes old, only when the switch says so
    function posts() {
      if (O.publicPrices !== 'delayed') return Promise.resolve(null);
      var mod = O.nqbars ? Promise.resolve(O.nqbars) : import((O.script || SCRIPT).replace(/[^/]*$/, '') + 'nqbars.js?v=b4');
      return Promise.all([mod, getJSON(base + '../status_feed.json', { cache: 'no-cache' })]).then(function (r) {
        var B = r[0], urls = B.feedUrls(r[1]); if (!urls.length) return null;
        return Promise.resolve(net(urls[0], { cache: 'no-store' })).then(function (a) { return a.ok ? a.text() : ''; }).then(function (t) { return B.parseVerified(t, r[1], now() / 1000); }).then(function (post) {
          var cut = now() / 1000 - DELAY_S, rows = post ? B.unpack(post).filter(function (x) { return x[0] + TF <= cut; }) : []; if (!rows.length) return null;
          var all = byTime(rows.map(function (x) { return bar(wall(x[0]), x); })); if (!all.length) return null;
          var day = sessionOf(all[all.length - 1].t), bars = all.filter(function (b) { return sessionOf(b.t) === day; });
          return { src: 'post', day: day, bars: bars, prev: [], prevDay: null, last: bars[bars.length - 1].c, asOf: rows[rows.length - 1][0] + TF, trades: [] };
        });
      }).catch(function () { return null; });
    }
    function publicTurn() {
      var r = run;
      posts().then(function (p) { if (on && r === run && p && !picked && core && core.src !== 'link' && p.asOf > core.asOf) show(p); });
      if (O.publicPrices === 'delayed') after('posts', DELAY_POLL_MS, publicTurn);
    }

    // ---------------- (a) the private link
    function ask(path) { var t0 = now(); return getJSON(L.url + path, { cache: 'no-store', credentials: 'omit', referrerPolicy: 'no-referrer' }).then(function (j) { if (!isObj(j) || !j.ok) { var e = new Error(isObj(j) && j.why || 'no answer'); e.said = true; throw e; } heardClock(j, t0); return j; }); }
    function heardClock(j, t0) {
      var t1 = now(), rtt = t1 - t0; if (num(j.server_ms) == null) return;
      var off = (j.server_ms - (t0 + t1) / 2) / 1000;
      if (rtt <= L.rtt * 1.5 || rtt < 150 || Math.abs(off - L.off) * 1000 > rtt + 1000) { L.off = off; L.rtt = Math.min(rtt, L.rtt); }   // the PC's clock, from the quickest answers, or when a clock was set
    }
    function linkBars(rows) { return byTime(arr(rows).map(function (r) { return Array.isArray(r) && num(r[0]) != null ? bar(wall(r[0]), r, Array.isArray(r[7]) ? cellsOf(r[7]) : null) : null; })); }
    function failed(e) {
      L.fails++; L.busy = false;
      if (e && e.status === 404) { L.state = 'old'; L.why = 'Your PC runs an older version. It updates itself.'; }
      else if (e && (e.status === 403 || e.status === 503)) { L.state = 'off'; L.why = 'Your PC refused. Double-click LIVE_LINK on it once.'; }
      else if (e && e.said) { L.state = 'nodata'; L.why = 'Your PC answers but has no NQ prices. Is NinjaTrader open?'; }
      else if (!L.old) { L.state = 'lost'; L.why = 'No answer from your PC. Check it is on, and Tailscale is on here.'; }
      if (!(e && (e.status || e.said)) && L.fails % 5 === 1) knock();
      emit('age');
      after('poll', (L.state === 'old' && !L.okAt) || L.state === 'off' ? 60000 : L.okAt && now() - L.okAt < 20000 ? 1000 : RETRY[Math.min(L.fails - 1, RETRY.length - 1)], linkTurn);
    }
    /** a PC that answers but does not name this site (older version) looks the same as no PC: one blind request tells them apart */
    function knock() {
      var r = run;
      Promise.resolve(net(L.url + '/api/health/ping', { mode: 'no-cors', cache: 'no-store', credentials: 'omit', referrerPolicy: 'no-referrer' })).then(function () {
        if (on && r === run && L.fails && L.url && !L.okAt) {      // (a PC that gave prices a moment ago is not old: the signal came back)
          L.old = true; L.state = 'old'; L.why = 'Your PC answers, but runs an older version. It updates itself.'; emit('age'); }
      }).catch(function () { L.old = false; });
    }
    /** the whole session + the newest bars, shown only when both are here (one picture, no jump) */
    function linkOpen() {
      var r = run; if (!L.okAt && !L.fails) L.state = 'connecting';
      return Promise.all([ask('/api/chartlink/bars'), ask('/api/chartlink/now')]).then(function (q) {
        if (!on || r !== run) return;
        var H = q[0], N = q[1], all = merge(merge(linkBars(H.bars), linkBars(isObj(H.fp) ? H.fp.rows : [])), linkBars(N.bars)); if (!all.length || num(N.last_ms) == null) { var e = new Error('no bars'); e.said = true; throw e; }
        var day = sessionOf(all[all.length - 1].t), prevDay = null, same = core && core.src === 'link' && core.day === day && L.sym === N.sym;
        all.forEach(function (b) { var d = sessionOf(b.t); if (d < day) prevDay = d; });
        var bars = all.filter(function (b) { return sessionOf(b.t) === day; }); if (same) bars = keepSame(core.bars, merge(core.bars, bars));
        heard(N);
        var c = { src: 'link', day: day, bars: bars, prev: all.filter(function (b) { return sessionOf(b.t) === prevDay; }), prevDay: prevDay, last: N.last, asOf: N.last_ms / 1000, trades: [], sym: N.sym };
        core = c; emit(same ? 'bar' : 'reset');
        if (H.building && L.again < 20) { L.again++; after('again', L.again < 3 ? 4000 : 10000, function () { linkOpen().catch(function () { /* the poll tells */ }); }); } else L.again = 0;
      });
    }
    function keepSame(old, fresh) { var m = {}; old.forEach(function (b) { m[b.t] = b; }); return fresh.map(function (b) { var o = m[b.t]; return o && o.v === b.v && o.c === b.c && o.h === b.h && o.l === b.l && !o.cells === !b.cells ? o : b; }); }
    function heard(N) { L.epoch = N.epoch; L.n = N.n; L.sym = N.sym; L.okAt = now(); L.okM = mono(); if (N.last_ms !== L.lastMs) { L.lastMs = N.last_ms; L.newAt = L.okAt; L.newM = L.okM; } L.fails = 0; L.old = false; L.state = 'ok'; L.why = ''; }
    /** the light answer: the last bars whole, their cells only where something traded since the last answer */
    function linkNow() {
      var r = run;
      return ask('/api/chartlink/now?epoch=' + encodeURIComponent(L.epoch) + '&n=' + L.n).then(function (N) {
        if (!on || r !== run) return;
        if (!core || core.src !== 'link' || N.sym !== L.sym || N.epoch !== L.epoch) return linkOpen();
        var rows = arr(N.bars).filter(function (x) { return Array.isArray(x) && num(x[0]) != null; }), lastT = core.bars[core.bars.length - 1].t, first = rows.length ? wall(rows[0][0]) : null;
        if (first != null && (first > lastT + TF || sessionOf(wall(rows[rows.length - 1][0])) !== core.day)) return linkOpen();   // slept through some bars, or a new session
        var touched = false, grew = false, m = {}; core.bars.forEach(function (b, i) { m[b.t] = i; });
        var bars = core.bars.slice();
        rows.forEach(function (x) {
          var t = wall(x[0]), i = m[t], old = i == null ? null : bars[i];
          if (old && old.v != null && num(x[5]) != null && x[5] <= old.v) return;            // nothing new in this bar
          var cells = null;
          if (Array.isArray(x[7])) { var cm = {}; if (old && old.cells) old.cells.forEach(function (q) { cm[q[0]] = q; }); cellsOf(x[7]).forEach(function (q) { cm[q[0]] = q; }); cells = cellsOf(Object.keys(cm).map(function (k) { return cm[k]; })); }
          var b = bar(t, x, cells); if (!b) return;
          touched = true; if (old) bars[i] = b; else { m[t] = bars.length; bars.push(b); grew = true; }
        });
        heard(N);
        if (!touched) {                                            // no bar moved: after a contract roll the old contract's volume hides the new trades, the price still moves
          if (N.last_ms / 1000 <= core.asOf && N.last === core.last) return emit('age');
          core = Object.assign({}, core, { last: N.last, asOf: Math.max(core.asOf, N.last_ms / 1000) }); return emit('tick');
        }
        bars.sort(function (a, z) { return a.t - z.t; });
        core = Object.assign({}, core, { bars: bars, last: N.last, asOf: N.last_ms / 1000 });
        emit(grew ? 'bar' : 'tick');
      });
    }
    function linkTurn() {
      if (L.url == null || picked || L.busy) return;
      L.busy = true; var r = run, t0 = now();
      (core && core.src === 'link' && L.epoch && now() - L.okAt < 540000 ? linkNow() : linkOpen())
        .then(function () { if (r !== run) return; L.busy = false; after('poll', Math.max(200, POLL_MS - (now() - t0)), linkTurn); }, function (e) { if (r === run) failed(e); });
    }

    // ---------------- start, sleep, wake
    function wake() {
      run++; L.busy = false; L.fails = 0; L.again = 0;
      var u = linkUrl(); if (u !== L.url) { L.url = u; L.epoch = ''; L.okAt = 0; L.rtt = Infinity; }
      if (u == null) { L.state = 'none'; L.why = ''; } else if (!L.okAt) L.state = 'connecting';
      if (core) emit('age');                                     // the true age at once: never a second of "Live, 1 s ago" after a night asleep
      tick();
      var r = run;
      if (!core || picked) recorded(picked).then(function (c) { if (on && r === run && c && (!core || picked || core.src === 'file')) show(c); if (!picked) publicTurn(); });
      else if (!picked) publicTurn();
      linkTurn();
    }
    function sleep() { run++; Object.keys(timers).forEach(function (k) { cancel(timers[k]); }); timers = {}; L.busy = false; }
    function onVis() { if (!on) return; if (hidden()) sleep(); else wake(); }
    function onNet() { if (on && !hidden()) wake(); }
    return {
      state: function () { return cur; },
      subscribe: function (fn) { subs.push(fn); if (cur) { try { fn(cur, 'reset'); } catch (e) { /* theirs */ } } return function () { subs = subs.filter(function (x) { return x !== fn; }); }; },
      start: function () {
        if (on) return; on = true;
        if (doc && doc.addEventListener) doc.addEventListener('visibilitychange', onVis);
        if (win && win.addEventListener) { win.addEventListener('online', onNet); win.addEventListener('pageshow', onVis); win.addEventListener('pagehide', sleep); }
        if (!hidden()) wake();
      },
      stop: function () {
        if (!on) return; sleep(); on = false;
        if (doc && doc.removeEventListener) doc.removeEventListener('visibilitychange', onVis);
        if (win && win.removeEventListener) { win.removeEventListener('online', onNet); win.removeEventListener('pageshow', onVis); win.removeEventListener('pagehide', sleep); }
      },
      open: function (day) { picked = day || null; if (!picked) core = null; if (on && !hidden()) { sleep(); wake(); } },
      days: function () { return Promise.all([file('of_strip.json'), file('replay/index.json')]).then(function (r) { var d = arr(r[1] && r[1].days).map(function (x) { return x && x.day; }).concat(r[0] && r[0].day).filter(Boolean); return d.filter(function (x, i) { return d.indexOf(x) === i; }).sort().reverse(); }); },
      setMock: function (list) { mock = { day: core && core.day, list: arr(list) }; if (core) emit('bar'); },
      link: function () { return { state: L.state, why: L.why, paired: L.url != null }; },
    };
  }
  var SCRIPT = (typeof document !== 'undefined' && document.currentScript && document.currentScript.src) || './';
  var API = { create: create, createChartData: create, parsePair: parsePair, readPair: readPair, savePair: savePair, clearPair: clearPair, KEY: KEY, wall: wall, sessionOf: sessionOf,
    marketOpen: marketOpen, agoWords: agoWords, fromStrip: fromStrip, fromReplay: fromReplay, merge: merge, levels: levels, flow: flow, trades: trades };
  if (typeof module !== 'undefined' && module.exports) module.exports = API;
  root.ChartData = API; root.createChartData = create;
})(typeof window !== 'undefined' ? window : globalThis);
