// THE MARKET DECK (DASH v5, lane "market", 2026-12-03): everything the bot cares about today, in one card stack.
//   window.NQX.market.mount(el, ctx)  ctx = {feed, base, demo, now}
//     feed  the page's data (optional): {price, price_t} | {lite: {price, t}} | {home: home.json} -> the live NQ price + its age;
//           home.live.pc.glance.bots[].lv = the bots' own sweep levels ([name, price, dist]); BLITZ is never shown
//     base  where the nq/*.json files live ('' = next to the page)
//     demo  true = the bundled fixture (Fri Dec 4 08:28 ET, the jobs report two minutes away; the clock runs from there)
//     now   epoch seconds to pin the clock (tests)
//   window.NQX.market.core = the pure helpers (ET time, sessions, windows, news, ladder, week) for tests.
// Reads (GET only): brief.json, econ_calendar.json, news_week.json, weekahead.json, december.json, lit_regime.json, bias.json,
// hubs/liquidity.json, hubs/news.json, data_health.json. Futures data only (the PC's NinjaTrader / TradingView NQ1! / CBOE VIX).
// Text only through textContent; ES5 for Safari 16; one 1-second tick that pauses when the tab is hidden.
(function () {
  'use strict';
  var NQX = window.NQX = window.NQX || {};
  var SVGNS = 'http://www.w3.org/2000/svg';
  var HIDE = /blitz|acctc|acctrb/i;

  // ------------------------------------------------------------------------------------------------ small helpers
  function isObj(x) { return !!x && typeof x === 'object' && !(x instanceof Array); }
  function arr(x) { return x instanceof Array ? x : []; }
  function num(x) { var n = typeof x === 'string' && x !== '' ? +x : x; return typeof n === 'number' && isFinite(n) ? n : null; }
  function str(x) { return x == null ? '' : String(x); }
  function pad(n) { return (n < 10 ? '0' : '') + n; }
  function hmOf(mod) { mod = ((mod % 1440) + 1440) % 1440; return pad(Math.floor(mod / 60)) + ':' + pad(mod % 60); }
  function modOf(hm) { var m = /^(\d{1,2}):(\d{2})/.exec(str(hm)); return m ? +m[1] * 60 + +m[2] : null; }
  function fmtPx(p) { if (p == null) return '-'; var s = (Math.round(p * 4) / 4).toFixed(2), i = s.split('.'); return i[0].replace(/\B(?=(\d{3})+(?!\d))/g, ',') + '.' + i[1]; }
  function fmtUsd(v) { var a = Math.abs(Math.round(v)); return (v < 0 ? '-$' : '$') + String(a).replace(/\B(?=(\d{3})+(?!\d))/g, ','); }
  function fmtPts(p) { var a = Math.abs(p); return (a >= 100 ? Math.round(a) : Math.round(a * 4) / 4) + ' pts'; }
  var MNQ = 2;     // $ a point a micro (MNQ)
  function dur(sec) {
    sec = Math.max(0, Math.floor(sec));
    var d = Math.floor(sec / 86400), h = Math.floor(sec % 86400 / 3600), m = Math.floor(sec % 3600 / 60), s = sec % 60;
    if (d > 0) return d + 'd ' + h + 'h';
    if (h > 0) return h + 'h ' + pad(m) + 'm';
    return m + ':' + pad(s);
  }
  function ageText(sec) {
    if (sec == null || !isFinite(sec)) return 'age unknown';
    if (sec < 0) sec = 0;
    if (sec < 90) return 'just now';
    if (sec < 5400) return Math.round(sec / 60) + ' min old';
    if (sec < 172800) return Math.round(sec / 3600) + ' h old';
    return Math.round(sec / 86400) + ' days old';
  }

  // ------------------------------------------------------------------------------------------------ ET time (America/New_York)
  var FMT = null;
  try { FMT = new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', hourCycle: 'h23', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', second: '2-digit', weekday: 'short' }); } catch (e) { FMT = null; }
  var WD = { Sun: 0, Mon: 1, Tue: 2, Wed: 3, Thu: 4, Fri: 5, Sat: 6 };
  var WDN = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
  var MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  /** epoch seconds -> {ymd, y, mo, d, h, mi, s, mod, wd} in New York time */
  function et(t) {
    var ms = t * 1000, o = {};
    if (FMT && FMT.formatToParts) {
      var ps = FMT.formatToParts(new Date(ms));
      for (var i = 0; i < ps.length; i += 1) o[ps[i].type] = ps[i].value;
      var h = +o.hour % 24;
      return { y: +o.year, mo: +o.month, d: +o.day, h: h, mi: +o.minute, s: +o.second, mod: h * 60 + +o.minute, wd: WD[o.weekday], ymd: o.year + '-' + o.month + '-' + o.day };
    }
    var dt = new Date(ms - 5 * 3600000);      // no Intl: EST, honest enough for a fallback
    return { y: dt.getUTCFullYear(), mo: dt.getUTCMonth() + 1, d: dt.getUTCDate(), h: dt.getUTCHours(), mi: dt.getUTCMinutes(), s: dt.getUTCSeconds(), mod: dt.getUTCHours() * 60 + dt.getUTCMinutes(), wd: dt.getUTCDay(), ymd: dt.getUTCFullYear() + '-' + pad(dt.getUTCMonth() + 1) + '-' + pad(dt.getUTCDate()) };
  }
  /** 'YYYY-MM-DD' + minutes after ET midnight -> epoch seconds */
  function etEpoch(ymd, mod) {
    var m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(str(ymd)); if (!m) return null;
    var wall = Date.UTC(+m[1], +m[2] - 1, +m[3], 0, mod) / 1000, guess = wall + 5 * 3600;
    for (var k = 0; k < 2; k += 1) {
      var p = et(guess), pw = Date.UTC(p.y, p.mo - 1, p.d, p.h, p.mi, p.s) / 1000;
      guess += wall - pw;
    }
    return guess;
  }
  function addDays(ymd, n) { var m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(ymd); var d = new Date(Date.UTC(+m[1], +m[2] - 1, +m[3] + n)); return d.getUTCFullYear() + '-' + pad(d.getUTCMonth() + 1) + '-' + pad(d.getUTCDate()); }
  function wdOf(ymd) { var m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(ymd); return new Date(Date.UTC(+m[1], +m[2] - 1, +m[3])).getUTCDay(); }
  function dayLabel(ymd) { var m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(str(ymd)); return m ? WDN[wdOf(ymd)] + ' ' + MON[+m[2] - 1] + ' ' + +m[3] : str(ymd); }
  function parseT(s) {              // '2026-12-02 08:53 ET' | ISO with offset | 'YYYY-MM-DD' -> epoch seconds or null
    s = str(s); if (!s) return null;
    var m = /^(\d{4}-\d{2}-\d{2})[ T](\d{2}):(\d{2})(?::\d{2})?\s*ET$/.exec(s);
    if (m) return etEpoch(m[1], +m[2] * 60 + +m[3]);
    if (/^\d{4}-\d{2}-\d{2}$/.test(s)) return etEpoch(s, 17 * 60);
    m = /^(\d{4}-\d{2}-\d{2})T(\d{2}):(\d{2})\s*ET$/.exec(s);
    if (m) return etEpoch(m[1], +m[2] * 60 + +m[3]);
    s = s.replace(' UTC', 'Z').replace(/([+-]\d{2})(\d{2})$/, '$1:$2');
    if (/^\d{4}-\d{2}-\d{2} \d{2}:\d{2}Z$/.test(s)) s = s.replace(' ', 'T');
    var v = Date.parse(s); return isFinite(v) ? v / 1000 : null;
  }

  // ------------------------------------------------------------------------------------------------ the CME day (sessions, holidays)
  // Sessions in ET (the bars' own split, nqbars.js): Asia 18:00-02:00, London 02:00-08:00, New York 08:00-17:00, CME break 17:00-18:00.
  var SESS = [{ k: 'asia', name: 'Asia', from: 1080, to: 120 }, { k: 'london', name: 'London', from: 120, to: 480 },
    { k: 'ny', name: 'New York', from: 480, to: 1020 }, { k: 'break', name: 'CME break', from: 1020, to: 1080 }];
  /** the CME trading day an instant belongs to (18:00 ET starts the next day's session) */
  function tradeDay(t) { var p = et(t); return p.mod >= 1080 ? addDays(p.ymd, 1) : p.ymd; }
  /** {market: open|early|closed, halt (mod) | null} for a trading day from december.json; weekends closed */
  function dayInfo(ymd, cal) {
    var w = wdOf(ymd);
    if (w === 0 || w === 6) return { market: 'closed', halt: null, why: 'weekend' };
    var days = arr(cal && cal.days);
    for (var i = 0; i < days.length; i += 1) {
      if (days[i] && days[i].day === ymd) {
        var mk = str(days[i].market) || 'open';
        return { market: mk, halt: modOf(days[i].halt), why: mk === 'closed' ? 'CME holiday' : mk === 'early' ? 'half day' : '' };
      }
    }
    return { market: 'open', halt: null, why: '' };
  }
  /** what the market is doing now: {open, sess, closedWhy} */
  function marketNow(t, cal) {
    var p = et(t), td = tradeDay(t), info = dayInfo(td, cal), s = null;
    for (var i = 0; i < SESS.length; i += 1) {
      var a = SESS[i];
      if (a.from < a.to ? p.mod >= a.from && p.mod < a.to : p.mod >= a.from || p.mod < a.to) { s = a; break; }
    }
    if (info.market === 'closed') return { open: false, sess: s, closedWhy: info.why === 'weekend' ? 'weekend' : 'CME holiday', day: td, info: info };
    if (s && s.k === 'break') return { open: false, sess: s, closedWhy: 'daily CME break', day: td, info: info };
    if (info.halt != null && p.mod >= info.halt && p.mod < 1080) return { open: false, sess: s, closedWhy: 'half day (halt ' + hmOf(info.halt) + ')', day: td, info: info };
    return { open: true, sess: s, day: td, info: info };
  }
  /** the next session start after t that really trades: {name, at} */
  function nextSession(t, cal) {
    var p = et(t), best = null;
    for (var d = -1; d <= 6 && !best; d += 1) {
      var ymd = addDays(p.ymd, d);
      for (var i = 0; i < 3; i += 1) {
        var s = SESS[i], at = etEpoch(ymd, s.from);
        if (at == null || at <= t) continue;
        var td = tradeDay(at + 30), info = dayInfo(td, cal);
        if (info.market === 'closed') continue;
        if (info.halt != null && s.from >= info.halt && s.from < 1080) continue;
        if (!best || at < best.at) best = { name: s.name, k: s.k, at: at };
      }
    }
    return best;
  }
  /** the bots' entry windows from brief.json (LIT + ATLAS; never BLITZ): [{id, name, from, to}] (minutes ET) */
  function botWindows(brief) {
    var out = [];
    arr(brief && brief.bots).forEach(function (b) {
      if (!isObj(b) || HIDE.test(str(b.id) + str(b.name))) return;
      var id = str(b.id);
      if (!/^(lit|atlas)/.test(id)) return;               // Rapid has no account today; its lane mirrors LIT's window
      arr(b.windows).forEach(function (w) {
        var a = modOf(w && w.from), z = modOf(w && w.to);
        if (a != null && z != null) out.push({ id: id, bot: /^lit/.test(id) ? 'LIT' : 'ATLAS', name: str(b.name), from: a, to: z });
      });
    });
    return out;
  }
  /** the next bot entry window: {state: 'open', w, end} | {state: 'next', w, at} | null. Half days stop entries 15 min before the halt. */
  function nextWindow(t, wins, cal) {
    if (!wins.length) return null;
    var p = et(t), cur = null, nxt = null;
    for (var d = -1; d <= 7; d += 1) {
      var ymd = addDays(p.ymd, d), info = dayInfo(ymd, cal);
      if (info.market === 'closed') continue;
      for (var i = 0; i < wins.length; i += 1) {
        var w = wins[i], a = etEpoch(ymd, w.from), z = etEpoch(ymd, w.to);
        if (info.halt != null) z = Math.min(z, etEpoch(ymd, info.halt - 15));
        if (a == null || z == null || z <= a) continue;
        if (t >= a && t < z) { if (!cur || z > cur.end) cur = { state: 'open', w: w, end: z, ymd: ymd }; }
        else if (a > t && (!nxt || a < nxt.at)) nxt = { state: 'next', w: w, at: a, ymd: ymd };
      }
    }
    return cur || nxt;
  }

  // ------------------------------------------------------------------------------------------------ news
  // MFFU Tier-1 = FOMC (decision + minutes), the jobs report (NFP), CPI (docs/ACCOUNT_RULES.md). Builder accounts (Zlarior's evals,
  // ATLAS funded) are news-unrestricted and trade through; a Rapid FUNDED account must be flat with no orders 2 min before to 2 min
  // after (the bot: 3 min before to 2.5 min after).
  var T1 = /\b(fomc|nfp)\b|non-farm|payroll|jobs report|\bcpi\b|consumer inflation|fed minutes|minutes/i;
  var RAPID_PRE = 180, RAPID_POST = 150;
  function tierOf(ev) {
    var k = str(ev.kind).toLowerCase(), title = str(ev.title || ev.event);
    if (/^(fomc|nfp|cpi|minutes)$/.test(k) || (!k && T1.test(title)) || (k === 'other' && /fomc minutes/i.test(title))) return { t: 1, label: 'TIER 1' };
    if (str(ev.impact) === 'high') return { t: 2, label: 'HIGH' };
    return { t: 3, label: 'MEDIUM' };
  }
  /** econ_calendar.json (news_week.json as the fallback) -> [{at, ymd, hm, title, tier, src}] sorted */
  function newsEvents(econ, week) {
    var src = arr(econ && econ.events).length ? econ.events : arr(week && week.events), out = [], seen = {};
    src.forEach(function (e) {
      if (!isObj(e)) return;
      var mod = modOf(e.time), at = mod == null ? null : etEpoch(e.date, mod);
      if (at == null) return;
      var key = e.date + e.time + str(e.title).toLowerCase(); if (seen[key]) return; seen[key] = 1;
      out.push({ at: at, ymd: e.date, hm: hmOf(mod), title: str(e.title), tier: tierOf(e), impact: str(e.impact), src: str(e.src) });
    });
    out.sort(function (a, b) { return a.at - b.at || a.tier.t - b.tier.t; });
    return out;
  }
  /** the hub's typical move for an event (hubs/news.json today[] 'Fri Dec 04 08:30 ET - Jobs report (NFP)') */
  function typicalMove(hub, ev) {
    var rows = arr(hub && hub.today), m = /^\d{4}-(\d{2})-(\d{2})$/.exec(ev.ymd); if (!m) return null;
    var tag = MON[+m[1] - 1] + ' ' + m[2] + ' ' + ev.hm;
    for (var i = 0; i < rows.length; i += 1) {
      var k = str(rows[i] && rows[i].k);
      if (k.indexOf(tag) < 0) continue;
      var w = /60-min run p50 (\d+) pts \(\$([\d,]+)\/MNQ\)/.exec(str(rows[i].why));
      if (w) return { pts: +w[1], usd: +w[2].replace(/,/g, ''), n: (/^(\d+) past/.exec(str(rows[i].why)) || [])[1] || null };
    }
    return null;
  }
  /** the live news state: {state: 'in'|'soon'|null, ev, left} ('in' = a Tier-1 inside the Rapid window, 'soon' = any release in 15 min) */
  function newsState(evs, t) {
    for (var i = 0; i < evs.length; i += 1) {
      var e = evs[i];
      if (e.tier.t === 1 && t >= e.at - RAPID_PRE && t < e.at + RAPID_POST) return { state: 'in', ev: e, left: e.at + RAPID_POST - t, to: e.at - t };
    }
    for (var j = 0; j < evs.length; j += 1) {
      var f = evs[j];
      if (f.at > t && f.at - t <= 900) return { state: 'soon', ev: f, to: f.at - t };
    }
    return { state: null };
  }

  // ------------------------------------------------------------------------------------------------ levels ladder
  /** the page feed in one shape: {home, lite} from ctx.feed ({home, lite} | home.json | a lite post) or window.NQ_HOME */
  function feedParts(feed) {
    var f = isObj(feed) ? feed : {};
    var home = isObj(f.home) ? f.home : (isObj(f.live) ? f : null);
    var lite = isObj(f.lite) ? f.lite : (!home && (num(f.price) != null || isObj(f.pc)) ? f : null);
    return { home: home, lite: lite, price: num(f.price), price_t: num(f.price_t) };
  }
  function liteT(l) { return isObj(l) ? num(l.t) || num(l.data_t) || (isObj(l.reporter) ? num(l.reporter.t) : null) : null; }
  /** the live price: {price, t, src}: the PC's own post FIRST (pc_feed lite), then a page-given price, the PC board map, the glance
   *  (level - dist), and only then the last close of the liquidity map / brief (shown with its date) */
  function livePrice(feed, liq, brief) {
    var F = feedParts(feed), lite = F.lite, home = F.home || {};
    if (lite && num(lite.price) > 0 && liteT(lite)) return { price: num(lite.price), t: liteT(lite), src: 'PC price' };
    if (F.price > 0 && F.price_t) return { price: F.price, t: F.price_t, src: 'PC price' };
    var map = isObj(home.board) && isObj(home.board.map) ? home.board.map : null;
    if (map && num(map.price) > 0 && num(map.t)) return { price: num(map.price), t: num(map.t), src: 'PC price' };
    var g = glance(F);
    if (g) {
      for (var i = 0; i < g.bots.length; i += 1) {
        var lv = arr(g.bots[i] && g.bots[i].lv)[0];
        if (lv && num(lv[1]) != null && num(lv[2]) != null) return { price: num(lv[1]) - num(lv[2]), t: g.t, src: 'PC bot levels' };
      }
    }
    if (liq && num(liq.price)) return { price: num(liq.price), t: parseT(liq.asof), src: 'last close (liquidity map)' };
    var mk = brief && brief.market;
    if (mk && num(mk.last)) return { price: num(mk.last), t: parseT(brief.data && brief.data.bars_to ? brief.data.bars_to + ' ET' : brief.built_at), src: 'last close (brief)' };
    return null;
  }
  /** the PC glance (lite.pc.glance first, else home.live.pc.glance): {bots, t} */
  function glance(F) {
    F = F && (F.home !== undefined || F.lite !== undefined) ? F : feedParts(F);
    var lite = F.lite, home = F.home || {};
    var gl = isObj(lite) && isObj(lite.pc) && isObj(lite.pc.glance) ? lite.pc.glance : null;
    if (gl) return { bots: arr(gl.bots), t: num(gl.t) || liteT(lite) };
    var pc = home.live && home.live.pc, g = pc && pc.glance;
    if (!isObj(g)) return null;
    var ago = num(g.t_ago_min) != null ? num(g.t_ago_min) : num(pc.t_ago_min);
    return { bots: arr(g.bots), t: num(g.t) || (ago != null && num(home.generated_t) ? num(home.generated_t) - ago * 60 : (ago != null ? Math.floor(Date.now() / 1000) - ago * 60 : null)) };
  }
  /** the trading day before a trading day (weekends + CME closed days skipped) */
  function prevTradeDay(ymd, cal) { var d = addDays(ymd, -1), g = 0; while (dayInfo(d, cal).market === 'closed' && g < 10) { d = addDays(d, -1); g += 1; } return d; }
  /** the bot says it is done for today: glance bot stage / wait first, then the post's model_state line "LIT: ... done for today";
   *  only from the same ET day and <= 6 h old. -> {text, t} | null */
  var DONE = /done for today|one trade taken today|limit is one a day/i;
  function doneToday(feed, bot, t) {
    var F = feedParts(feed), g = glance(F), want = String(bot).toLowerCase();
    function fresh(tt) { return tt != null && t - tt <= 6 * 3600 && t >= tt - 300 && et(tt).ymd === et(t).ymd; }
    if (g && fresh(g.t)) {
      for (var i = 0; i < g.bots.length; i += 1) {
        var b = g.bots[i]; if (!isObj(b) || str(b.id).toLowerCase() !== want) continue;
        var x = [b.stage, b.wait]; for (var j = 0; j < 2; j += 1) if (DONE.test(str(x[j]))) return { text: str(x[j]).slice(0, 90), t: g.t };
      }
    }
    var L = F.lite || {}, pt = liteT(L), re = new RegExp('^\\s*' + want.replace(/[^a-z0-9]/g, '') + '\\s*:', 'i');
    var ms = [L.model_state, isObj(L.pc) ? L.pc.model_state : null];
    for (var k = 0; k < ms.length; k += 1) {
      var lines = (ms[k] instanceof Array ? ms[k] : [ms[k]]).map(str).join('\n').split('\n');
      for (var m = 0; m < lines.length; m += 1) if (re.test(lines[m]) && /done for today/i.test(lines[m]) && fresh(pt)) return { text: lines[m].trim().slice(0, 90), t: pt };
    }
    return null;
  }
  /** rows for the ladder, each dated by ITS OWN data day (not the file's build time):
   *  prior-day H/L named "Prior day" only when that day is the previous trading day, else "Fri Nov 27 high"; hidden when > 2 trading days old;
   *  overnight only for today's session; the liquidity map only when it was built for today's session; the PC glance only from today. */
  function ladder(px, brief, liq, feed, nowT, cal, sessLv) {
    var rows = [], seen = {}, today = tradeDay(nowT), prev = prevTradeDay(today, cal);
    function add(name, price, src, ymd, t, kind) {
      price = num(price); if (price == null || !(price > 0)) return;
      var key = Math.round(price * 4) + '|' + kind.charAt(0);
      if (seen[Math.round(price * 4) + '|' + name]) return; seen[Math.round(price * 4) + '|' + name] = 1; seen[key] = 1;
      rows.push({ name: name, price: price, src: src, ymd: ymd, t: t, kind: kind });
    }
    arr(sessLv).forEach(function (L) { add(L.name, L.price, 'PC bars', today, L.t, 'sess'); });
    var g = glance(feedParts(feed));
    if (g && g.t != null && tradeDay(g.t) === today) g.bots.forEach(function (b) {
      if (!isObj(b) || HIDE.test(str(b.id) + str(b.name))) return;
      arr(b.lv).forEach(function (l) { if (l && l.length >= 2 && /high|low/i.test(str(l[0]))) add(str(l[0]), l[1], (/^lit/i.test(str(b.id)) ? 'LIT' : 'ATLAS') + ' watch', today, g.t, 'sweep'); });
    });
    var mk = isObj(brief && brief.market) ? brief.market : null;
    if (mk) {
      var pd = isObj(mk.prior_day) ? mk.prior_day : null, pdDay = pd ? str(pd.day) : '', b = pdDay ? behind(pdDay, prev) : 99;
      var pdh = pd ? pd.high : null, pdl = pd ? pd.low : null, pwh = null, pwl = null;
      arr(mk.levels).forEach(function (l) {
        var n = str(l && l.name);
        if (n === 'PDH' && pdh == null) pdh = l.price; if (n === 'PDL' && pdl == null) pdl = l.price;
        if (n === 'PWH') pwh = l.price; if (n === 'PWL') pwl = l.price;
      });
      if (pdDay && /^\d{4}-\d{2}-\d{2}$/.test(pdDay) && pdDay <= prev && behind(pdDay, today) <= 2) {
        var cur = pdDay === prev, lab = cur ? 'Prior day' : dayLabel(pdDay);
        add(lab + ' high', pdh, 'brief', pdDay, null, 'pd'); add(lab + ' low', pdl, 'brief', pdDay, null, 'pd');
        add((cur ? 'Prior week' : 'Week before ' + dayLabel(addDays(pdDay, 1)).slice(4)) + ' high', pwh, 'brief', pdDay, null, 'pw');
        add((cur ? 'Prior week' : 'Week before ' + dayLabel(addDays(pdDay, 1)).slice(4)) + ' low', pwl, 'brief', pdDay, null, 'pw');
      }
      var on = isObj(mk.overnight) ? mk.overnight : null;
      if (on && str(brief.day) === today) { add('Overnight high', on.high, 'brief', today, null, 'on'); add('Overnight low', on.low, 'brief', today, null, 'on'); }
    }
    if (liq && px && str(liq.for_session || '') === today) {
      var near = arr(liq.levels).filter(function (l) { return isObj(l) && num(l.price); })
        .sort(function (a, c) { return Math.abs(a.price - px.price) - Math.abs(c.price - px.price); });
      var up = 0, dn = 0;
      near.forEach(function (l) {
        var above = l.price >= px.price;
        if ((above && up >= 2) || (!above && dn >= 2)) return;
        if (/^(RND)$/.test(str(l.kind))) return;        // round numbers add noise, not information
        if (above) up += 1; else dn += 1;
        add(str(l.name).replace(/^./, function (c) { return c.toUpperCase(); }), l.price, 'liquidity map', today, null, 'liq');
      });
    }
    rows.sort(function (a, c) { return c.price - a.price; });
    if (px) {
      rows.forEach(function (r) { r.dist = r.price - px.price; });
      var above = rows.filter(function (r) { return r.dist >= 0; }).slice(-5), below = rows.filter(function (r) { return r.dist < 0; }).slice(0, 5);
      rows = above.concat([{ name: 'NQ now', price: px.price, src: px.src, ymd: px.t != null ? et(px.t).ymd : '', t: px.t, kind: 'price', dist: 0 }]).concat(below);
    }
    rows.forEach(function (r) {
      r.age = r.t != null && nowT ? nowT - r.t : null;
      r.stale = r.kind === 'price' ? !(r.t != null && nowT - r.t < 1800) : r.kind === 'pd' || r.kind === 'pw' ? r.ymd !== prev : r.ymd !== today;
    });
    return rows;
  }
  /** the noted liquidity map that was left out (built for another session) */
  function liqSkipped(liq, nowT) { return liq && str(liq.for_session) && str(liq.for_session) !== tradeDay(nowT) ? str(liq.for_session) : ''; }
  // ------------------------------------------------------------------------------------------------ regime, VIX band, bias
  function regime(lr) {
    if (!isObj(lr)) return null;
    var word = str(lr.regime).toUpperCase() || '-';
    var why = [];
    if (num(lr.atr_today) != null && num(lr.atr_normal) != null) why.push('5m swings ' + lr.atr_today + ' pts vs normal ' + lr.atr_normal + ' (' + (num(lr.atr_ratio) || (lr.atr_today / lr.atr_normal).toFixed(2)) + 'x)');
    if (num(lr.tpw) != null) why.push('LIT ' + lr.tpw + ' trades/wk vs ' + (lr.design_lo || 2) + '-' + (lr.design_hi || 4) + ' designed');
    return { word: word, tone: /calm|normal/i.test(word) ? 'ok' : /busy|wild|hot/i.test(word) ? 'warn' : 'mid', why: why.join('; '), line: str(lr.line), asof: str(lr.asof), date: str(lr.asof), t: parseT(lr.built) || parseT(lr.asof) };
  }
  function vixBand(brief) {
    var v = brief && brief.market && brief.market.vix;
    if (!isObj(v) || num(v.value) == null) return null;
    var band = str(v.band) || '-', mv = num(v.day_move_pts);
    return { value: num(v.value), band: band.toUpperCase(), tone: /low|normal|calm/i.test(band) ? 'ok' : /high|extreme/i.test(band) ? 'bad' : 'warn',
      move: mv, why: mv != null ? 'LIT target = the 18:00 open ' + String.fromCharCode(177) + ' ' + fmtPts(mv) + ' (' + fmtUsd(mv * MNQ) + '/MNQ); at least 1.5R, banked at 8R' : 'sets the LIT target (one VIX day move)',
      date: str(v.date), vxn: brief.market.vxn && num(brief.market.vxn.value) };
  }
  function biasCard(bias, brief) {
    var b = brief && brief.bias, call = b ? str(b.call) : '', works = b ? b.works === true : false;
    if (b) {
      var word = works && call && call !== 'none' ? call.toUpperCase() : 'NO EDGE';
      var m = b.measured && b.measured['2021-25'];
      var why = m ? 'Overnight-move rule hit ' + m.hit_pct + '% of ' + m.n + ' days (2021-25): no better than a coin. Context only.' : str(b.verdict).slice(0, 140);
      if (works && call !== 'none') why = str(b.rule).slice(0, 140);
      return { word: word, tone: word === 'NO EDGE' ? 'mid' : 'ok', why: why, date: str(brief.day), t: parseT(brief.built_at) };
    }
    if (isObj(bias)) {
      return { word: (bias.placeholder ? 'PLACEHOLDER ' : '') + str(bias.bias), tone: 'mid', why: 'Not researched, not a trade signal (' + (bias.conf || 0) + '% confidence).', date: str(bias.day), t: parseT(bias.made) };
    }
    return null;
  }

  // ------------------------------------------------------------------------------------------------ week ahead, CME calendar, banners
  /** a week-plan item's kind -> a deck icon name (the plan's own emoji are never shown: design rule, no emoji) */
  function kindIcon(tx) { return /keep-?alive|7-day|clock/i.test(tx) ? 'lock' : /\broll\b/i.test(tx) ? 'refresh' : /payout/i.test(tx) ? 'dollar' : /news|report|cpi|fomc|release/i.test(tx) ? 'news' : 'calendar'; }
  function week(wa, econ, cal, t, evs) {
    var today = tradeDay(t), out = [], d = today, guard = 0;
    while (out.length < 5 && guard < 14) {
      guard += 1;
      var w = wdOf(d);
      if (w !== 0 && w !== 6) {
        var info = dayInfo(d, cal), items = [];
        evs.forEach(function (e) { if (e.ymd === d && e.tier.t <= 2) items.push({ icon: e.tier.t === 1 ? 'T1' : 'HI', text: e.hm + ' ' + e.title, tone: e.tier.t === 1 ? 'bad' : 'warn' }); });
        arr(wa && wa.days).forEach(function (x) {
          if (!x || x.day !== d) return;
          arr(x.events).forEach(function (e) {
            var tx = str(e.what); if (!tx || HIDE.test(tx) || /non-farm|cpi|fomc/i.test(tx)) return;   // the calendar already has the releases
            items.push({ icon: kindIcon(tx), text: (e.t ? e.t + ' ' : '') + tx, tone: 'mid' });
          });
        });
        arr(wa && wa.reminders).forEach(function (r) { if (r && r.day === d && !HIDE.test(str(r.what))) items.push({ icon: kindIcon(str(r.what)), text: str(r.what), tone: 'gold' }); });
        arr(cal && cal.days).forEach(function (x) { if (x && x.day === d && x.roll && !items.some(function (i) { return /roll/i.test(i.text); })) items.push({ icon: 'R', text: 'Contract roll (hands-free)', tone: 'gold' }); });
        if (info.market === 'early') items.unshift({ icon: '½', text: 'Half day: halt ' + hmOf(info.halt) + ', no new entry after ' + hmOf(info.halt - 15), tone: 'warn' });
        if (info.market === 'closed') items.unshift({ icon: 'X', text: 'CME closed', tone: 'bad' });
        out.push({ ymd: d, label: dayLabel(d), wd: WDN[w], dnum: +d.slice(8), today: d === today, market: info.market, items: items });
      }
      d = addDays(d, 1);
    }
    return out;
  }
  function holidays(cal, t) {
    var today = tradeDay(t);
    return arr(cal && cal.days).filter(function (x) { return x && x.day >= today && (x.market === 'early' || x.market === 'closed'); })
      .map(function (x) { return { ymd: x.day, text: dayLabel(x.day) + ': ' + (x.market === 'closed' ? 'CME closed, no session' : 'half day, halt ' + str(x.halt) + ' ET') }; });
  }
  /** banners: the contract roll (from the evening before its day) and half / closed days, when within 7 days */
  function banners(cal, wa, t) {
    var out = [], today = tradeDay(t), lim = addDays(today, 7), sm = cal && cal.summary;
    var roll = sm && sm.roll_day, from = '', to = '';
    arr(wa && wa.reminders).forEach(function (r) { var m = /(MNQ\s*\d{2}-\d{2})\s*(?:->|→)\s*(?:MNQ\s*)?(\d{2}-\d{2})/.exec(str(r && r.what)); if (m) { from = m[1]; to = 'MNQ ' + m[2]; if (!roll) roll = r.day; } });
    if (roll && roll >= today && roll <= lim) {
      var eve = addDays(roll, -1), at = etEpoch(eve, 1080);
      out.push({ k: 'roll', tone: 'gold', at: at, title: 'CONTRACT ROLL ' + dayLabel(eve) + ' evening',
        text: (from ? from + ' -> ' + to : 'MNQ Dec -> Mar') + ': the ' + dayLabel(roll) + ' session (opens ' + dayLabel(eve) + ' 18:00 ET) trades the new contract. The bot switches by itself.' });
    }
    arr(cal && cal.days).forEach(function (x) {
      if (!x || x.day < today || x.day > lim) return;
      if (x.market === 'early') out.push({ k: 'half', tone: 'warn', title: 'HALF DAY ' + dayLabel(x.day), text: 'CME halts ' + str(x.halt) + ' ET: no new entry after ' + hmOf(modOf(x.halt) - 15) + ', everything flat 5 min before.' });
      if (x.market === 'closed') out.push({ k: 'closed', tone: 'bad', title: 'CME CLOSED ' + dayLabel(x.day), text: 'No session, no trades.' });
    });
    return out;
  }

  /** weekdays strictly between a data day and today's trading day: 0 = current, 1+ = STALE (a weekend never makes data stale) */
  function behind(ymd, today) {
    if (!/^\d{4}-\d{2}-\d{2}$/.test(str(ymd)) || ymd >= today) return 0;
    var n = 0, d = addDays(ymd, 1), g = 0;
    while (d < today && g < 400) { var w = wdOf(d); if (w !== 0 && w !== 6) n += 1; d = addDays(d, 1); g += 1; }
    return n;
  }
  function ymdOfT(t) { return t == null ? '' : et(t).ymd; }


  // ------------------------------------------------------------------------------------------------ v8: the liquidity map (taken today, next draw)
  /** the chart post's packed bars -> [[t, o, h, l, c]] (an ES5 copy of nqbars.js unpack(): same deltas, gaps, tick; [] if invalid) */
  function unpackBars(p) {
    function I(v) { var n = num(v); return n == null ? null : Math.round(n); }
    var n = I(p && p.n);
    if (!isObj(p) || p.kind !== 'le-bars' || !(n > 0) || !(p.b instanceof Array) || p.b.length !== 4 * n || num(p.t0) == null || num(p.p0) == null) return [];
    var tf = I(p.tf) || 300, tick = num(p.tick) || 0.25, gaps = {}, out = [], prev = I(p.p0), t = I(p.t0);
    arr(p.g).forEach(function (g) { if (g instanceof Array && g.length >= 2 && I(g[0]) != null && I(g[1]) != null) gaps[I(g[0])] = I(g[1]); });
    for (var i = 0; i < n; i += 1) {
      var d0 = I(p.b[4 * i]), d1 = I(p.b[4 * i + 1]), d2 = I(p.b[4 * i + 2]), d3 = I(p.b[4 * i + 3]);
      if (d0 == null || d1 == null || d2 == null || d3 == null) return [];
      if (i) t = gaps[i] != null ? gaps[i] : t + tf;
      var o = prev + d0; out.push([t, o * tick, (o + d1) * tick, (o - d2) * tick, (o + d3) * tick]); prev = o + d3;
    }
    return out;
  }
  /** today's session high / low from the PC's 5-min bars ([t, o, h, l, c, ..]); null without bars from this trading day */
  function sessionHL(bars, today) {
    var t0 = etEpoch(addDays(today, -1), 1080), hi = null, lo = null, n = 0, last = null;
    arr(bars).forEach(function (b) { if (b && b[0] >= t0) { hi = hi == null ? b[2] : Math.max(hi, b[2]); lo = lo == null ? b[3] : Math.min(lo, b[3]); n += 1; last = b[0]; } });
    return n ? { hi: hi, lo: lo, n: n, t: last } : null;
  }
  /** Asia / London / NY high + low formed TODAY (from the bars), each taken when a later bar traded through it */
  function sessionLevels(bars, today) {
    var t0 = etEpoch(addDays(today, -1), 1080), out = [], b = arr(bars).filter(function (x) { return x && x[0] >= t0; });
    [['asia', 'Asia', 1080, 120], ['london', 'London', 120, 480], ['ny', 'NY', 480, 1020]].forEach(function (s) {
      var seg = [], after = [];
      b.forEach(function (x) { var m = et(x[0]).mod, inS = s[2] > s[3] ? (m >= s[2] || m < s[3]) : (m >= s[2] && m < s[3]); if (inS) seg.push(x); else if (seg.length) after.push(x); });
      if (seg.length < 3) return;
      var H = Math.max.apply(null, seg.map(function (x) { return x[2]; })), L = Math.min.apply(null, seg.map(function (x) { return x[3]; })), te = seg[seg.length - 1][0];
      var done = after.length > 0;                         // the session is over: its high / low are levels now
      if (!done) return;
      out.push({ name: s[1] + ' high', price: H, t: te, taken: after.some(function (x) { return x[2] > H; }) });
      out.push({ name: s[1] + ' low', price: L, t: te, taken: after.some(function (x) { return x[3] < L; }) });
    });
    return out;
  }
  /** was this level taken today? true / false from the session's bars; without bars only what the price itself proves (a high under
   *  the price now / a low over it = taken), else null = not known */
  var TODAY_LV = /asia|london|overnight|globex|\bny\b|new york|session/i;
  function takenOf(r, px, sess, bars, today) {
    if (!r || r.kind === 'price') return null;
    if (r.taken === true || r.taken === false) return r.taken;
    var isHigh = /high|\b(PDH|PWH|ONH|EQH)\b/i.test(r.name) ? true : /low|\b(PDL|PWL|ONL|EQL)\b/i.test(r.name) ? false : (px ? r.price >= px.price : true);
    // a level formed TODAY (overnight / Asia / London / the bots' sweep levels) sits inside today's range by definition: it is taken
    // only when a LATER bar went beyond it after the bar that made it
    if ((r.kind === 'sweep' || r.kind === 'on' || r.kind === 'sess' || TODAY_LV.test(r.name)) && bars && today) {
      var t0 = etEpoch(addDays(today, -1), 1080), seen = false, tk = 0.25;
      for (var i = 0; i < bars.length; i += 1) {
        var b = bars[i]; if (!b || b[0] < t0) continue;
        if (!seen) { seen = isHigh ? b[2] >= r.price - tk : b[3] <= r.price + tk; continue; }
        if (isHigh ? b[2] > r.price + tk : b[3] < r.price - tk) return true;
      }
      return seen ? false : null;
    }
    if (sess) return isHigh ? sess.hi >= r.price : sess.lo <= r.price;
    if (px) { if (isHigh && px.price > r.price) return true; if (!isHigh && px.price < r.price) return true; }
    return null;
  }
  /** the research file's next likely draw (liquidity_draws.json {v, t, levels: [{k, px, taken, p_next}]}): the open level with the
   *  highest p_next, else {pending: true}. Never invented: no file / no levels / pending = "research pending". */
  function nextDraw(dr) {
    if (!isObj(dr) || dr.pending || !arr(dr.levels).length) return { pending: true };
    var best = null;     // p_next is null when the research says it is not significant: such a level is never "the next draw"
    arr(dr.levels).forEach(function (l) { if (isObj(l) && !l.taken && l.p_next != null && num(l.p_next) != null && num(l.px) && (!best || l.p_next > best.p_next)) best = l; });
    if (!best) return arr(dr.levels).length ? { none: true, pending: true, t: num(dr.t) || parseT(dr.t) } : { pending: true };
    return { k: str(best.label || best.k), px: num(best.px), p: num(best.p_next), n: num(best.n), t: num(dr.t) || parseT(dr.t) || parseT(dr.day) };
  }

  /** the bot-window line: an open window whose bot says it is done for today reads "LIT done for today; next 02:00 ET (in ..)" */
  /** one row per bot (critic r1): {bot, state: open|done|next|none, val} - LIT · "02:00 · 15h 54m" (done / next), ATLAS · "open · 1h 54m" */
  function botRows(t, wins, cal, feed) {
    return ['LIT', 'ATLAS'].map(function (b) {
      var mine = wins.filter(function (w) { return w.bot === b; });
      if (!mine.length) return { bot: b, state: 'none', val: '—' };
      if (doneToday(feed, b.toLowerCase(), t)) {
        var nx = nextWindow(etEpoch(addDays(et(t).ymd, 1), 0), mine, cal), at = nx ? (nx.state === 'open' ? etEpoch(nx.ymd, nx.w.from) : nx.at) : null;
        return { bot: b, state: 'done', val: at ? hmOf(nx.w.from) + ' · ' + dur(at - t) : 'done today' };
      }
      var nw = nextWindow(t, mine, cal);
      if (!nw) return { bot: b, state: 'none', val: '—' };
      return nw.state === 'open' ? { bot: b, state: 'open', val: 'open · ' + dur(nw.end - t) } : { bot: b, state: 'next', val: hmOf(nw.w.from) + ' · ' + dur(nw.at - t) };
    });
  }
  function windowText(t, wins, cal, feed) {
    if (!wins.length) return { text: 'no window data' };
    var done = {}, k;
    ['LIT', 'ATLAS'].forEach(function (b) { if (doneToday(feed, b === 'LIT' ? 'lit' : 'atlas', t)) done[b] = 1; });
    var live = wins.filter(function (w) { return !done[w.bot]; }), nw = nextWindow(t, live, cal);
    for (k in done) if (Object.prototype.hasOwnProperty.call(done, k)) {
      // its next window after today's: search from tomorrow 00:00 ET (an open one there started at its own 'from')
      var mine = wins.filter(function (w) { return w.bot === k; }), nx = nextWindow(etEpoch(addDays(et(t).ymd, 1), 0), mine, cal);
      var tail = nx ? hmOf(nx.w.from) + ' ET (in ' + dur((nx.state === 'open' ? etEpoch(nx.ymd, nx.w.from) : nx.at) - t) + ')' : '';
      var head = k + ' done for today' + (tail ? '; next ' + tail : '');
      if (nw && nw.state === 'open') return { text: head + ' · ' + nw.w.bot + ' open ' + dur(nw.end - t) + ' left', on: true, done: true };
      return { text: head, done: true };
    }
    if (!nw) return { text: 'no window ahead' };
    return nw.state === 'open' ? { text: nw.w.bot + ' open · ' + dur(nw.end - t), on: true } : { text: nw.w.bot + ' opens in ' + dur(nw.at - t) + ' (' + hmOf(nw.w.from) + ')' };
  }

  var CORE = { unpackBars: unpackBars, sessionHL: sessionHL, sessionLevels: sessionLevels, takenOf: takenOf, nextDraw: nextDraw, kindIcon: kindIcon, stormOf: stormOf, botRows: botRows, behind: behind, feedParts: feedParts, doneToday: doneToday, windowText: windowText, prevTradeDay: prevTradeDay, et: et, etEpoch: etEpoch, tradeDay: tradeDay, dayInfo: dayInfo, marketNow: marketNow, nextSession: nextSession, botWindows: botWindows,
    nextWindow: nextWindow, tierOf: tierOf, newsEvents: newsEvents, typicalMove: typicalMove, newsState: newsState, livePrice: livePrice, ladder: ladder,
    regime: regime, vixBand: vixBand, biasCard: biasCard, week: week, holidays: holidays, banners: banners, parseT: parseT, ageText: ageText, dur: dur };

  // ------------------------------------------------------------------------------------------------ DOM helpers
  function el(tag, cls, txt) { var e = document.createElement(tag); if (cls) e.className = cls; if (txt != null) e.textContent = txt; return e; }
  function sv(tag, attrs) { var e = document.createElementNS(SVGNS, tag); for (var k in attrs) if (Object.prototype.hasOwnProperty.call(attrs, k)) e.setAttribute(k, attrs[k]); return e; }
  function clear(n) { while (n.firstChild) n.removeChild(n.firstChild); }
  var RM = false; try { RM = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (e) { RM = false; }
  /** the motion lane's low switch (NQX.motion.low(), 'nqx:motion' events) + reduced motion */
  function lowMotion() { try { return RM || !!(window.NQX && window.NQX.motion && window.NQX.motion.low && window.NQX.motion.low()); } catch (e) { return RM; } }
  function DS() { return window.NQX && window.NQX.design ? window.NQX.design : null; }
  /** a design-system icon (NQX.icons via x-design), or a quiet glyph without it */
  function ico(name, glyph) { var d = DS(); if (d && d.icon) { try { return d.icon(name, { size: 16 }); } catch (e) { /* fall through */ } } return el('i', 'xm-ico', glyph || ''); }
  /** a glass card that tilts a little under the finger (x-design tilt(); our own CSS 3D without it; off with reduced motion) */
  /** card(cls, title, pill, chip, icon, o) - o = {z: 1|2|3, live, micro: 'SRC <real file>'}: a v7 holo panel when x-design v7 is loaded */
  var MICRO = { 'xm-wx': 'SRC brief.json vix', 'xm-clock': 'SRC brief.json bots', 'xm-news': 'SRC econ_calendar.json', 'xm-levels': 'SRC PC post + brief + liquidity', 'xm-week': 'SRC weekahead + december.json' };
  function card(cls, title, pill, chip, icon) {
    var c = el('section', 'x-card xm-card ' + cls), h = el('header', 'x-card__head xm-h'), t = el('h3', 'x-card__title');
    if (icon && DS()) t.appendChild(ico(icon)); t.appendChild(document.createTextNode(title)); h.appendChild(t);
    var k = cls.split(' ')[0], d = DS();
    if (d && d.holo) {
      var hero = k === 'xm-wx';
      try { d.holo(c, { z: hero ? 3 : 2, live: hero && !lowMotion() }); } catch (e) { /* the v6 look stays */ }
      c.setAttribute('data-z', hero ? '3' : '2');
    }
    var mic = d && d.holo && MICRO[k] ? el('span', 'x-micro xm-micro', MICRO[k]) : null;
    var r = el('span', 'xm-hr'); if (chip) r.appendChild(chip); if (pill) r.appendChild(pill); h.appendChild(r);
    if (mic) h.appendChild(mic);
    c.appendChild(h);
    if (DS() && DS().tilt && !lowMotion()) DS().tilt(c);
    return c;
  }
  /** the data-age chip: x-age--fresh / --stale (with its date) / --none / --demo */
  // the design's age-chip markup (x-age[data-age]); a daily file is 'min' while it is the current trading day's, 'stale' after
  function chipEl(lvl, txt) { var V5 = { live: 'fresh', min: 'fresh', stale: 'stale', none: 'none', demo: 'demo' }, e = el('span', 'x-age x-age--' + V5[lvl], txt); e.setAttribute('data-age', lvl); e.setAttribute('role', 'status'); return e; }
  /** CME fully closed weekdays from december.json (the chips skip them, like the ladder's prevTradeDay) */
  function closedDays(cal) { return arr(cal && cal.days).filter(function (x) { return x && x.market === 'closed'; }).map(function (x) { return str(x.day); }); }
  function ageChip(S, ymd, lag) {
    if (S.demo) return chipEl('demo', 'DEMO');
    if (!ymd) return chipEl('none', 'no data');
    var d = DS();                         // one shared code path: x-design age(ts, {tradingDay, lag}) (weekdays in New York time)
    if (d && d.age) { try { var o = { tradingDay: true, lag: lag || 1, holidays: closedDays(S.cal) }; if (S.pinned) o.now = S.now() * 1000; return d.age(etEpoch(ymd, 720) * 1000, o).el; } catch (e) { /* our own below */ } }
    var b = behind(ymd, S.today);
    return b > (lag || 1) - 1 ? chipEl('stale', 'STALE · ' + dayLabel(ymd)) : chipEl('min', dayLabel(ymd));
  }
  /** numbers decode in (x-design v7), plain text without it */
  function setNum(node, text) { var d = DS(); if (d && d.decode && !lowMotion()) { try { d.decode(node, text); return; } catch (e) { /* plain */ } } node.textContent = text; }
  function pill(text, tone) { return el('span', 'xm-pill ' + (tone || ''), text); }
  function noData(c, text) { c.appendChild(el('p', 'xm-none', text)); return c; }
  /** detail behind a tap (the v6 rule: about 12 words a card, the rest here) */
  function more(label, lines) {
    var d = el('details', 'xm-more'); d.appendChild(el('summary', null, label));
    lines.forEach(function (l) { if (l) d.appendChild(el('p', null, l)); });
    return d;
  }
  var SHORT = [[/non-farm|payroll|jobs report/i, 'Jobs report'], [/\bcpi\b|consumer inflation/i, 'CPI'], [/fomc rate|rate decision/i, 'Fed decision'], [/press conf/i, 'Fed presser'],
    [/minutes/i, 'Fed minutes'], [/jobless/i, 'Jobless claims'], [/ism serv/i, 'ISM services'], [/ism manu/i, 'ISM manufacturing'], [/consumer sentiment/i, 'UoM sentiment'],
    [/inflation expect/i, 'UoM inflation exp.'], [/\bppi\b|producer/i, 'PPI'], [/retail sales/i, 'Retail sales'], [/\bgdp\b/i, 'GDP'], [/\bpce\b/i, 'PCE']];
  function shortTitle(t) { for (var i = 0; i < SHORT.length; i += 1) if (SHORT[i][0].test(t)) return SHORT[i][1]; return t.length > 26 ? t.slice(0, 25) + '…' : t; }

  // ------------------------------------------------------------------------------------------------ the clock ring (SVG poster; 3D through NQX.gl)
  var R0 = 92, CX = 110, CY = 110;
  function ang(mod) { return ((mod - 1080 + 1440) % 1440) / 1440 * 2 * Math.PI; }   // 18:00 at the top, clockwise
  function pt(r, a) { return [CX + r * Math.sin(a), CY - r * Math.cos(a)]; }
  function arcPath(r, m0, m1) {
    var a0 = ang(m0), span = ((m1 - m0 + 1440) % 1440 || 1440) / 1440 * 2 * Math.PI, a1 = a0 + span - 0.0001;
    var p0 = pt(r, a0), p1 = pt(r, a1);
    return 'M' + p0[0].toFixed(2) + ' ' + p0[1].toFixed(2) + ' A' + r + ' ' + r + ' 0 ' + (span > Math.PI ? 1 : 0) + ' 1 ' + p1[0].toFixed(2) + ' ' + p1[1].toFixed(2);
  }
  var SCOL = { asia: '#9d59ee', london: '#f1c14b', ny: '#77db89', 'break': '#ff6b81' };
  function ring(S) {
    var svg = sv('svg', { viewBox: '0 0 220 220', 'class': 'xm-ring', role: 'img', 'aria-label': 'Session clock, ET' });
    var defs = sv('defs', {}), f = sv('filter', { id: 'xmglow', x: '-50%', y: '-50%', width: '200%', height: '200%' });
    f.appendChild(sv('feGaussianBlur', { stdDeviation: '2.6', result: 'b' }));
    var mg = sv('feMerge', {}); mg.appendChild(sv('feMergeNode', { 'in': 'b' })); mg.appendChild(sv('feMergeNode', { 'in': 'SourceGraphic' })); f.appendChild(mg); defs.appendChild(f);
    var rg = sv('radialGradient', { id: 'xmcore' }); rg.appendChild(sv('stop', { offset: '0%', 'stop-color': '#2a1a44' })); rg.appendChild(sv('stop', { offset: '100%', 'stop-color': '#07050b' })); defs.appendChild(rg);
    svg.appendChild(defs);
    svg.appendChild(sv('circle', { cx: CX, cy: CY, r: 104, fill: 'url(#xmcore)', stroke: '#3e255e', 'stroke-width': 1 }));
    svg.appendChild(sv('circle', { cx: CX, cy: CY, r: R0, fill: 'none', stroke: '#1d1729', 'stroke-width': 11 }));
    var arcs = {};
    SESS.forEach(function (s) { arcs[s.k] = svg.appendChild(sv('path', { d: arcPath(R0, s.from, s.to), stroke: SCOL[s.k], 'stroke-width': s.k === 'break' ? 5 : 9, fill: 'none', opacity: 0.3, 'class': 'xm-arc xm-arc-' + s.k })); });
    svg.appendChild(sv('path', { d: arcPath(R0 + 7, 570, 960), stroke: '#77db89', 'stroke-width': 2, fill: 'none', opacity: 0.9 }));   // RTH 09:30-16:00
    var lanes = { LIT: 74, ATLAS: 64 };
    S.wins.forEach(function (w) { svg.appendChild(sv('path', { d: arcPath(lanes[w.bot] || 64, w.from, w.to), stroke: w.bot === 'LIT' ? '#f1c14b' : '#77db89', 'stroke-width': 5, fill: 'none', 'stroke-linecap': 'round', opacity: 0.75 })); });
    if (S.mk && S.mk.info && S.mk.info.halt != null) svg.appendChild(sv('path', { d: arcPath(R0, S.mk.info.halt, 1020), stroke: '#000', 'stroke-width': 11, fill: 'none', opacity: 0.75 }));
    [1080, 120, 480, 570, 960, 1020].forEach(function (m) {
      var a = ang(m), p0 = pt(R0 - 8, a), p1 = pt(R0 + 6, a);
      svg.appendChild(sv('line', { x1: p0[0], y1: p0[1], x2: p1[0], y2: p1[1], stroke: '#5b4a78', 'stroke-width': 1 }));
    });
    [[1080, '18'], [120, '02'], [480, '08'], [720, '12']].forEach(function (x) {     // hour marks sit ON the ring, one size
      var q = pt(R0, ang(x[0]));
      svg.appendChild(sv('circle', { cx: q[0].toFixed(1), cy: q[1].toFixed(1), r: 7.5, fill: '#0b0812', stroke: '#4d2e76', 'stroke-width': 1, 'class': 'xm-mark' }));
      var lb = sv('text', { x: q[0].toFixed(1), y: (q[1] + 3).toFixed(1), 'text-anchor': 'middle', 'class': 'xm-tk xm-mark' });
      lb.textContent = x[1]; svg.appendChild(lb);
    });
    var fa = ang(955), f0 = pt(58, fa), f1 = pt(80, fa);
    svg.appendChild(sv('line', { x1: f0[0], y1: f0[1], x2: f1[0], y2: f1[1], stroke: '#ff6b81', 'stroke-width': 1.5, 'stroke-dasharray': '2 2' }));
    S.evs.forEach(function (e) {
      if (tradeDay(e.at) !== S.today) return;
      var p = pt(R0 + 11, ang(et(e.at).mod));
      svg.appendChild(sv('circle', { cx: p[0].toFixed(1), cy: p[1].toFixed(1), r: e.tier.t === 1 ? 4 : 3, fill: e.tier.t === 1 ? '#ff6b81' : '#f1c14b', filter: 'url(#xmglow)' }));
    });
    var g = sv('g', { 'class': 'xm-needle' });
    g.appendChild(sv('line', { x1: CX, y1: CY - 40, x2: CX, y2: CY - R0 - 9, stroke: '#f6e7b8', 'stroke-width': 2.2, 'stroke-linecap': 'round', filter: 'url(#xmglow)' }));
    g.appendChild(sv('circle', { cx: CX, cy: CY - R0, r: 5.5, fill: '#f1c14b', stroke: '#000', 'stroke-width': 1.5, filter: 'url(#xmglow)' }));
    svg.appendChild(g);
    return { svg: svg, needle: g, arcs: arcs };
  }
  /** the 3D ring on the page's ONE shared WebGL canvas (NQX.gl.view, dash-gl): tilted glowing arcs, the open session lit and the
   *  others dim, bot windows gold / mint on inner rings, today's releases as glowing beads, a live needle. still: true = it renders
   *  only when the 1 s tick invalidates it. gl 'off' (reduced motion, no WebGL, Save-Data) = the poster = our SVG ring stays. */
  function glRing(host, S, ctl) {
    var G = window.NQX && window.NQX.gl;
    if (!G || typeof G.view !== 'function') return null;
    var wrap = host.parentNode;
    // the SVG ring hides only once the 3D one really drew a frame (gl's 'nqx-gl-drawn'): never two rings, never none
    host.addEventListener('nqx-gl-drawn', function () { if (wrap) wrap.classList.add('gl-on'); });
    try {
      return G.view(host, function (c) {
        var T = c.THREE, scene = c.scene, H = c.h || {}, C = c.C || {};
        var root = new T.Group(); root.rotation.x = -0.18; root.scale.setScalar(0.98); scene.add(root);   // = the SVG ring: 10deg tilt, R 92/220
        function mat(col, op) { var m = new T.MeshBasicMaterial({ color: col, transparent: true, opacity: op, depthWrite: false }); m.toneMapped = false; return m; }   // full palette colour (not dimmed by tone mapping)
        function arc(r, m0, m1, w, col, op) {
          var span = ((m1 - m0 + 1440) % 1440 || 1440) / 1440 * Math.PI * 2;
          var m = new T.Mesh(new T.TorusGeometry(r, w, 8, Math.max(8, Math.round(span * 20)), span), mat(col, op));
          m.rotation.z = Math.PI / 2 - ang(m0) - span; root.add(m); return m;   // clockwise from 18:00 at the top
        }
        var col = { asia: C.violet || '#9d59ee', london: C.gold || '#f1c14b', ny: C.mint || '#77db89', 'break': C.red || '#ff5a6e' }, sess = {};
        SESS.forEach(function (s) { sess[s.k] = arc(1.62, s.from, s.to, s.k === 'break' ? 0.04 : 0.11, col[s.k], 0.3); });
        S.wins.forEach(function (w) { arc(w.bot === 'LIT' ? 1.3 : 1.12, w.from, w.to, 0.055, w.bot === 'LIT' ? col.london : col.ny, 0.8); });
        var bead = new T.SphereGeometry(1, 12, 10);
        S.evs.forEach(function (e) {
          if (tradeDay(e.at) !== S.today) return;
          var a = ang(et(e.at).mod), b = new T.Mesh(bead, mat(e.tier.t === 1 ? col['break'] : col.london, 1));
          b.scale.setScalar(e.tier.t === 1 ? 0.085 : 0.06); b.position.set(1.82 * Math.sin(a), 1.82 * Math.cos(a), 0); root.add(b);
          if (H.glowSprite) { var g = H.glowSprite(e.tier.t === 1 ? col['break'] : col.london, 0.5); g.position.copy(b.position); root.add(g); }
        });
        var nd = new T.Group(), bar = new T.Mesh(new T.BoxGeometry(0.03, 1.15, 0.03), mat('#f6e7b8', 1));
        bar.position.y = 1.08; nd.add(bar);
        var tip = new T.Mesh(bead, mat(col.london, 1)); tip.scale.setScalar(0.11); tip.position.y = 1.62; nd.add(tip);
        if (H.glowSprite) { var tg = H.glowSprite(col.london, 0.7); tg.position.y = 1.62; nd.add(tg); }
        root.add(nd);
        ctl.gl = true;
        return {
          update: function () {
            var t = S.now(), p = et(t), k = ctl.sess;
            nd.rotation.z = -ang(p.mod + p.s / 60);
            for (var s in sess) if (Object.prototype.hasOwnProperty.call(sess, s)) sess[s].material.opacity = s === k ? 1 : 0.3;
          },
          resize: function () {},
          dispose: function () { ctl.gl = false; if (wrap) wrap.classList.remove('gl-on'); bead.dispose(); }
        };
      }, { still: true, poster: function () { return function () {}; }, fx: { bloom: 0.35, threshold: 0.85, toneMap: false } });     // the poster = the SVG ring already in place
    } catch (e) { return null; }
  }
  /** v7: Market = weather over the WORLD (gl world.add): cloud banks over the landscape, lightning only in a real 'storm';
   *  strongest at the market station. Real brief.json VIX only: demo / no VIX = nothing added. Added once per page. */
  var WW = null, WR = null;
  function worldWeather(S, G, st) {
    if (WW || S.demo || !st || !G || !G.world || typeof G.world.add !== 'function') return;
    try {
      WW = G.world.add(function (c) {
        var T = c.THREE, H = c.h || {}, g = new T.Group(), n = Math.round((6 + 18 * st.i) * (c.quality === 'low' ? 0.5 : 1)), cl = [];
        c.scene.add(g);
        for (var i = 0; i < n && H.glowSprite; i += 1) {
          var sp = H.glowSprite(st.k === 'storm' ? '#a98ad8' : '#c4a6f5', 6 + Math.random() * 8);
          sp.position.set(-30 + Math.random() * 60, 6 + Math.random() * 5, -25 - Math.random() * 30);
          sp.userData.v = 0.2 + Math.random() * 0.5 + st.i; if (sp.material) sp.material.opacity = 0.05 + 0.12 * st.i; g.add(sp); cl.push(sp);
        }
        var here = false, nextBolt = 4;
        return {
          update: function (dt) {
            dt = Math.min(dt || 0.03, 0.1);
            for (var k = 0; k < cl.length; k += 1) { var q = cl[k]; q.position.x += q.userData.v * dt; if (q.position.x > 32) q.position.x = -32; if (q.material) q.material.opacity = (here ? 0.12 : 0.05) + 0.12 * st.i; }
            if (st.k === 'storm' && H.burst) { nextBolt -= dt; if (nextBolt <= 0) { nextBolt = (here ? 3 : 9) + Math.random() * 5; try { H.burst(c.scene, { at: [-20 + Math.random() * 40, 9, -35], color: '#f6e7b8', count: here ? 40 : 16 }); } catch (e) { /* skip */ } } }
          },
          station: function (name) {
            here = name === 'market';
            if (G.world.fx && st.k === 'storm') { try { G.world.fx(here ? { grain: 0.06 } : { grain: 0.03 }); } catch (e) { /* defaults */ } }
          },
          dispose: function () { c.scene.remove(g); }
        };
      });
    } catch (e) { WW = null; }
  }
  /** the page background's gold NQ ribbon gets our live price (only a real, fresh PC price; never demo) */
  function feedAmbient(S) {
    var G = window.NQX && window.NQX.gl, px = S.px, v = vixBand(S.brief), st = stormOf(v);
    // the WORLD's weather only from a CURRENT VIX (the previous trading day's close or newer): stale data never paints the sky
    if (st && v && behind(v.date, S.today) > 0) st = null;
    // the world's own sky / fog / lightning (gl world.weather) when the engine has it; else our cloud + lightning content
    if (!S.demo && st && G && G.world && typeof G.world.weather === 'function') { try { G.world.weather({ band: st.k, intensity: st.i }); } catch (e) { /* optional */ } }
    // v8: GPU rain over the world, only in a real 'storm' (brief VIX band); one emitter per page, its rate follows the band
    if (!S.demo && st && G && G.world && typeof G.world.emitter === 'function') {
      try {
        if (!WR) WR = G.world.emitter({ shape: 'box', box: [120, 2, 60], at: [0, 20, -20], dir: [0, -1, 0], speed: 8, spread: 0.05, life: 2.5, color: 'violet', size: 0.08, rate: 0 });
        var tierK = G.tier === 'low' ? 0.25 : G.tier === 'mid' ? 0.5 : 1;     // gl: halve on 'mid' phones
        if (WR && WR.set) WR.set({ rate: st.k === 'storm' ? Math.round((600 + 1400 * st.i) * tierK) : 0 });
      } catch (e) { /* optional */ }
    }
    else worldWeather(S, G, st);
    if (S.demo || !G || !G.ambient || typeof G.ambient.setPrice !== 'function' || !px || px.t == null || S.now() - px.t > 1800) return;
    try { G.ambient.setPrice(px.price); } catch (e) { /* the background is optional */ }
  }

  // ------------------------------------------------------------------------------------------------ v7: MARKET WEATHER over the NQ world
  /** storm level from brief.json market.vix ONLY (its band word, else its value): {k: calm|normal|storm, i: 0..1, word} */
  function stormOf(v) {
    if (!v) return null;
    var b = String(v.band || '').toLowerCase(), k = /low|calm/.test(b) ? 'calm' : /normal/.test(b) ? 'normal' : /elev|high|extreme|storm/.test(b) ? 'storm' : v.value < 16 ? 'calm' : v.value < 25 ? 'normal' : 'storm';
    return { k: k, i: Math.max(0, Math.min(1, (v.value - 12) / 23)), word: k.toUpperCase() };
  }
  var WX_H = 48 * 3600;                                     // the timeline arc shows the next 48 h of releases
  function arcPt(f) { var a = 1 - f; return [a * a * 20 + 2 * a * f * 180 + f * f * 340, a * a * 92 + 2 * a * f * -30 + f * f * 92]; }
  function wxArc(S, svg, t) {
    clear(svg);
    svg.appendChild(sv('path', { d: 'M20 92 Q180 -30 340 92', fill: 'none', stroke: 'rgba(157,89,238,.55)', 'stroke-width': 1.2, 'stroke-dasharray': '2 4' }));
    svg.appendChild(sv('circle', { cx: 20, cy: 92, r: 4, fill: '#f1c14b' }));
    var now = sv('text', { x: 20, y: 106, 'text-anchor': 'middle', 'class': 'xm-wx-tk' }); now.textContent = 'NOW'; svg.appendChild(now);
    var end = sv('text', { x: 340, y: 106, 'text-anchor': 'middle', 'class': 'xm-wx-tk' }); end.textContent = '+48H'; svg.appendChild(end);
    var near = S.evs.filter(function (e) { return e.at > t && e.at - t <= WX_H; }).map(function (e) { return arcPt(0.04 + Math.sqrt((e.at - t) / WX_H) * 0.92)[0]; });
    [[3600, '1H'], [6 * 3600, '6H'], [24 * 3600, '24H']].forEach(function (m) { var q = arcPt(0.04 + Math.sqrt(m[0] / WX_H) * 0.92); if (near.some(function (x) { return Math.abs(x - q[0]) < 34; })) return; var x = sv('text', { x: q[0].toFixed(1), y: (q[1] + 14).toFixed(1), 'text-anchor': 'middle', 'class': 'xm-wx-tk' }); x.textContent = m[1]; svg.appendChild(x); });
    var up = S.evs.filter(function (e) { return e.at > t && e.at - t <= WX_H; }).slice(0, 6), lastX = -99;
    up.forEach(function (e, i) {
      var f = Math.sqrt((e.at - t) / WX_H), p = arcPt(0.04 + f * 0.92), t1 = e.tier.t === 1;   // sqrt time: the next hours get room
      svg.appendChild(sv('circle', { cx: p[0].toFixed(1), cy: p[1].toFixed(1), r: t1 ? 9 : 6, fill: t1 ? 'rgba(255,107,129,.25)' : 'rgba(241,193,75,.2)' }));
      svg.appendChild(sv('circle', { cx: p[0].toFixed(1), cy: p[1].toFixed(1), r: t1 ? 4.5 : 3, fill: t1 ? '#ff6b81' : '#f1c14b' }));
      if (Math.abs(p[0] - lastX) < 46 && i > 0) return;     // labels never collide: a close one keeps only its orb
      lastX = p[0];
      var lb = sv('text', { x: p[0].toFixed(1), y: (p[1] - 13).toFixed(1), 'text-anchor': p[0] < 70 ? 'start' : p[0] > 290 ? 'end' : 'middle', 'class': 'xm-wx-ev' + (t1 ? ' t1' : '') });
      lb.textContent = shortTitle(e.title) + ' ' + e.hm; svg.appendChild(lb);
    });
    return up;
  }
  /** the 3D weather (NQX.gl.view): clouds, rain and lightning whose density = the storm level; the poster = the CSS sky */
  function wxGl(host, S, st) {
    var G = window.NQX && window.NQX.gl;
    if (!G || typeof G.view !== 'function' || !st) return null;
    try {
      return G.view(host, function (c) {
        var T = c.THREE, scene = c.scene, H = c.h || {}, low = c.quality === 'low';
        var nRain = Math.round((st.k === 'calm' ? 0 : st.k === 'normal' ? 160 : 380) * (low ? 0.5 : 1)), nCloud = Math.round((8 + 26 * st.i) * (low ? 0.6 : 1));
        var root = new T.Group(); scene.add(root);
        var tint = st.k === 'storm' ? '#a98ad8' : st.k === 'normal' ? '#c4a6f5' : '#e0d0ff';
        var clouds = [];
        for (var i = 0; i < nCloud; i += 1) {
          var s = H.glowSprite ? H.glowSprite(tint, 1.4 + Math.random() * 1.6) : new T.Mesh(new T.PlaneGeometry(1.6, 0.7), new T.MeshBasicMaterial({ color: tint, transparent: true, opacity: 0.18, depthWrite: false }));
          s.position.set(-4.5 + Math.random() * 9, 1.05 + Math.random() * 0.8, -1 - Math.random() * 1.5);
          if (s.material) s.material.opacity = 0.22 + 0.3 * st.i;
          s.userData.v = 0.05 + Math.random() * 0.12 + 0.25 * st.i; root.add(s); clouds.push(s);
        }
        var pos = null, vel = null, rain = null, slant = 0.18 + 0.25 * st.i;
        if (nRain) {
          pos = new Float32Array(nRain * 6); vel = new Float32Array(nRain);
          for (var r = 0; r < nRain; r += 1) {
            var x = -4.2 + Math.random() * 8.4, y = -1.6 + Math.random() * 3.4, z = -0.5 + Math.random();
            pos.set([x, y, z, x - slant * 0.22, y - 0.22, z], r * 6); vel[r] = 3 + Math.random() * 2.5;
          }
          var g = new T.BufferGeometry(); g.setAttribute('position', new T.BufferAttribute(pos, 3));
          rain = new T.LineSegments(g, new T.LineBasicMaterial({ color: '#c9b6f0', transparent: true, opacity: 0.45 + 0.35 * st.i, depthWrite: false }));
          root.add(rain);
        }
        var bolt = null, flash = null, nextBolt = 2 + Math.random() * 4, boltLeft = 0;
        if (st.k === 'storm') {
          var bp = new Float32Array(9 * 3), bg = new T.BufferGeometry(); bg.setAttribute('position', new T.BufferAttribute(bp, 3));
          bolt = new T.Line(bg, new T.LineBasicMaterial({ color: '#f6e7b8', transparent: true, opacity: 0 })); root.add(bolt);
          flash = H.glowSprite ? H.glowSprite('#f6e7b8', 5) : null; if (flash) { flash.material.opacity = 0; flash.position.set(0, 1.4, -2); root.add(flash); }
        }
        var glow = H.glowSprite ? H.glowSprite('#f1c14b', 3.2) : null;                // a warm light where the horizon band sits
        if (glow) { glow.scale.set(9, 0.9, 1); glow.position.set(0, -1.05, -1.5); if (glow.material) glow.material.opacity = 0.35; root.add(glow); }
        var wrap = host.parentNode;
        host.addEventListener('nqx-gl-drawn', function () { if (wrap) wrap.classList.add('gl-on'); });
        return {
          update: function (dt, t) {
            dt = Math.min(dt || 0.016, 0.05);
            for (var i = 0; i < clouds.length; i += 1) { var cc = clouds[i]; cc.position.x += cc.userData.v * dt; if (cc.position.x > 4.8) cc.position.x = -4.8; }
            if (rain) {
              for (var r = 0; r < vel.length; r += 1) {
                var o = r * 6, d = vel[r] * dt;
                pos[o + 1] -= d; pos[o + 4] -= d; pos[o] -= d * slant; pos[o + 3] -= d * slant;
                if (pos[o + 4] < -1.8) { var nx = -4.2 + ((r * 7919) % 840) / 100, ny = 1.9; pos[o] = nx; pos[o + 1] = ny; pos[o + 3] = nx - slant * 0.22; pos[o + 4] = ny - 0.22; }
              }
              rain.geometry.attributes.position.needsUpdate = true;
            }
            if (bolt) {
              nextBolt -= dt;
              if (nextBolt <= 0) {
                var a = bolt.geometry.attributes.position.array, bx = -3 + Math.random() * 6, by = 1.7;
                for (var k = 0; k < 9; k += 1) { a[k * 3] = bx + (Math.random() - 0.5) * 0.35; a[k * 3 + 1] = by - k * 0.33; a[k * 3 + 2] = -1; bx = a[k * 3]; }
                bolt.geometry.attributes.position.needsUpdate = true; boltLeft = 0.14; nextBolt = 3 + Math.random() * 6;
              }
              boltLeft = Math.max(0, boltLeft - dt);
              bolt.material.opacity = boltLeft > 0 ? 1 : 0; if (flash) flash.material.opacity = boltLeft > 0 ? 0.35 : 0;
            }
            if (glow && glow.material) glow.material.opacity = 0.28 + 0.08 * Math.sin((t || 0) * 0.8);
          },
          resize: function () {},
          dispose: function () { if (wrap) wrap.classList.remove('gl-on'); }
        };
      }, { poster: function () { return function () {}; }, fx: { bloom: 0.9, threshold: 0.55 } });     // the poster = the CSS sky + rain already in the card
    } catch (e) { return null; }
  }
  function weatherCard(S, refs) {
    var v = vixBand(S.brief), st = stormOf(v), r = regime(S.lr), b = biasCard(S.bias, S.brief);
    var c = card('xm-wx xm-wx--' + (st ? st.k : 'none'), 'Market weather', null, v ? ageChip(S, v.date) : chipEl('none', 'no data'), 'sun');
    var view = el('div', 'xm-wxv'); c.appendChild(view);
    var host = view.appendChild(el('div', 'xm-gl'));
    view.appendChild(el('i', 'xm-wx-rain'));
    var top = view.appendChild(el('div', 'xm-wx-top'));
    top.appendChild(el('span', 'xm-wx-k', 'STORM INDEX'));
    setNum(top.appendChild(el('b', 'xm-wx-word', '')), st ? st.word : '—');
    top.appendChild(el('span', 'xm-wx-vix x-num', v ? 'VIX ' + v.value.toFixed(1) + (v.vxn ? ' · VXN ' + v.vxn.toFixed(1) : '') : 'VIX —'));
    var arc = sv('svg', { viewBox: '0 0 360 112', 'class': 'xm-wx-arc', role: 'img', 'aria-label': 'Releases in the next 48 hours' });
    view.appendChild(arc); refs.wxArc = arc; refs.wxNext = null;
    var band = view.appendChild(el('div', 'xm-wx-band'));
    band.style.setProperty('--xm-bh', (v && v.move != null ? Math.round(10 + Math.min(1, v.move / 600) * 34) : 10) + 'px');
    var bl = band.appendChild(el('div', 'xm-wx-bl'));
    bl.appendChild(el('span', 'xm-wx-k', 'EXPECTED MOVE'));
    setNum(bl.appendChild(el('b', 'x-num', '')), v && v.move != null ? String.fromCharCode(177) + fmtUsd(v.move * MNQ) + ' · ' + String.fromCharCode(177) + fmtPts(v.move) : '—');
    if (DS() && DS().parallax && !lowMotion()) { try { DS().parallax(top, 0.06); DS().parallax(arc, 0.03); DS().parallax(band, 0.05); } catch (e) { /* static */ } }
    refs.wxCd = view.appendChild(el('div', 'xm-wx-next x-num', ''));
    var hud = el('div', 'xm-wx-hud');
    function cell(k, val, sub, o) { var x = el('div', 'xm-wx-cell'); if (DS() && DS().holo) { try { DS().holo(x, { z: 2 }); x.setAttribute('data-z', '2'); } catch (e) { /* v6 box */ } } x.appendChild(el('span', 'xm-wx-k', k)); x.appendChild(el('b', null, val)); if (sub) x.appendChild(el('span', 'xm-wx-s', sub)); x.appendChild(o ? ageChip(S, o.date) : chipEl('none', 'no data')); hud.appendChild(x); }
    cell('PRESSURE', r ? r.word : '—', S.lr && num(S.lr.atr_ratio) != null ? 'swings ' + S.lr.atr_ratio + 'x' : '', r);
    var hit = S.brief && S.brief.bias && S.brief.bias.measured && S.brief.bias.measured['2021-25'];
    cell('WIND', b ? b.word : '—', hit ? 'bias ' + hit.hit_pct + '% hit' : '', b);
    cell('TARGET', v && v.move != null ? String.fromCharCode(177) + fmtUsd(v.move * MNQ) : '—', 'LIT, 18:00 open', v);
    c.appendChild(hud);
    var why = [];
    if (v) why.push('Storm index = brief.json VIX ' + v.value.toFixed(2) + ' (' + v.band.toLowerCase() + ', ' + v.date + '): ' + v.why + '.');
    if (r) why.push('Pressure = LIT regime ' + r.word + ' (as of ' + r.date + '): ' + r.why + '. ' + r.line);
    if (b) why.push('Wind = bias ' + b.word + ': ' + b.why);
    why.push('The arc shows releases in the next 48 h at their real times (red = Tier 1). Rain, clouds and lightning are drawn from the storm index; they are decoration, not data.');
    c.appendChild(more('Why', why));
    refs.wxHost = host; refs.wxSt = st;
    return c;
  }
  function wxTick(S, refs, t) {
    if (!refs.wxArc) return;
    if (!refs.wxAt || t - refs.wxAt >= 30) { refs.wxAt = t; refs.wxUp = wxArc(S, refs.wxArc, t); }
    var n = (refs.wxUp || []).filter(function (e) { return e.at > t; })[0];
    refs.wxCd.textContent = n ? 'NEXT · ' + shortTitle(n.title) + ' · ' + dur(n.at - t) : 'No release in 48 h';
  }

  // ------------------------------------------------------------------------------------------------ the cards
  function clockCard(S, refs) {
    var c = card('xm-clock', 'Session clock', refs.clockPill = pill('ET', 'mid'), null, 'clock');
    var wrap = el('div', 'xm-ringwrap'), r = ring(S);
    wrap.appendChild(r.svg); refs.needle = r.needle; refs.arcs = r.arcs;
    var host = wrap.appendChild(el('div', 'xm-gl'));
    var mid = el('div', 'xm-mid');
    refs.etNow = mid.appendChild(el('b', 'xm-now', '--:--'));
    refs.sessName = mid.appendChild(el('span', 'xm-sess', ''));
    wrap.appendChild(mid); c.appendChild(wrap);
    refs.glCtl = { gl: false, sess: '' };
    refs.glHost = host;
    var rows = el('div', 'xm-rows');
    var a = rows.appendChild(el('div', 'xm-row')); a.appendChild(el('span', 'k', 'Next')); refs.nextSess = a.appendChild(el('b', 'v', '-'));
    refs.bots = {};
    ['LIT', 'ATLAS'].forEach(function (bn) {
      var r = rows.appendChild(el('div', 'xm-row xm-bot')), k = r.appendChild(el('span', 'k'));
      var dot = k.appendChild(el('i', 'xm-dot')); k.appendChild(document.createTextNode(bn));
      refs.bots[bn] = { row: r, dot: dot, v: r.appendChild(el('b', 'v x-num', '-')) };
    });
    c.appendChild(rows);
    var key = el('div', 'xm-key');
    [['asia', 'Asia'], ['london', 'London'], ['ny', 'NY'], ['lit', 'LIT'], ['atlas', 'ATLAS'], ['news', 'News']].forEach(function (k) {
      var s = el('span', 'xm-k xm-k-' + k[0]); s.appendChild(el('i')); s.appendChild(document.createTextNode(k[1])); key.appendChild(s);
    });
    c.appendChild(key);
    var names = {}; S.wins.forEach(function (w) { (names[w.name] = names[w.name] || []).push(hmOf(w.from) + '-' + hmOf(w.to)); });
    var parts = []; for (var n in names) if (Object.prototype.hasOwnProperty.call(names, n)) parts.push(n.replace(/\s*\(LIT\)/, '') + ' ' + names[n].join(', '));
    c.appendChild(more('Windows', [parts.length ? 'Entry windows ET: ' + parts.join(' · ') + '.' : 'Entry windows: brief.json not loaded.',
      'Sessions ET: Asia 18:00-02:00, London 02:00-08:00, New York 08:00-17:00 (RTH 09:30-16:00). Bots flat 15:55; MFFU closes 16:10.',
      S.brief ? 'Source: brief ' + dayLabel(S.brief.day) + '.' : '']));
    return c;
  }

  function newsCard(S, refs) {
    var up = S.evs.filter(function (e) { return e.at + RAPID_POST > S.now(); }).slice(0, 4);
    var cy = ymdOfT(S.econT), cb = behind(cy, S.today);
    var c = card('xm-news', 'Next news', pill(up.length ? String(up.length) : '0', up.length ? 'mid' : 'ok'),
      ageChip(S, cy, 6), 'news');
    refs.newsCd = [];
    if (!up.length) return noData(c, S.evs.length ? 'No release left in the calendar.' : 'No calendar file reached.');
    var list = el('div', 'xm-nlist');
    up.forEach(function (e) {
      var n = el('article', 'xm-n t' + e.tier.t);
      var top = el('div', 'xm-ntop');
      top.appendChild(el('span', 'xm-tier', e.tier.t === 1 ? 'T1' : e.tier.t === 2 ? 'HIGH' : 'MED'));
      top.appendChild(el('b', 'xm-ntitle', shortTitle(e.title)));
      top.appendChild(el('span', 'xm-when', WDN[wdOf(e.ymd)] + ' ' + e.hm));
      n.appendChild(top);
      var bot = el('div', 'xm-nbot');
      var cd = bot.appendChild(el('div', 'xm-cd', ''));
      var mv = typicalMove(S.hubNews, e);
      if (mv) { var m = el('span', 'xm-mv'); m.appendChild(el('b', null, fmtUsd(mv.usd))); m.appendChild(el('span', null, 'usual 1st hr / MNQ')); bot.appendChild(m); }
      n.appendChild(bot);
      refs.newsCd.push({ node: cd, ev: e, card: n });
      list.appendChild(n);
    });
    c.appendChild(list);
    var lines = up.map(function (e) {
      var mv = typicalMove(S.hubNews, e);
      return dayLabel(e.ymd) + ' ' + e.hm + ' ET · ' + e.title + ' (' + e.tier.label + ')' + (mv ? ': usual first hour ' + fmtUsd(mv.usd) + '/MNQ, ' + mv.pts + ' pts, median of ' + (mv.n || '?') : '') + '.';
    });
    lines.push('Tier 1 (FOMC, minutes, jobs report, CPI): Zlarior + ATLAS (Builder) trade through with the normal stop. A Rapid funded account (applies once a Rapid is funded; today it is an eval) is flat with no orders 3 min before to 2.5 min after (MFFU: 2 min each side).');
    lines.push('Other releases: every bot trades through.');
    lines.push('Calendar ' + (S.econ ? str(S.econ.built) : 'news_week ' + str(S.newsWeek && S.newsWeek.built)) + (S.hubNews ? '; moves from the news hub ' + str(S.hubNews.asof) : '') + '.');
    c.appendChild(more('What the bots do', lines));
    return c;
  }

  var WEIGHT = { sweep: 3, pd: 3, sess: 2.6, on: 2.4, pw: 2, liq: 1.4 };
  /** the 3D liquidity tower (NQX.gl.view): every level a glowing ring at its height vs the price (the gold orb at the centre);
   *  buy-side (above) mint, sell-side (below) red, taken = dim and thin, the research's next draw pulses; tilts with the finger / phone */
  function lqGl(host, S, rows, nd) {
    var G = window.NQX && window.NQX.gl;
    if (!G || typeof G.view !== 'function' || !S.px) return null;
    var wrap = host.parentNode;
    host.addEventListener('nqx-gl-drawn', function () { if (wrap) wrap.classList.add('gl-on'); });
    var tilt = { x: 0, y: 0 };
    if (!lowMotion() && wrap) wrap.addEventListener('pointermove', function (e) { var b = wrap.getBoundingClientRect(); tilt.x = (e.clientX - b.left) / b.width - 0.5; tilt.y = (e.clientY - b.top) / b.height - 0.5; });
    try {
      return G.view(host, function (c) {
        var T = c.THREE, H = c.h || {}, root = new T.Group(); c.scene.add(root); root.rotation.x = 0.42;
        var lv = rows.filter(function (r) { return r.kind !== 'price'; }), span = 1;
        lv.forEach(function (r) { span = Math.max(span, Math.abs(r.dist)); });
        var rings = [], ring = new T.TorusGeometry(1, 0.025, 6, 64), bead = new T.SphereGeometry(1, 16, 12);
        function mat(col, op) { var m = new T.MeshBasicMaterial({ color: col, transparent: true, opacity: op, depthWrite: false }); m.toneMapped = false; return m; }
        lv.forEach(function (r) {
          var up = r.dist >= 0, tk = r.taken === true, w = WEIGHT[r.kind] || 1.4;
          var m = new T.Mesh(ring, mat(r.kind === 'sweep' || r.kind === 'sess' ? '#f1c14b' : up ? '#77db89' : '#ff6b81', tk ? 0.18 : 0.85));
          var rad = 0.55 + w * 0.32; m.scale.set(rad, rad, tk ? 0.5 : 1.4); m.rotation.x = Math.PI / 2;
          m.position.y = r.dist / span * 1.55; root.add(m);
          var isNext = nd && !nd.pending && Math.abs(nd.px - r.price) < 0.5;
          rings.push({ m: m, next: isNext, base: rad });
        });
        var orb = new T.Mesh(bead, mat('#f1c14b', 1)); orb.scale.setScalar(0.12); root.add(orb);
        if (H.glowSprite) { var g = H.glowSprite('#f1c14b', 1.1); root.add(g); }
        var axis = new T.Mesh(new T.CylinderGeometry(0.008, 0.008, 3.4, 6), mat('#9d59ee', 0.5)); root.add(axis);
        var ry = 0;
        return {
          update: function (dt, t) {
            dt = Math.min(dt || 0.016, 0.05); ry += dt * 0.25;
            root.rotation.y = ry + tilt.x * 0.6; root.rotation.x = 0.42 + tilt.y * 0.3;
            for (var i = 0; i < rings.length; i += 1) if (rings[i].next) { var k = 1 + 0.08 * Math.sin((t || 0) * 3); rings[i].m.scale.x = rings[i].m.scale.y = rings[i].base * k; }
          },
          resize: function () {},
          dispose: function () { ring.dispose(); bead.dispose(); if (wrap) wrap.classList.remove('gl-on'); }
        };
      }, { poster: function () { return function () {}; }, fx: { bloom: 0.8, threshold: 0.5, toneMap: false } });
    } catch (e) { return null; }
  }
  function levelsCard(S, refs) {
    var px = S.px, now = S.now(), sess = sessionHL(S.bars, tradeDay(now)), sl = sessionLevels(S.bars, tradeDay(now));
    var rows = ladder(px, S.brief, S.liq, S.feed, now, S.cal, sl), skip = liqSkipped(S.liq, now), nd = nextDraw(S.draws);
    rows.forEach(function (r) { r.taken = takenOf(r, px, sess, S.bars, tradeDay(now)); });
    var live = px && px.t != null && now - px.t < 1800;
    var c = card('xm-levels', 'Liquidity map', pill(px ? fmtPx(px.price) : 'no price', live ? 'ok' : 'warn'),
      live ? (DS() && DS().age && !S.demo ? DS().age(px.t * 1000, { fresh: 120, stale: 1800 }).el : chipEl(S.demo ? 'demo' : 'live', S.demo ? 'DEMO' : 'LIVE')) : ageChip(S, px ? ymdOfT(px.t) : ''), 'target');
    if (!rows.length) return noData(c, 'No levels reached yet.');
    // the 3D tower + its poster (the ladder below is the readable list)
    var tw = el('div', 'xm-lqv'); var host = tw.appendChild(el('div', 'xm-gl')); c.appendChild(tw);
    var leg = tw.appendChild(el('div', 'xm-lq-leg'));
    var nOpen = rows.filter(function (r) { return r.taken === false; }).length, nTk = rows.filter(function (r) { return r.taken === true; }).length;
    leg.appendChild(el('span', 'xm-lq-k', 'LEVELS ' + (rows.length - 1)));
    leg.appendChild(el('span', 'xm-lq-k up', 'OPEN ' + nOpen));
    leg.appendChild(el('span', 'xm-lq-k tk', 'TAKEN ' + nTk));
    leg.appendChild(el('span', 'xm-lq-k', sess ? 'BARS ' + hmOf(et(sess.t).mod) : 'NO BARS · price only'));
    // the next likely draw (research file), or "research pending"
    var nx = el('div', 'xm-lq-next' + (nd.pending ? ' pending' : ''));
    nx.appendChild(el('span', 'xm-wx-k', 'NEXT LIKELY DRAW'));
    if (nd.none) nx.appendChild(el('b', null, 'no significant draw today'));
    else if (nd.pending) nx.appendChild(el('b', null, 'research pending'));
    else {
      var dd = px ? nd.px - px.price : null;
      nx.appendChild(el('b', 'x-num', nd.k + ' ' + fmtPx(nd.px) + (dd != null ? ' · ' + (dd >= 0 ? '+' : '-') + fmtUsd(Math.abs(dd) * MNQ).replace('-', '') + ' · ' + fmtPts(dd) : '')));
      nx.appendChild(el('span', 'xm-wx-s', Math.round(nd.p * 100) + '% next' + (nd.n ? ' · based on ' + nd.n + ' days' : '')));
      nx.appendChild(nd.t ? ageChip(S, ymdOfT(nd.t)) : chipEl('none', 'no date'));
    }
    c.appendChild(nx);
    var lad = el('div', 'xm-ladder'); lad.setAttribute('role', 'list');
    var maxd = 1; rows.forEach(function (r) { if (r.dist != null) maxd = Math.max(maxd, Math.abs(r.dist)); });
    rows.forEach(function (r) {
      var old = !S.demo && r.stale;
      var row = el('div', 'xm-lv ' + (r.kind === 'price' ? 'now' : r.dist >= 0 ? 'up' : 'dn') + (r.kind === 'sweep' || r.kind === 'sess' ? ' sweep' : '') + (old ? ' old' : '') + (r.taken === true ? ' taken' : ''));
      row.setAttribute('role', 'listitem');
      if (r.kind !== 'price') {
        var near = 1 - Math.min(1, Math.abs(r.dist) / maxd);
        row.style.setProperty('--xm-w', Math.round(30 + (WEIGHT[r.kind] || 1) / 3 * 70) + '%');
        row.style.setProperty('--xm-z', (-(1 - near) * 40).toFixed(0) + 'px');
        row.style.setProperty('--xm-o', (0.55 + near * 0.45).toFixed(2));
        row.appendChild(el('i', 'xm-rung'));
      }
      row.appendChild(el('span', 'xm-lp', fmtPx(r.price)));
      var mid = el('span', 'xm-lm'); mid.appendChild(el('b', null, r.name));
      var sub = el('span', 'xm-lsub');
      if (r.taken === true) sub.appendChild(el('em', 'xm-tk', 'TAKEN'));
      else if (r.taken === false) sub.appendChild(el('em', 'xm-op', 'OPEN'));
      if (!nd.pending && r.kind !== 'price' && Math.abs(nd.px - r.price) < 0.5) sub.appendChild(el('em', 'xm-nx', 'NEXT'));
      if (old) sub.appendChild(el('span', 'xm-old', 'STALE · ' + (r.ymd ? dayLabel(r.ymd) : 'old')));
      else if (r.kind === 'sweep' || r.kind === 'sess') sub.appendChild(document.createTextNode(r.src));
      if (sub.firstChild) mid.appendChild(sub);
      row.appendChild(mid);
      if (r.kind === 'price') row.appendChild(el('span', 'xm-ld', px.t != null ? (old ? dayLabel(et(px.t).ymd) : ageText(now - px.t)) : 'age unknown'));
      else {
        var d = el('span', 'xm-ld'); d.appendChild(el('b', null, (r.dist >= 0 ? '+' : '-') + fmtUsd(Math.abs(r.dist) * MNQ).replace('-', ''))); d.appendChild(el('span', null, fmtPts(r.dist)));
        row.appendChild(d);
      }
      lad.appendChild(row);
    });
    c.appendChild(lad);
    c.appendChild(more('Sources', ['$ per MNQ ($2 a point), then points. Mint = buy-side liquidity above the price, red = sell-side below, gold = session / bot levels.',
      'Price: ' + (px ? px.src + (px.t != null ? ', ' + ageText(now - px.t) : '') : 'none') + '.',
      sess ? 'TAKEN / OPEN: from today\'s PC 5-min bars (session high ' + fmtPx(sess.hi) + ', low ' + fmtPx(sess.lo) + ', last bar ' + hmOf(et(sess.t).mod) + ' ET).' : 'No bars from today: TAKEN only where the price itself proves it (a high under the price, a low over it); the rest is not known.',
      nd.pending ? 'Next likely draw: research pending (nq/liquidity_draws.json has no levels yet).' : 'Next likely draw: nq/liquidity_draws.json, the open level with the highest p_next.',
      'Each level is dated by its own day; older than 2 trading days = hidden.' + (skip ? ' The liquidity map hub is for ' + dayLabel(skip) + ', so it is not shown.' : ''),
      'Futures only (NQ1! / NinjaTrader).']));
    if (refs) refs.lqLater = function () { if (refs.lqGl && refs.lqGl.remove) try { refs.lqGl.remove(); } catch (e) { /* gone */ } refs.lqGl = lqGl(host, S, rows, nd); };
    return c;
  }

  function weekCard(S) {
    var days = week(S.wa, S.econ, S.cal, S.now(), S.evs);
    var c = card('xm-week', 'Week ahead', null, null, 'calendar');
    var strip = el('div', 'xm-strip'), all = [];
    days.forEach(function (d) {
      var x = el('div', 'xm-day ' + d.market + (d.today ? ' today' : '') + (d.items.some(function (i) { return i.tone === 'bad'; }) ? ' hot' : ''));
      var h = el('div', 'xm-dh'); h.appendChild(el('span', null, d.wd)); h.appendChild(el('b', null, String(d.dnum))); x.appendChild(h);
      if (!d.items.length) x.appendChild(el('p', 'xm-quiet', 'quiet'));
      d.items.slice(0, 3).forEach(function (i) {
        var tx = /^\d{2}:\d{2} /.test(i.text) ? i.text.slice(0, 6) + shortTitle(i.text.slice(6)) : i.text.length > 30 ? i.text.slice(0, 29) + '…' : i.text;
        var p = el('p', 'xm-it ' + i.tone);
        if (/^(T1|HI|X|R|\u00bd)$/.test(i.icon)) p.appendChild(el('i', null, i.icon)); else { var ic = ico(i.icon, '\u2022'); ic.classList.add('xm-iti'); p.appendChild(ic); }   // deck icons, never emoji
        p.appendChild(document.createTextNode(tx)); x.appendChild(p);
      });
      d.items.forEach(function (i) { all.push(d.label + ': ' + i.text); });
      strip.appendChild(x);
    });
    c.appendChild(strip);
    var hol = holidays(S.cal, S.now());
    if (hol.length) { var hl = el('div', 'xm-hol'); hl.appendChild(el('b', null, 'CME')); hl.appendChild(el('span', null, hol.map(function (h) { return h.text.replace(/: CME closed, no session/, ' closed').replace(/: half day, halt (\S+) ET/, ' half day $1'); }).join(' · '))); c.appendChild(hl); }
    var srcs = [];
    if (S.wa) srcs.push('Week plan ' + str(S.wa.made) + '.');
    if (S.cal) srcs.push('December plan ' + str(S.cal.made) + ' (CME posts holiday hours about 2 weeks ahead).');
    if (S.econ) srcs.push('Calendar ' + str(S.econ.built) + '.');
    var h = S.health; if (isObj(h)) srcs.push('Data ' + (str(h.status) || '?').toUpperCase() + ': ' + str(h.say) + ' (checked ' + str(h.built) + ').');
    c.appendChild(more('Details', all.concat(srcs.length ? srcs : ['weekahead.json / december.json not reached.'])));
    return c;
  }
  // ------------------------------------------------------------------------------------------------ data
  var FILES = { brief: 'brief.json', econ: 'econ_calendar.json', newsWeek: 'news_week.json', wa: 'weekahead.json', cal: 'december.json', lr: 'lit_regime.json', bias: 'bias.json', liq: 'hubs/liquidity.json', hubNews: 'hubs/news.json', health: 'data_health.json', draws: 'liquidity_draws.json' };
  function load(base) {
    var early = window.NQ_EARLY && window.NQ_EARLY.json ? window.NQ_EARLY.json : {};
    var keys = Object.keys(FILES), out = {};
    return Promise.all(keys.map(function (k) {
      var f = FILES[k], pre = early['./' + f];
      var p = pre && typeof pre.then === 'function' ? pre : (typeof fetch === 'function' ? fetch(base + f, { cache: 'no-cache' }).then(function (r) { return r.ok ? r.json() : null; }) : Promise.resolve(null));
      return p.then(function (j) { out[k] = isObj(j) ? j : null; }, function () { out[k] = null; });
    })).then(function () { return out; });
  }

  // ------------------------------------------------------------------------------------------------ mount
  function skeleton(root) {
    clear(root);
    var g = el('div', 'xm-grid');
    for (var i = 0; i < 4; i += 1) { var s = el('section', 'xm-card xm-skel'); s.appendChild(el('i')); s.appendChild(el('i')); s.appendChild(el('i')); g.appendChild(s); }
    root.appendChild(g);
  }
  function build(root, D, opt) {
    var t0 = opt.now0, w0 = Date.now() / 1000;
    var S = {
      now: function () { return t0 != null ? t0 + (Date.now() / 1000 - w0) : Date.now() / 1000; },
      brief: D.brief, econ: D.econ, newsWeek: D.newsWeek, wa: D.wa, cal: D.cal, lr: D.lr, bias: D.bias, liq: D.liq, hubNews: D.hubNews, health: D.health,
      home: D.home || null, feed: D.feed || {}, cal: D.cal, demo: !!opt.demo, draws: D.draws || null, bars: D.bars || null, pinned: t0 != null
    };
    S.econT = D.econ ? parseT(D.econ.built) : D.newsWeek ? parseT(D.newsWeek.built) : null;
    S.evs = newsEvents(D.econ, D.newsWeek);
    S.wins = botWindows(D.brief);
    S.px = livePrice(S.feed, D.liq, D.brief);
    var now = S.now(); S.today = tradeDay(now); S.mk = marketNow(now, D.cal);
    clear(root);
    root.classList.add('xm-root'); root.classList.add('x-root');
    function lowCls() { root.classList.toggle('xm-low', lowMotion()); }
    lowCls(); window.addEventListener('nqx:motion', lowCls);
    var refs = {};
    // the section head is frame's (critic r1): we start at the content; demo data still says DEMO up top
    if (S.demo) { var dh = el('div', 'xm-top'); dh.appendChild(DS() && DS().demoBadge ? DS().demoBadge() : pill('DEMO DATA', 'warn')); root.appendChild(dh); }
    // event rows (critic r0): icon · short label · tabular countdown; the full text behind a tap
    var evs = el('div', 'xm-evs');
    banners(D.cal, D.wa, now).forEach(function (b) {
      var x = el('details', 'xm-ev xm-banner ' + b.tone + ' ' + b.k), sm = el('summary');
      sm.appendChild(ico(b.k === 'roll' ? 'refresh' : b.k === 'half' ? 'clock' : 'warning', b.k === 'roll' ? String.fromCharCode(8635) : b.k === 'half' ? String.fromCharCode(189) : String.fromCharCode(215)));
      var m = /->\s*(?:MNQ\s*)?(\d{2}-\d{2})/.exec(b.text), dl = /^\S+ \S+ \S+ (\S+ \d+)/.exec(b.title);
      sm.appendChild(el('span', 'xm-evl', b.k === 'roll' ? 'Roll to ' + (m ? m[1] : 'Mar') + ' · ' + b.title.replace(/^CONTRACT ROLL /, '').replace(' evening', ' eve') : b.k === 'half' ? 'Half day ' + (dl ? dl[1] : '') : 'CME closed ' + (dl ? dl[1] : '')));
      var cd = sm.appendChild(el('em', 'xm-evc', ''));
      if (b.k === 'roll') { refs.rollCd = cd; refs.rollAt = b.at; }
      else { var dd = /(\d{4}-\d{2}-\d{2})/.exec(b.k); cd.textContent = ''; }
      x.appendChild(sm); x.appendChild(el('p', null, b.title + ': ' + b.text));
      evs.appendChild(x);
    });
    refs.band = el('div', 'xm-band xm-ev');
    refs.band.setAttribute('role', 'status'); refs.band.setAttribute('aria-live', 'polite');
    refs.bandK = refs.band.appendChild(el('b', 'xm-bk', ''));
    refs.bandL = refs.band.appendChild(el('span', 'xm-evl', ''));
    refs.bandC = refs.band.appendChild(el('em', 'xm-evc', ''));
    evs.appendChild(refs.band);
    root.appendChild(evs);
    var grid = el('div', 'xm-grid');
    var wxSlot = grid.appendChild(el('section', 'xm-card xm-skel xm-wx'));   // v7 hero: built in the first frame (motion: no 170 ms task)
    grid.appendChild(clockCard(S, refs));
    // budget (motion r1): one card per frame, so no build task tops ~50 ms; placeholders keep the height (no layout shift)
    var raf = window.requestAnimationFrame || function (f) { return setTimeout(f, 16); };
    var newsSlot = grid.appendChild(el('section', 'xm-card xm-skel')), lvCard = grid.appendChild(el('section', 'xm-card xm-skel xm-levels'));
    raf(function () {
      var w = weatherCard(S, refs); grid.replaceChild(w, wxSlot); tick();
      raf(function () {
      var n = newsCard(S, refs); grid.replaceChild(n, newsSlot); tick();
      raf(function () { var l = levelsCard(S, refs); if (lvCard.parentNode) grid.replaceChild(l, lvCard); lvCard = l; if (refs.glReady && refs.lqLater) refs.lqLater(); });
      });
    });
    function redrawLv() {                     // new price / bars: the liquidity map again (+ a scan pass, + its 3D tower once gl is up)
      var n = levelsCard(S, refs); if (lvCard.parentNode) lvCard.parentNode.replaceChild(n, lvCard); lvCard = n;
      var ds = DS(); if (ds && ds.scan) { try { ds.scan(n); } catch (e) { /* no scan */ } }
      if (refs.glReady && refs.lqLater) refs.lqLater();
      if (typeof tick === 'function') tick();
    }
    function setFeed(d) {                     // a fresh PC post: new price + glance -> redraw the ladder; the 1 s tick reads S.feed
      if (!isObj(d) || S.demo) return;
      S.feed = d; S.px = livePrice(d, D.liq, D.brief); feedAmbient(S);
      redrawLv();
    }
    // today's PC 5-min bars (the chart feed: window.NQCHART + 'nq-bars'; nqbars.js unpack) -> TAKEN / OPEN + the session highs / lows
    function pullBars() {
      var C = window.NQCHART, post = C && C.S && C.S.post;
      if (!post || S.demo) return;
      var b = unpackBars(post); if (b.length) { S.bars = b; redrawLv(); }
    }
    window.addEventListener('nq-bars', pullBars);
    function onHome(e) { setFeed(e && e.detail); }   // the page's merged PC post (nq.js 'nq-home')
    window.addEventListener('nq-home', onHome);
    root.appendChild(grid);
    // below the first screen: drawn when the main thread is free
    var later = window.requestIdleCallback || function (f) { return setTimeout(f, 60); };
    later(function () {
      // v7: regime / bias / VIX live in the weather readout (one number, one place); the dials card is retired
      grid.appendChild(weekCard(S));
      root.appendChild(el('p', 'xm-foot', 'Display only · times ET · every number dated'));
      refs.gl = glRing(refs.glHost, S, refs.glCtl);     // the 3D ring once the page is idle (the SVG ring is its poster)
      refs.wxGl = wxGl(refs.wxHost, S, refs.wxSt);
      refs.glReady = true; if (refs.lqLater) refs.lqLater();
      pullBars();
      if (!refs.gl && !(window.NQX && window.NQX.gl)) window.addEventListener('load', function () { if (!refs.gl) { refs.gl = glRing(refs.glHost, S, refs.glCtl); refs.wxGl = wxGl(refs.wxHost, S, refs.wxSt); refs.glReady = true; if (refs.lqLater) refs.lqLater(); feedAmbient(S); } });
      feedAmbient(S);
    });
    function tick() {
      var t = S.now(), p = et(t), mk = marketNow(t, D.cal);
      wxTick(S, refs, t);
      refs.etNow.textContent = pad(p.h) + ':' + pad(p.mi) + ':' + pad(p.s);
      refs.sessName.textContent = mk.open ? (mk.sess ? mk.sess.name : '') : 'Closed · ' + mk.closedWhy;
      refs.clockPill.textContent = (mk.open ? 'OPEN' : 'CLOSED') + ' · ET';
      refs.clockPill.className = 'xm-pill ' + (mk.open ? 'ok' : 'bad');
      var sk = mk.open && mk.sess ? mk.sess.k : '';
      if (refs.glCtl.sess !== sk || !refs.arcLit) { refs.glCtl.sess = sk; refs.arcLit = 1; for (var ak in refs.arcs) if (Object.prototype.hasOwnProperty.call(refs.arcs, ak)) refs.arcs[ak].setAttribute('opacity', ak === sk ? '0.95' : '0.28'); }
      if (refs.gl && refs.gl.invalidate) refs.gl.invalidate();
      refs.needle.setAttribute('transform', 'rotate(' + (ang(p.mod + p.s / 60) * 180 / Math.PI).toFixed(2) + ' ' + CX + ' ' + CY + ')');
      var ns = nextSession(t, D.cal);
      refs.nextSess.textContent = ns ? ns.name + ' · ' + dur(ns.at - t) + (ns.at - t > 72000 ? ' (' + WDN[et(ns.at).wd] + ' ' + hmOf(et(ns.at).mod) + ')' : '') : '-';
      botRows(t, S.wins, D.cal, S.feed).forEach(function (r) { var x = refs.bots[r.bot]; if (!x) return; x.v.textContent = r.val; x.row.setAttribute('data-state', r.state); x.row.setAttribute('aria-label', r.bot + ' ' + ({ open: 'window open', done: 'done for today, next window', next: 'next window' }[r.state] || '') + ' ' + r.val); });
      (refs.newsCd || []).forEach(function (x) {
        var d = x.ev.at - t;
        if (x.ev.tier.t === 1 && d <= RAPID_PRE && d > -RAPID_POST) { x.node.textContent = d > 0 ? dur(d) : 'LIVE +' + dur(-d); x.card.className = 'xm-n t1 live'; }
        else if (d > 0) { x.node.textContent = dur(d); x.card.className = 'xm-n t' + x.ev.tier.t + (d < 900 ? ' soon' : ''); }
        else { x.node.textContent = 'out ' + dur(-d) + ' ago'; x.card.className = 'xm-n t' + x.ev.tier.t + ' past'; }
      });
      var st = newsState(S.evs, t);
      if (st.state === 'in') {
        refs.band.className = 'xm-band xm-ev in';
        refs.bandK.textContent = 'NEWS WINDOW'; refs.bandL.textContent = shortTitle(st.ev.title) + ' · ' + st.ev.hm;
        refs.bandC.textContent = st.to > 0 ? dur(st.to) : '+' + dur(-st.to);
      } else if (st.state === 'soon') {
        refs.band.className = 'xm-band xm-ev soon';
        refs.bandK.textContent = st.ev.tier.t === 1 ? 'T1' : 'NEWS'; refs.bandL.textContent = shortTitle(st.ev.title) + ' · ' + st.ev.hm; refs.bandC.textContent = dur(st.to);
      } else { refs.band.className = 'xm-band xm-ev'; refs.bandK.textContent = ''; refs.bandL.textContent = ''; refs.bandC.textContent = ''; }
      if (refs.rollCd) refs.rollCd.textContent = refs.rollAt > t ? dur(refs.rollAt - t) : 'now';
    }
    tick();
    var iv = setInterval(function () { if (!document.hidden) tick(); }, 1000);
    return { stop: function () { clearInterval(iv); window.removeEventListener('nq-home', onHome); window.removeEventListener('nq-bars', pullBars); if (refs.lqGl && refs.lqGl.remove) try { refs.lqGl.remove(); } catch (e) { /* gone */ } window.removeEventListener('nqx:motion', lowCls); if (refs.gl && refs.gl.remove) try { refs.gl.remove(); } catch (e) { /* gone */ } if (refs.wxGl && refs.wxGl.remove) try { refs.wxGl.remove(); } catch (e) { /* gone */ } }, tick: tick, state: S, setFeed: setFeed };
  }

  // the demo fixture lives in x-market-demo.js, loaded only for ?demo=1 or when no file is reached (budget: the live page never downloads it)
  var ME = (document.currentScript && document.currentScript.src) || '';
  function loadDemo() {
    if (window.NQX.marketDemo) return Promise.resolve(window.NQX.marketDemo());
    return new Promise(function (res) {
      var sc = document.createElement('script'); sc.src = ME ? ME.replace(/x-market\.js(\?.*)?$/, 'x-market-demo.js$1') : 'x-market-demo.js';
      sc.onload = function () { res(window.NQX.marketDemo ? window.NQX.marketDemo() : null); }; sc.onerror = function () { res(null); };
      document.head.appendChild(sc);
    });
  }
  var DEMO_NOW = 1796390880;   // Fri 2026-12-04 08:28:00 ET (two minutes before the jobs report: the red band is on)

  function mount(root, ctx) {
    ctx = ctx || {};
    if (!root) return null;
    var base = str(ctx.base); if (base && !/\/$/.test(base)) base += '/';
    var handle = { stop: function () {} };
    if (ctx.demo) {
      skeleton(root);
      loadDemo().then(function (d) {
        if (!d) { clear(root); root.appendChild(el('p', 'xm-none', 'Demo data did not load.')); return; }
        d.home.generated_t = DEMO_NOW; d.feed = { home: d.home };
        var h = build(root, d, { demo: true, now0: num(ctx.now) != null ? num(ctx.now) : DEMO_NOW });
        handle.stop = h.stop; handle.state = h.state;
      });
      return handle;
    }
    skeleton(root);
    load(base).then(function (D) {
      var any = false; for (var k in D) if (D[k]) any = true;
      var feed = isObj(ctx.feed) && Object.keys(ctx.feed).length ? ctx.feed : (isObj(window.NQ_HOME) ? window.NQ_HOME : {});
      D.feed = feed; D.home = isObj(feed.home) ? feed.home : (feed.live ? feed : null);
      if (!any && !D.home) {                     // nothing reached: the demo, clearly labelled, never a blank card
        loadDemo().then(function (dd) {
          if (!dd) { clear(root); root.appendChild(el('p', 'xm-none', 'No market files reached yet.')); return; }
          dd.home.generated_t = DEMO_NOW; dd.feed = { home: dd.home };
          var hd = build(root, dd, { demo: true, now0: DEMO_NOW });
          root.insertBefore(el('p', 'xm-none', 'No market files reached: showing the demo. The real deck returns when the site files load.'), root.firstChild);
          handle.stop = hd.stop; handle.state = hd.state;
        });
        return;
      }
      var h = build(root, D, { demo: false, now0: num(ctx.now) });
      handle.stop = h.stop; handle.state = h.state;
      // no PC post given: fetch it ourselves (pc_feed.js fetchLatest, the same post the cockpit / accounts read), every 60 s while visible
      if (!isObj(feed.lite) && window.PC_FEED && typeof window.PC_FEED.fetchLatest === 'function') {
        var busy = false, url = new URL(base + '../status_feed.json', location.href).href;
        var pull = function () {
          if (busy || document.hidden) return; busy = true;
          Promise.resolve().then(function () { return window.PC_FEED.fetchLatest({ feedUrl: url }); })
            .then(function (lite) { busy = false; if (isObj(lite)) h.setFeed({ home: D.home, lite: lite }); }, function () { busy = false; });
        };
        pull();
        var pv = setInterval(pull, 60000), st0 = h.stop;
        handle.stop = function () { clearInterval(pv); st0(); };
      }
    });
    return handle;
  }

  NQX.market = { mount: mount, core: CORE, demoNow: DEMO_NOW };
})();
