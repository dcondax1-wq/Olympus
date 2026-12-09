/* MARKETS core (day-ascend-mkt 2026-12-09, PROJECT ASCEND 3.4 "Live market intelligence"; docs/NQ_PRICE_TRUTH.md section 6).
   PURE: no DOM, no network, no storage. window.MKTCORE in the page, module.exports in node (tests/test_nq_markets.py).
   Every figure it returns carries its SOURCE and its AGE; a root the PC does not record says "not connected" and what it needs.

   Licensing rule (CME): a price less than 10 minutes old is real-time and goes ONLY to the owner's own phone over his private link.
   On the public site this core never returns an intraday price younger than DELAY_S; it returns daily closes of complete sessions.

     ROOTS                          the 9 futures roots: NQ ES RTY YM CL GC ZN 6E VX (+ name, decimals, tick)
     etParts(tSec)                  {y, mo, d, wd, h, mi, s, min} New York wall clock
     globex(tSec)                   'open' | 'halt' (17:00-18:00 ET) | 'weekend'  (CME Globex; exchange holidays are not known here)
     sessions(tSec)                 [{id, name, from, to, open, at (unix s of the next change), text}] Asia / London / New York
     roll(tSec)                     the NQ quarterly roll: {front, next, rollDay, expiry, days, text} (= pricetruth.frontSym's rule)
     rows(input, nowS)              the instrument table: private = the PC snapshot, public = daily closes only
     vol(daily, snap, nowS)         VIX / VXN / VIX3M term + NQ ATR(14) in points and $ per contract
     liquidity(snap, nowS)          spread + top-5 depth + imbalance of the newest book snapshot (private link only)
     calendar(week, econ, nowS)     upcoming high-impact US events (7 days), merged and de-duplicated, with a countdown
     health(src, nowS)              every source: ok / old / missing, with its age
     unavailable()                  what the page does NOT show and why (breadth, news headlines, ...) */
(function (root) {
  'use strict';
  var DELAY_S = 600, LIVE_S = 10, RECENT_S = 20 * 60;
  var ROOTS = [
    { root: 'NQ', name: 'Nasdaq-100', dec: 2, tick: 0.25, pt: 20, alias: 'NQ / MNQ' },
    { root: 'ES', name: 'S&P 500', dec: 2, tick: 0.25, pt: 50 },
    { root: 'RTY', name: 'Russell 2000', dec: 1, tick: 0.1, pt: 50 },
    { root: 'YM', name: 'Dow', dec: 0, tick: 1, pt: 5 },
    { root: 'CL', name: 'Crude oil', dec: 2, tick: 0.01, pt: 1000 },
    { root: 'GC', name: 'Gold', dec: 1, tick: 0.1, pt: 100 },
    { root: 'ZN', name: '10-year note', dec: 4, tick: 1 / 64, pt: 1000 },
    { root: '6E', name: 'Euro FX', dec: 5, tick: 0.00005, pt: 125000 },
    { root: 'VX', name: 'VIX futures', dec: 2, tick: 0.05, pt: 1000 }
  ];
  var MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  var WD = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];

  function isObj(v) { return v != null && typeof v === 'object' && !Array.isArray(v); }
  function num(v) { return typeof v === 'number' && isFinite(v) ? v : (typeof v === 'string' && v.trim() !== '' && isFinite(+v) ? +v : null); }
  function str(v, n) { if (v == null) return ''; var s = String(v).replace(/\s+/g, ' ').trim(); return s.length > (n || 160) ? s.slice(0, (n || 160) - 1) + '…' : s; }

  // ---------------------------------------------------------------- New York time
  var FMT = null;
  function etParts(tSec) {
    var d = new Date(tSec * 1000);
    try {
      FMT = FMT || new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', second: '2-digit', hourCycle: 'h23', weekday: 'short' });
      var o = {}; FMT.formatToParts(d).forEach(function (p) { o[p.type] = p.value; });
      var r = { y: +o.year, mo: +o.month, d: +o.day, wd: WD.indexOf(o.weekday), h: +o.hour % 24, mi: +o.minute, s: +o.second };
      r.min = r.h * 60 + r.mi; return r;
    } catch (e) {   // no Intl time zones: EST (-5 h), said nowhere as exact
      var u = new Date(tSec * 1000 - 5 * 3600000);
      return { y: u.getUTCFullYear(), mo: u.getUTCMonth() + 1, d: u.getUTCDate(), wd: u.getUTCDay(), h: u.getUTCHours(), mi: u.getUTCMinutes(), s: u.getUTCSeconds(), min: u.getUTCHours() * 60 + u.getUTCMinutes() };
    }
  }
  /** ET offset (s to add to UTC) at tSec */
  function offsetAt(tSec) { var p = etParts(tSec); return Date.UTC(p.y, p.mo - 1, p.d, p.h, p.mi, p.s) / 1000 - Math.floor(tSec); }
  /** unix s of a New York wall-clock time */
  function fromET(y, mo, d, h, mi) { var w = Date.UTC(y, mo - 1, d, h, mi || 0) / 1000; var t = w - offsetAt(w); return w - offsetAt(t); }
  function hm(tSec) { var p = etParts(tSec); return (p.h < 10 ? '0' : '') + p.h + ':' + (p.mi < 10 ? '0' : '') + p.mi + ' ET'; }
  function dayText(tSec) { var p = etParts(tSec); return WD[p.wd] + ' ' + MON[p.mo - 1] + ' ' + p.d; }
  function ageText(s) {
    if (s == null || !isFinite(s)) return 'unknown age';
    s = Math.max(0, Math.round(s));
    if (s < 60) return s + ' s ago';
    if (s < 3600) return Math.floor(s / 60) + ' min ago';
    if (s < 86400) { var h = Math.floor(s / 3600), m = Math.floor((s % 3600) / 60); return h + ' h' + (m ? ' ' + m + ' min' : '') + ' ago'; }
    var dd = Math.floor(s / 86400); return dd + ' day' + (dd === 1 ? '' : 's') + ' ago';
  }
  function inText(s) {
    s = Math.max(0, Math.round(s));
    if (s < 3600) return Math.max(1, Math.ceil(s / 60)) + ' min';
    if (s < 86400) { var h = Math.floor(s / 3600), m = Math.floor((s % 3600) / 60); return h + ' h' + (m ? ' ' + m + ' min' : ''); }
    var d = Math.floor(s / 86400), hh = Math.floor((s % 86400) / 3600); return d + ' d' + (hh ? ' ' + hh + ' h' : '');
  }

  // ---------------------------------------------------------------- CME hours, sessions, roll
  function globex(tSec) {
    var p = etParts(tSec);
    if (p.wd === 6) return 'weekend';
    if (p.wd === 5 && p.min >= 17 * 60) return 'weekend';
    if (p.wd === 0 && p.min < 18 * 60) return 'weekend';
    if (p.min >= 17 * 60 && p.min < 18 * 60) return 'halt';
    return 'open';
  }
  var SESS = [
    { id: 'asia', name: 'Asia', from: 18 * 60, to: 26 * 60, days: [0, 1, 2, 3, 4] },     // opens Sun-Thu 18:00 ET, ends 02:00 ET next day
    { id: 'london', name: 'London', from: 2 * 60, to: 9 * 60 + 30, days: [1, 2, 3, 4, 5] },
    { id: 'ny', name: 'New York', from: 9 * 60 + 30, to: 16 * 60, days: [1, 2, 3, 4, 5] }
  ];
  function sessions(tSec) {
    var p = etParts(tSec), out = [];
    SESS.forEach(function (s) {
      var best = null;
      for (var k = -1; k <= 8 && !best; k++) {
        var dd = new Date(Date.UTC(p.y, p.mo - 1, p.d + k)), wd = dd.getUTCDay();
        if (s.days.indexOf(wd) < 0) continue;
        var a = fromET(dd.getUTCFullYear(), dd.getUTCMonth() + 1, dd.getUTCDate(), Math.floor(s.from / 60), s.from % 60);
        var bEnd = new Date(Date.UTC(dd.getUTCFullYear(), dd.getUTCMonth(), dd.getUTCDate() + (s.to >= 1440 ? 1 : 0)));
        var b = fromET(bEnd.getUTCFullYear(), bEnd.getUTCMonth() + 1, bEnd.getUTCDate(), Math.floor((s.to % 1440) / 60), s.to % 60);
        if (tSec < b) best = { a: a, b: b };
      }
      var open = !!best && tSec >= best.a;
      var at = best ? (open ? best.b : best.a) : null;
      out.push({ id: s.id, name: s.name, from: s.from, to: s.to % 1440, open: open, at: at,
        hours: pad(s.from) + '–' + pad(s.to % 1440) + ' ET',
        text: at == null ? '' : open ? 'open · closes in ' + inText(at - tSec) : 'closed · opens ' + (at - tSec < 86400 ? 'in ' + inText(at - tSec) : dayText(at) + ' ' + hm(at)) });
    });
    return out;
  }
  function pad(m) { var h = Math.floor(m / 60), mi = m % 60; return (h < 10 ? '0' : '') + h + ':' + (mi < 10 ? '0' : '') + mi; }
  function thirdFriday(y, m) { var first = new Date(Date.UTC(y, m - 1, 1)).getUTCDay(); return 1 + ((5 - first + 7) % 7) + 14; }
  /** the NQ quarterly roll by the bot's rule: the next contract from 8 days before the 3rd-Friday expiry (Dec 2026: Thu Dec 10) */
  function roll(tSec, rootName) {
    var r = rootName || 'NQ', p = etParts(tSec), y = p.y, m = p.mo, today = Date.UTC(p.y, p.mo - 1, p.d);
    for (var i = 0; i < 6; i++) {
      if (m % 3 === 0) {
        var exp = Date.UTC(y, m - 1, thirdFriday(y, m)), rd = exp - 8 * 86400000;
        if (today < rd) {
          var ny = m === 12 ? y + 1 : y, nm = m === 12 ? 3 : m + 3;
          var days = Math.round((rd - today) / 86400000);
          var front = r + ' ' + (m < 10 ? '0' : '') + m + '-' + String(y % 100), next = r + ' ' + (nm < 10 ? '0' : '') + nm + '-' + String(ny % 100);
          var rdT = new Date(rd), exT = new Date(exp);
          var rdText = WD[rdT.getUTCDay()] + ' ' + MON[rdT.getUTCMonth()] + ' ' + rdT.getUTCDate(), exText = WD[exT.getUTCDay()] + ' ' + MON[exT.getUTCMonth()] + ' ' + exT.getUTCDate();
          return { front: front, next: next, rollDay: new Date(rd).toISOString().slice(0, 10), rollText: rdText, expiry: new Date(exp).toISOString().slice(0, 10), expText: exText, days: days,
            text: days === 0 ? 'Rolls TODAY to ' + next : days === 1 ? 'Rolls tomorrow (' + rdText + ') to ' + next : 'Rolls ' + rdText + ' (' + days + ' days) to ' + next,
            rule: 'the bot’s rule: 8 days before the 3rd-Friday expiry (' + exText + ')' };
        }
      }
      m++; if (m > 12) { m = 1; y++; }
    }
    return null;
  }

  // ---------------------------------------------------------------- formatting
  function meta(r) { for (var i = 0; i < ROOTS.length; i++) if (ROOTS[i].root === r) return ROOTS[i]; return { root: r, name: r, dec: 2, tick: 0.01, pt: 1 }; }
  function px(v, dec) { var n = num(v); if (n == null) return '-'; return n.toLocaleString('en-US', { minimumFractionDigits: dec, maximumFractionDigits: dec }); }
  function signed(v, dec) { var n = num(v); if (n == null) return ''; return (n > 0 ? '+' : n < 0 ? '−' : '±') + Math.abs(n).toLocaleString('en-US', { minimumFractionDigits: dec, maximumFractionDigits: dec }); }
  function symLabel(sym) {
    var m = /^([A-Z0-9]{1,4})\s+(\d{2})-(\d{2})$/.exec(str(sym));
    return m ? m[1] + ' ' + m[2] + '-' + m[3] + ' · ' + MON[+m[2] - 1] : str(sym) || 'contract ?';
  }
  function freshLevel(ageS) { return ageS == null ? 'none' : ageS <= LIVE_S ? 'live' : ageS <= RECENT_S ? 'recent' : 'stale'; }

  // ---------------------------------------------------------------- the instrument table
  /** input = {priv: bool, snap: PC /api/next/markets/snapshot | null, snapErr: text, daily: nq/markets_daily.json | null} */
  function rows(input, nowS) {
    input = input || {};
    var snap = isObj(input.snap) && input.snap.ok ? input.snap : null, daily = isObj(input.daily) ? input.daily : null;
    var skew = snap && num(snap.server_ms) != null && input.snapAt ? (input.snapAt - snap.server_ms) / 1000 : 0;
    var byRoot = {};
    if (snap && Array.isArray(snap.roots)) snap.roots.forEach(function (r) { if (isObj(r) && r.root) byRoot[r.root] = r; });
    var gx = globex(nowS);
    return ROOTS.map(function (m) {
      var o = { root: m.root, label: m.alias || m.root, name: m.name, session: gx === 'open' ? 'Globex open' : gx === 'halt' ? 'Daily halt 17:00–18:00 ET' : 'Weekend: closed' };
      if (input.priv) {
        var r = byRoot[m.root];
        if (!snap) { o.state = 'off'; o.px = '-'; o.fresh = 'PC not answering'; o.why = str(input.snapErr) || 'the PC link did not answer'; o.src = 'private link'; return o; }
        if (!r) { o.state = 'off'; o.px = '-'; o.fresh = 'not in the PC answer'; o.why = o.reason = 'older PC code: update the PC'; return o; }
        o.sym = symLabel(r.sym) + (r.sym_src === 'roll rule' ? ' (by the roll rule)' : '');
        if (num(r.px) == null) {
          o.state = 'off'; o.px = '-'; o.fresh = r.recorded ? 'no trade yet' : 'not connected';
          o.why = str(r.why, 220) || (r.recorded ? 'recorded, no trade today yet' : 'not recorded by the PC');
          o.reason = o.why.split(' ' + m.root + ' ').join(' these ');
          return o;
        }
        var age = num(r.age_s) != null ? r.age_s + Math.max(0, (nowS * 1000 - (input.snapAt || nowS * 1000)) / 1000) : null;
        o.state = freshLevel(age); o.px = px(r.px, m.dec); o.ageS = age;
        o.fresh = (o.state === 'live' ? 'LIVE · ' : '') + 'last trade ' + hm(r.t_ms / 1000) + ' · ' + ageText(age);
        if (num(r.chg) != null) { o.chg = signed(r.chg, m.dec); o.chgPct = signed(r.chg_pct, 2) + '%'; o.tone = r.chg > 0 ? 'up' : r.chg < 0 ? 'down' : 'flat';
          o.vs = 'vs ' + px(r.prior, m.dec) + ' (last trade before 17:00 ET ' + dayText(r.prior_t_ms / 1000) + ')'; }
        else o.vs = str(r.change_why || r.prior_why, 160) || 'no prior close on the PC';
        if (num(r.spread_ticks) != null) o.spread = r.spread_ticks + ' tick' + (r.spread_ticks === 1 ? '' : 's') + ' at the print';
        o.src = str(r.src) + ' (PC, ' + (skew ? 'clock skew ' + Math.round(skew) + ' s' : 'private link') + ')';
        return o;
      }
      // public site: daily closes only (licensing); NQ / ES from markets_daily.json, the rest need the private link
      var dk = m.root === 'NQ' ? 'nq' : m.root === 'ES' ? 'es' : null, blk = dk && daily && isObj(daily[dk]) ? daily[dk] : null, rr = blk && Array.isArray(blk.rows) ? blk.rows : [];
      if (rr.length) {
        var last = rr[rr.length - 1], prev = rr.length > 1 ? rr[rr.length - 2] : null;
        o.state = 'daily'; o.px = px(last[4], m.dec); o.fresh = 'daily close ' + last[0] + ' (complete session, delayed)';
        if (prev) { var c = last[4] - prev[4]; o.chg = signed(c, m.dec); o.chgPct = signed(c / prev[4] * 100, 2) + '%'; o.tone = c > 0 ? 'up' : c < 0 ? 'down' : 'flat'; o.vs = 'vs ' + px(prev[4], m.dec) + ' close ' + prev[0]; }
        o.src = str(daily.src && daily.src[dk]) || 'nq/markets_daily.json';
        o.sym = 'continuous (TradingView ' + m.root + '1!)';
        return o;
      }
      o.state = 'private'; o.px = '-'; o.fresh = 'private link only';
      o.why = 'Real-time ' + m.root + ' prices only over your PC link (CME licence). The PC records ' + m.root + (m.root === 'NQ' || m.root === 'ES' ? ' (tick recorder).' : ' only once the Wall Street pack is on.');
      o.reason = 'Live prices only over your PC link (CME licence); the PC records these only once the Wall Street pack is on. No free delayed source for them in the repo.';
      return o;
    });
  }

  // ---------------------------------------------------------------- volatility
  function lastTwo(blk) { var r = isObj(blk) && Array.isArray(blk.rows) ? blk.rows : []; return { last: r[r.length - 1] || null, prev: r[r.length - 2] || null }; }
  function vol(daily, snap, nowS) {
    var out = [], sv = isObj(snap) && snap.ok && isObj(snap.vol) ? snap.vol : {};
    function idx(key, name) {
      var d = lastTwo(daily && daily[key]), s = isObj(sv[key]) ? sv[key] : null;
      var date = d.last && d.last[0], v = d.last && d.last[1], prev = d.prev && d.prev[1], src = (daily && daily.src && daily.src[key]) || '';
      if (s && num(s.v) != null && (!date || String(s.date) > String(date))) { date = s.date; v = s.v; prev = s.prev; src = s.src + ' via the PC'; }
      if (num(v) == null) return { id: key, name: name, v: '-', state: 'missing', note: 'no ' + name + ' close on file' };
      var ch = num(prev) != null ? (v - prev) / prev * 100 : null;
      return { id: key, name: name, v: v.toFixed(2), num: v, chg: ch == null ? '' : signed(ch, 1) + '% on the day', tone: !ch ? 'flat' : ch > 0 ? 'up' : 'down', date: date,
        age: date ? ageText(nowS - Date.parse(date + 'T21:15:00Z') / 1000) : '', src: src, state: date && nowS - Date.parse(date + 'T21:15:00Z') / 1000 > 4 * 86400 ? 'old' : 'ok' };
    }
    var vix = idx('vix', 'VIX'), vxn = idx('vxn', 'VXN (Nasdaq vol)'), v3 = idx('vix3m', 'VIX3M');
    out.push(vix, vxn);
    if (vix.num != null && v3.num != null) {
      var ratio = vix.num / v3.num;
      out.push({ id: 'term', name: 'VIX ÷ VIX3M', v: ratio.toFixed(2), tone: ratio > 1 ? 'down' : 'up', chg: ratio > 1 ? 'inverted: near-term fear above 3-month' : 'normal (calm curve)', date: vix.date, src: 'CBOE VIX / VIX3M', state: vix.state });
    }
    var nq = isObj(daily) && isObj(daily.nq) ? daily.nq : null, sa = isObj(sv.nq_atr14) ? sv.nq_atr14 : null;
    var atr = nq && num(nq.atr14), date = nq && nq.rows && nq.rows.length ? nq.rows[nq.rows.length - 1][0] : null, src = (daily && daily.src && daily.src.nq) || '', mean = nq && num(nq.atr20_mean);
    if (sa && num(sa.v) != null && (!date || String(sa.date) > String(date))) { atr = sa.v; date = sa.date; src = sa.src + ' via the PC'; }
    if (atr != null) {
      var rt = mean ? atr / mean : null;
      out.push({ id: 'atr', name: 'NQ ATR(14), daily', v: Math.round(atr).toLocaleString('en-US') + ' pts', num: atr,
        chg: '≈ $' + Math.round(atr * 20).toLocaleString('en-US') + ' per NQ · $' + Math.round(atr * 2).toLocaleString('en-US') + ' per MNQ a day' + (rt ? ' · ' + (rt >= 1.15 ? 'wider' : rt <= 0.87 ? 'quieter' : 'about usual') + ' vs its 20-day mean' : ''),
        tone: 'flat', date: date, src: src, state: date && nowS - Date.parse(date + 'T22:00:00Z') / 1000 > 4 * 86400 ? 'old' : 'ok', age: date ? ageText(nowS - Date.parse(date + 'T22:00:00Z') / 1000) : '' });
    } else out.push({ id: 'atr', name: 'NQ ATR(14)', v: '-', state: 'missing', note: 'fewer than 15 complete daily NQ bars on file' });
    return out;
  }

  // ---------------------------------------------------------------- liquidity (private link only)
  function liquidity(snap, nowS, priv) {
    if (!priv) return { state: 'private', text: 'Spread and depth come only from your PC’s live book over the private link (CME licence).' };
    var b = isObj(snap) && snap.ok && isObj(snap.book) ? snap.book : null;
    if (!b) return { state: 'off', text: 'The PC did not answer.' };
    if (!b.ok) return { state: 'off', text: 'Not connected: ' + (str(b.why, 200) || 'no book snapshot') };
    var age = num(b.age_s);
    return { state: freshLevel(age), spread: num(b.spread_ticks) != null ? b.spread_ticks + ' tick' + (b.spread_ticks === 1 ? '' : 's') : '-',
      bid5: num(b.bid5), ask5: num(b.ask5), imb: num(b.imb5), imbText: num(b.imb5) == null ? '-' : (b.imb5 > 0 ? 'bids ' : b.imb5 < 0 ? 'asks ' : '') + signed(b.imb5 * 100, 0) + '%',
      text: 'Top-5 book ' + hm(b.t_ms / 1000) + ' · ' + ageText(age) + ' · ' + str(b.src), src: str(b.src) };
  }

  // ---------------------------------------------------------------- calendar
  function evTime(e) {
    var d = /^(\d{4})-(\d\d)-(\d\d)$/.exec(str(e.date)), t = /^(\d\d):(\d\d)$/.exec(str(e.time));
    if (!d) return null;
    return fromET(+d[1], +d[2], +d[3], t ? +t[1] : 0, t ? +t[2] : 0);
  }
  function calendar(week, econ, nowS, days) {
    var span = (days || 7) * 86400, seen = {}, list = [], med = 0, srcs = [];
    [[week, 'nq/news_week.json'], [econ, 'nq/econ_calendar.json']].forEach(function (pair) {
      var f = pair[0]; if (!isObj(f) || !Array.isArray(f.events)) return;
      srcs.push(pair[1] + (f.built ? ' (built ' + str(f.built, 24) + ')' : ''));
      f.events.forEach(function (e) {
        if (!isObj(e)) return;
        var t = evTime(e); if (t == null || t < nowS - 3600 || t > nowS + span) return;
        var imp = str(e.impact).toLowerCase();
        if (imp !== 'high') { if (imp === 'medium') med++; return; }
        var title = str(e.title, 90), key = e.date + ' ' + e.time + ' ' + title.toLowerCase().replace(/[^a-z]/g, '').slice(0, 6);
        if (seen[key]) return; seen[key] = 1;
        list.push({ t: t, title: title, when: dayText(t) + ' · ' + hm(t), in: t >= nowS ? 'in ' + inText(t - nowS) : 'just out (' + ageText(nowS - t) + ')', soon: t - nowS < 3 * 3600 && t >= nowS - 3600, src: str(e.src, 80) || pair[1] });
      });
    });
    list.sort(function (a, b) { return a.t - b.t; });
    var newest = 0;
    [week, econ].forEach(function (f) { if (isObj(f) && f.to) newest = Math.max(newest, Date.parse(f.to + 'T23:59:00Z') / 1000 || 0); });
    return { events: list, medium: med, sources: srcs, coversTo: newest, short: newest && newest < nowS + span ? 'the calendar files end ' + new Date(newest * 1000).toISOString().slice(0, 10) + ': later events are not known here' : '' };
  }

  // ---------------------------------------------------------------- data health
  /** src = [{name, t (unix s of the data), maxAge (s), why}] */
  function health(src, nowS) {
    return (Array.isArray(src) ? src : []).map(function (s) {
      var t = num(s.t);
      if (t == null) return { name: s.name, state: 'missing', text: str(s.why, 160) || 'not loaded' };
      var a = nowS - t; return { name: s.name, state: a <= (s.maxAge || 86400) ? 'ok' : 'old', text: ageText(a) + (s.note ? ' · ' + str(s.note, 100) : '') };
    });
  }
  /** publicly showable? an intraday price must be at least DELAY_S old on the public site */
  function publicOk(ageS) { return num(ageS) != null && ageS >= DELAY_S; }
  function unavailable() {
    return [
      { name: 'Market breadth (advancers / decliners, TICK, A/D line)', why: 'no free, authorized source in the repo: NYSE / Nasdaq breadth feeds are paid. Not shown.' },
      { name: 'News headlines', why: 'no free, licensed headline feed in the repo. Only the official US release calendar (BLS, Fed, Census) is used.' },
      { name: 'Options flow / dealer gamma intraday', why: 'only a daily GEX file exists (pantheon, SqueezeMetrics); no intraday source.' },
      { name: 'Cross-market pressure (NQ vs ES / bonds / dollar, live)', why: 'needs the Wall Street pack recording on the PC; the brief shows it once recorded (Market Brain).' }
    ];
  }

  var api = { DELAY_S: DELAY_S, ROOTS: ROOTS, etParts: etParts, fromET: fromET, offsetAt: offsetAt, globex: globex, sessions: sessions, roll: roll, rows: rows, vol: vol,
    liquidity: liquidity, calendar: calendar, health: health, publicOk: publicOk, unavailable: unavailable, ageText: ageText, hm: hm, symLabel: symLabel, px: px };
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else root.MKTCORE = api;
})(typeof window !== 'undefined' ? window : globalThis);
