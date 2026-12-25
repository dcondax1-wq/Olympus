/* TODAY command card core (f2-command 2026-12-03; owner: "know at a glance what matters"). Pure: build(input) -> what the card draws.
   input = { lite: the PC's status post (NQ_FEED / pc_feed lite shape), ix + hubs: nq/hubs/index.json + {id: hub json} (or null),
             M: MarketCore (nq/marketcore.js; optional: no market part without it), now: epoch s }
   Reads ONLY what the phone already loads: lite.pc.glance.bots (on / armed / wait / room / mll), lite.board.<lit|atlas> (to_target,
   status, window, src "nt" = NinjaTrader's own numbers), lite.accounts[].eval, lite.pr (payout readiness rows nm / s / ps / nx / pa / rm),
   lite.op (order problems {lane: [t, text]}), lite.rc (phone remote control), and the Market Brain hubs (dayplan range + P(taken)
   levels, news next + its move band, each with its honest out-of-sample hit rate). Never throws; nothing here trades.
   Room bar: full = the account's max loss (mll). One normal stop = 0.4 x mll (the owner-approved room_f 0.4: $800 on a 50K, $400 on
   a 25K). red = less than one stop left, amber = under half the full room, else green.
   Node: require('./todaycore.js'); browser: window.TodayCore. */
(function (root) {
  'use strict';
  var STOP_F = 0.4, AMBER_F = 0.5, STALE_S = 15 * 60, EXT_OLD_S = 45 * 60, OP_RED_S = 12 * 3600, HIDE = /^(blitz|acct_c)$/i;

  function isObj(v) { return v != null && typeof v === 'object' && !Array.isArray(v); }
  function num(v) { if (typeof v === 'number') return isFinite(v) ? v : null; if (typeof v === 'string' && /^\s*-?\d+(\.\d+)?\s*$/.test(v)) return +v; return null; }
  function arr(v) { return Array.isArray(v) ? v : []; }
  function str(v, n) { if (v == null || typeof v === 'object') return ''; var s = String(v).replace(/\s+/g, ' ').trim(); return s.length > (n || 120) ? s.slice(0, (n || 120) - 1) + '…' : s; }
  function usd(v) { var n = num(v); if (n == null) return '-'; var a = Math.round(Math.abs(n)); return (n < 0 ? '-$' : '$') + a.toLocaleString('en-US'); }
  function norm(s) { return String(s || '').toLowerCase().replace(/[^a-z0-9#]+/g, ' ').trim(); }

  // ------------------------------------------------------------------------------------------------ ET clock
  var DOW = { Sun: 0, Mon: 1, Tue: 2, Wed: 3, Thu: 4, Fri: 5, Sat: 6 }, DAYS = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
  function et(t) {
    var d = new Date(t * 1000);
    try {
      var p = {}; new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', weekday: 'short', hour: '2-digit', minute: '2-digit', hourCycle: 'h23' })
        .formatToParts(d).forEach(function (x) { p[x.type] = x.value; });
      return { dow: DOW[p.weekday], min: (+p.hour % 24) * 60 + +p.minute };
    } catch (e) { var e2 = new Date(d.getTime() - 5 * 3600000); return { dow: e2.getUTCDay(), min: e2.getUTCHours() * 60 + e2.getUTCMinutes() }; }
  }
  /** "02:00" -> "2:00 AM" */
  function ampm(hm) { var m = /^(\d{1,2}):(\d\d)$/.exec(hm || ''); if (!m) return ''; var h = +m[1] % 24; return ((h % 12) || 12) + ':' + m[2] + (h < 12 ? ' AM' : ' PM'); }
  /** seconds from now to the next <day> HH:MM ET (day optional = the next such clock time) */
  function untilEt(day, hm, now) {
    var m = /^(\d{1,2}):(\d\d)$/.exec(hm || ''); if (!m) return null;
    var p = et(now), want = +m[1] * 60 + +m[2], dw = day != null && DOW[day] != null ? DOW[day] : null;
    for (var k = 0; k < 8; k++) {
      var dd = (p.dow + k) % 7, mins = k * 1440 + want - p.min;
      if (mins <= 0) continue;
      if (dw == null || dd === dw) return mins * 60;
    }
    return null;
  }
  function whenText(day, hm, now) {
    var s = untilEt(day, hm, now), t = ampm(hm);
    if (!t) return '';
    if (s != null && s < 20 * 3600) return t;                // tonight / later today: the clock time alone
    return (day ? day + ' ' : '') + t;
  }

  /** the gate's reason in plain words: never an id fragment (MFFU..., Sim..., digit runs, a masked id) */
  function plainNar(v) {
    var s = str(v, 160).replace(/^NOT armed:\s*/i, '');
    s = s.replace(/\b(?:MFFU|APEX|TPT|TOPSTEP|LUCID)[\w.\-…]*/gi, 'the account').replace(/\bSim[\w.\-…]*/g, 'the account')
      .replace(/[^\s()]*\d{3,}[^\s()]*/g, '').replace(/[^\s()]*…[^\s()]*/g, '')
      .replace(/\(\s*[\/,·]?\s*(?:the account\s*[\/,·]?\s*)*\)/g, '').replace(/\b(the account)(\s+\1)+/g, '$1').replace(/\s+([,.;:)])/g, '$1').replace(/\s{2,}/g, ' ').trim();
    return s.length >= 4 && !/^(?:the )?account\b\W*$/i.test(s) ? str(s, 90) : 'the live gate is closed';
  }
  /** CME globex open: Sun 18:00 ET -> Fri 17:00 ET, minus the daily 17:00-18:00 break */
  function sessionOpen(now) {
    var p = et(now), m = p.min;
    if (p.dow === 6) return false;
    if (p.dow === 0) return m >= 1080;
    if (p.dow === 5 && m >= 1020) return false;
    return !(m >= 1020 && m < 1080);
  }
  var NAMES = { lit: 'Zlarior', atlas: 'ATLAS', rapid: 'Rapid EOD', rapid2: 'Rapid EOD 25K #2', rapid3: 'Rapid EOD 25K #3', b25k_2: 'Zlarior 25K #2' };
  /** day-olymp3d 2026-12-07: the owner's names per bot id from the post's own mf / k7 rows ({id, nm}; lit's account is mffu50k_eval) */
  function ownerNames(lite) {
    var o = {};
    [isObj(lite.mf) ? lite.mf.a : null, isObj(lite.k7) ? lite.k7.a : null].forEach(function (list) {
      arr(list).forEach(function (r) { if (isObj(r) && r.id && r.nm && !o[r.id]) o[r.id === 'mffu50k_eval' ? 'lit' : String(r.id)] = str(r.nm, 32); });
    });
    return o;
  }
  /** a pr row cut to {nm, lv, ln, s} (the ext post's last resort) still says its numbers in words: "floor $995 away", "$1,481 to pass" */
  function lnNum(ln, re) { var m = re.exec(str(ln, 300)); return m ? +m[1].replace(/,/g, '') : null; }
  /** the max loss of an account from its name when the post does not say: 50K = $2,000, 25K = $1,000 (MFFU's own; pc_feed.js MFFU) */
  function mllByName(n) { var m = /\b(25|50)\s*k\b/i.exec(String(n || '')); return m ? (m[1] === '50' ? 2000 : 1000) : null; }

  // ------------------------------------------------------------------------------------------------ accounts
  function roomLevel(room, mll) {
    if (room == null || mll == null || mll <= 0) return { level: 'none', frac: null };
    var f = Math.max(0, Math.min(1, room / mll));
    return { level: room < STOP_F * mll ? 'red' : room < AMBER_F * mll ? 'amber' : 'green', frac: f, stop: Math.round(STOP_F * mll) };
  }
  /** the pr row that belongs to a glance bot: the bot with the longest name that starts the row's name ("Zlarior 50K" -> Zlarior) */
  function prFor(rows, bots, own) {
    var map = {};
    bots.forEach(function (b) {   // day-olymp3d: the exact owner's name first (rapid2 / rapid3 / the 25K #2 never borrow another's row)
      var nm = own && own[b.id] ? norm(own[b.id]) : '';
      var r = nm ? rows.filter(function (x) { return norm(x.nm) === nm; })[0] : null;
      if (r) { map[b.id] = r; r.__taken = 1; }
    });
    rows.forEach(function (r) {
      if (r.__taken) return;
      var n = norm(r.nm), best = null;
      bots.forEach(function (b) { var bn = norm(b.name); if (bn && (n === bn || n.indexOf(bn + ' ') === 0) && (!best || bn.length > norm(best.name).length)) best = b; });
      if (!best && /rapid/.test(n)) best = bots.filter(function (b) { return /^rapid/.test(b.id); })[0] || null;
      if (best && !map[best.id]) map[best.id] = r;
    });
    return map;
  }
  function boardCard(lite, id) {
    var b = isObj(lite.board) ? lite.board : {};
    if (isObj(b[id])) return b[id];
    var c = arr(b.accounts).filter(function (x) { return isObj(x) && x.id === id; })[0];
    return c || null;
  }
  function acctEval(lite, id) {
    var ids = id === 'lit' ? ['mffu50k_eval', 'lit'] : [id];
    var a = arr(lite.accounts).filter(function (x) { return isObj(x) && ids.indexOf(x.id) >= 0; })[0];
    return a && isObj(a.eval) ? a.eval : null;
  }
  function agoText(s) { s = Math.max(0, s); return s < 3600 ? Math.max(1, Math.floor(s / 60)) + ' min ago' : s < 86400 ? Math.floor(s / 3600) + ' h ago' : Math.floor(s / 86400) + ' d ago'; }
  function accounts(lite, now, I0) {
    I0 = isObj(I0) ? I0 : {};
    var g = isObj(lite.pc) && isObj(lite.pc.glance) ? lite.pc.glance : null;
    var AR = isObj(lite.ar) ? lite.ar : null;   // the core post's {id: [on, armed]}: every post (~60 s), the glance rides the slower ext
    var bots = arr(g && g.bots).filter(function (b) { return isObj(b) && b.id; });
    if (!bots.length && AR) bots = Object.keys(AR).map(function (id) { return { id: id, name: NAMES[id] || id }; });
    bots = bots.filter(function (b) { return !HIDE.test(String(b.id)) && !/blitz/i.test(String(b.name || '')); });
    var own = ownerNames(lite);
    bots = bots.map(function (b) {   // a bare id for a name ("rapid2", the AR fallback) -> the owner's name
      var nm = str(b.name, 30);
      return !nm || nm === String(b.id) ? Object.assign({}, b, { name: own[b.id] || NAMES[b.id] || nm || String(b.id) }) : b;
    });
    var rows = arr(isObj(lite.pr) ? lite.pr.a : null).filter(isObj).map(function (r) { return Object.assign({}, r); });
    var prm = prFor(rows, bots, own);
    var memo = isObj(I0.memo) ? I0.memo : {};
    return bots.map(function (b) {
      var card = boardCard(lite, b.id), ev = acctEval(lite, b.id), pr = prm[b.id] || null;
      var nt = !!(card && card.src === 'nt');
      var room = nt && num(card.room) != null ? num(card.room) : pr && num(pr.rm) != null ? num(pr.rm) : num(b.room) != null ? num(b.room) : card && num(card.room) != null ? num(card.room) : ev ? num(ev.room) : null;
      if (room == null && pr) room = lnNum(pr.ln, /floor \$([\d,]+) away/);
      var mll = num(b.mll) != null ? num(b.mll) : card && num(card.mll) != null ? num(card.mll) : ev ? num(ev.mll) : null;
      var mem = isObj(memo[b.id]) ? memo[b.id] : null, asOf = null;   // the card's last known numbers (todaycard.js keeps them, with their time)
      if (room == null && mem && num(mem.room) != null && now - num(mem.t) < 3 * 86400) { room = num(mem.room); asOf = num(mem.t); }
      if (mll == null && room != null) mll = mem && num(mem.mll) != null ? num(mem.mll) : mllByName(own[b.id] || b.name);
      var funded = pr ? pr.s === 'funded' : card ? /funded/i.test(String(card.status || '') + ' ' + String(card.plan || '')) : /funded/i.test(String(b.what || ''));
      var goal = '', goalN = null, payNow = null;
      if (pr && funded) {
        payNow = num(pr.pa) != null && num(pr.pa) > 0 ? num(pr.pa) : null;
        goalN = num(pr.nx);
        goal = payNow ? usd(payNow) + ' payout ready' : goalN != null ? usd(goalN) + ' to the ' + (num(pr.pn) ? 'next' : 'first') + ' payout' : '';
      } else if (pr && !funded && num(pr.ps) != null) { goalN = num(pr.ps); goal = goalN <= 0 ? 'target reached' : usd(goalN) + ' to pass'; }
      else if (pr && !funded && /PASSED/.test(str(pr.ln, 300))) { goalN = 0; goal = 'target reached'; }
      else if (pr && !funded && lnNum(pr.ln, /\$([\d,]+) to pass/) != null) { goalN = lnNum(pr.ln, /\$([\d,]+) to pass/); goal = usd(goalN) + ' to pass'; }
      if (!goal) {
        var tt = card && num(card.to_target) != null ? num(card.to_target) : ev ? num(ev.to_target) : null;
        if (tt != null) { goalN = tt; goal = tt <= 0 ? (funded ? 'payout ready' : 'target reached') : usd(tt) + (funded ? ' to the first payout' : ' to pass'); }
      }
      if (!goal && mem && num(mem.goalN) != null && str(mem.goal, 60) && now - num(mem.t) < 3 * 86400) { goalN = num(mem.goalN); goal = str(mem.goal, 60); asOf = asOf || num(mem.t); }
      var rl = roomLevel(room, mll);
      var ar = AR && Array.isArray(AR[b.id]) ? AR[b.id] : null;
      var on = ar ? !!ar[0] : b.on === true, armed = ar ? !!ar[1] : b.armed === true;
      var state = !on ? 'off' : armed ? 'live' : 'unarmed';
      return { id: String(b.id), name: str(b.name, 30) || 'Account', funded: funded, on: on, armed: armed, state: state,
        stateText: state === 'live' ? 'LIVE' : state === 'unarmed' ? 'NOT ARMED' : 'OFF', nar: b.nar ? plainNar(b.nar) : '',
        // day-olymp3d (owner 12-07: two red-ish warnings per row looked broken): nothing in the post -> no goal and ONE calm line
        goal: goal, goalN: goalN, payNow: payNow, wait: room == null && !goal, asOf: asOf,
        room: room, mll: mll, roomText: room == null ? (goal ? 'room: waiting for the PC\'s next report' : 'Waiting for the PC\'s next report')
          : usd(room) + ' room' + (mll != null ? ' of ' + usd(mll) : '') + (asOf ? ' · last known ' + agoText(now - asOf) : ''),
        level: rl.level, frac: rl.frac, stop: rl.stop || null, nt: nt };
    });
  }

  // ------------------------------------------------------------------------------------------------ the next entry window per bot
  function parseWin(text) {   // "next entry window Fri 02:00-13:00 ET" / "entry window open till 13:00 ET"
    var s = str(text, 120), m = /(Sun|Mon|Tue|Wed|Thu|Fri|Sat)?\s*(\d{1,2}:\d\d)\s*-\s*(\d{1,2}:\d\d)/.exec(s);
    return m ? { day: m[1] || null, from: m[2], to: m[3] } : null;
  }
  function windows(lite, accts, now) {
    var out = [], b = isObj(lite.board) ? lite.board : {};
    var g = isObj(lite.pc) && isObj(lite.pc.glance) ? lite.pc.glance : null;
    var gb = {}; arr(g && g.bots).forEach(function (x) { if (isObj(x) && x.id) gb[x.id] = x; });
    function one(id, label) {
      var c = isObj(b[id]) ? b[id] : null, w = c && isObj(c.window) ? c.window : null, gl = gb[id] || {};
      var o = { id: id, label: label, open: false, state: 'closed', text: '', inS: null };
      var ot = w ? num(w.open_t) : null, ct = w ? num(w.close_t) : null;
      if (w && (w.open === true || (ot != null && ct != null && ot <= now && now < ct))) {
        var p0 = parseWin(w.text); o.open = true; o.state = 'open'; o.text = label + ' open now' + (p0 ? ' till ' + ampm(p0.to) : ct != null ? '' : ''); return o;
      }
      if (id === 'atlas') {   // the glance names the next member: "Next: MACD at Fri 02:00 ET."
        var m = /Next:\s*([A-Za-z/&+ ]{1,12}?)\s+at\s+(?:(Sun|Mon|Tue|Wed|Thu|Fri|Sat)\s+)?(\d{1,2}:\d\d)/.exec(str(gl.wait, 200));
        if (m) { o.text = label + ' ' + m[1].trim() + ' ' + whenText(m[2] || null, m[3], now); o.inS = untilEt(m[2] || null, m[3], now); return o; }
        if (/outside (?:their|its) hours/i.test(str(gl.wait, 200))) { o.text = label + ' outside its hours'; return o; }
      }
      if (w && ot != null && ot > now) {
        var p1 = et(ot), hm = ('0' + Math.floor(p1.min / 60)).slice(-2) + ':' + ('0' + p1.min % 60).slice(-2);
        o.text = label + ' from ' + whenText(DAYS[p1.dow], hm, now); o.inS = ot - now; return o;
      }
      var p = w ? parseWin(w.text) : null;
      if (p) { o.text = label + ' from ' + whenText(p.day, p.from, now); o.inS = untilEt(p.day, p.from, now); return o; }
      return { id: id, label: label, open: false, state: 'unknown', text: '', inS: null };   // D7: no window in the feed is unknown, never closed
    }
    var hasLit = accts.some(function (a) { return a.id === 'lit' || /^(b25k|rapid)/.test(a.id); }) || isObj(b.lit);
    var hasAtlas = accts.some(function (a) { return a.id === 'atlas'; }) || isObj(b.atlas);
    if (hasLit) out.push(one('lit', 'LIT'));
    if (hasAtlas) out.push(one('atlas', 'ATLAS'));
    return out;
  }
  /** which accounts trade in which window: LIT's window covers Zlarior + its copies (b25k_*, rapid*), ATLAS's its own */
  /** may this account be trading now? 'window' (a window it trades is open), 'session' (no window in the feed for one of its strategies and
      the market is open: treated as in window, D7), or '' (every window it trades is known to be closed, or the market is shut).
      Zlarior + its copies (b25k_*) trade LIT; ATLAS its own; Rapid both (LIT, and ATLAS's setups when LIT is flat). */
  function inWindow(acctId, wins, now) {
    var keys = acctId === 'atlas' ? ['atlas'] : /^rapid/.test(acctId) ? ['lit', 'atlas'] : ['lit'], unk = false, any = false;
    keys.forEach(function (k) {
      var w = wins.filter(function (x) { return x.id === k; })[0];
      if (w && w.state === 'open') any = true; else if (!w || w.state === 'unknown') unk = true;
    });
    return any ? 'window' : unk && sessionOpen(now) ? 'session' : '';
  }

  // ------------------------------------------------------------------------------------------------ the market (Market Brain hubs)
  function market(M, ix, hubs, lite, now) {
    var o = { ok: false, text: 'Market Brain hubs not in yet: the range, levels and news show when they are.', range: null, levels: [], news: null, honest: '' };
    if (!M || !M.view || !M.live) return o;
    try {
      var v = M.view(ix, hubs || {}, { now: now });
      if (!v.have) return o;
      var L = M.live(v, M.tick(lite, null), null, { now: now });
      var card = function (id) { return v.cards.filter(function (c) { return c.id === id; })[0] || null; };
      var dp = card('dayplan'), nw = card('news');
      o.ok = true; o.text = '';
      if (L.range && L.range.ok) {
        var fc = L.range.fc;
        o.range = { text: '~' + Math.round(fc.mid).toLocaleString('en-US') + ' pts' + (fc.lo != null && fc.hi != null ? ' (' + Math.round(fc.lo) + '-' + Math.round(fc.hi) + ')' : ''),
          usd: '$' + Math.round(fc.mid * 2).toLocaleString('en-US') + '/MNQ', what: L.range.what, from: L.range.from, today: !!L.range.forToday };
        if (!o.range.today) o.range.text += ' · old forecast';
      }
      o.levels = L.takes.filter(function (x) { return x.p != null && (x.status === 'open' || x.status === 'wait'); })
        .sort(function (a, b) { return b.p - a.p; }).slice(0, 2)
        .map(function (x) { return { name: x.name, price: x.priceText, p: x.p, pText: x.pText, win: x.winText }; });
      var nx = L.news && L.news.next, just = L.news && L.news.just;
      var ev = just || nx;
      if (ev) {
        o.news = { name: ev.name === 'FOMC_MIN' ? 'FOMC minutes' : ev.name, t: ev.t, just: !!just, time: ampm(ev.time), inText: just ? 'out ' + M.durText(now - ev.t) + ' ago' : 'in ' + M.durText(ev.t - now),
          band: ev.b60 ? Math.round(ev.b60.p50) + '-' + Math.round(ev.b60.p80) + ' pts in 60 min' : '', bandUsd: ev.b60 ? '$' + Math.round(ev.b60.p50 * 2) + '-$' + Math.round(ev.b60.p80 * 2) + '/MNQ' : '' };
      }
      var h = [];
      var n0 = function (n) { return Math.round(n).toLocaleString('en-US'); };   // the hubs' own scored record; a baseline only when the hub names one
      var based = function (c) { return c.raw && isObj(c.raw.score) && (c.raw.score.base != null || c.raw.score.baseline != null); };
      if (dp && dp.score.ok) h.push('Day plan right ' + Math.round(dp.score.rate * 100) + '% of ' + n0(dp.score.tries) + ' past calls' + (based(dp) && dp.score.tone === 'good' ? ' (beats its ' + Math.round(dp.score.base * 100) + '% baseline)' : based(dp) && dp.score.tone !== 'good' && dp.score.tone !== 'few' ? ' (not proven)' : ''));
      if (nw && nw.score.ok) h.push('news band held ' + Math.round(nw.score.rate * 100) + '% of ' + n0(nw.score.tries));
      o.honest = h.length ? h.join(' · ') + '. Direction is a coin flip: none shown.' : 'No scored track record yet: context only.';
      o.stale = !!(dp && dp.stale);
    } catch (e) { o.ok = false; }
    return o;
  }

  // ------------------------------------------------------------------------------------------------ the one "what to do" line
  function todo(lite, accts, wins, rep, now) {
    var acts = [];
    var mkt = sessionOpen(now);   // owner 12-06 ("those red messages off"): a quiet PC while the market is closed is no action
    if (!rep.t && mkt) acts.push({ lvl: 'red', text: 'No report from the PC yet: open PC health and check the PC is on.', href: 'pchealth.html' });
    else if (rep.stale && mkt) acts.push({ lvl: 'red', text: 'PC report is ' + rep.ageText + ' old: check the PC is on and NinjaTrader is connected.', href: 'pchealth.html' });
    var op = isObj(lite.op) ? lite.op : {};
    Object.keys(op).forEach(function (lane) {
      var r = arr(op[lane]), t = num(r[0]);
      if (t != null && now - t <= OP_RED_S && now - t >= -600) acts.push({ lvl: 'red', text: 'Order problem on ' + str(lane, 16) + ': ' + str(r[1], 90) + ' Check NinjaTrader.', href: 'pchealth.html', t: t });
    });
    accts.forEach(function (a) {
      var w = a.state === 'live' ? '' : inWindow(a.id, wins, now);
      if (w) acts.push({ lvl: 'red', text: a.name + ' is ' + (a.state === 'off' ? 'OFF' : 'NOT armed') + (w === 'window' ? ' and its window is open' : ' while the market is open') + (a.nar ? ' (' + a.nar + ')' : '') + ': arm it on the PC.', href: 'ready.html' });
    });
    var rc = isObj(lite.rc) ? lite.rc : null;
    if (rc && rc.err) acts.push({ lvl: 'amber', text: 'The PC cannot read phone commands: ' + str(rc.err, 80) + '.', href: 'pchealth.html' });
    accts.forEach(function (a) { if (a.payNow) acts.push({ lvl: 'gold', text: a.name + ' can ask for a ' + usd(a.payNow) + ' payout today.', href: 'payouts.html' }); });
    accts.forEach(function (a) { if (a.level === 'red') acts.push({ lvl: 'amber', text: a.name + ' has less than one stop (' + usd(a.stop) + ') of room left: look before its next window.', href: 'accounts.html' }); });
    var rank = { red: 0, gold: 1, amber: 2 };
    acts.sort(function (x, y) { return rank[x.lvl] - rank[y.lvl] || (y.t || 0) - (x.t || 0); });
    if (!acts.length) {
      var live = accts.filter(function (a) { return a.state === 'live'; }).length;
      return { lvl: 'ok', text: !mkt ? 'Market closed: nothing to do right now.' : live && !rep.stale ? 'Nothing to do — bots are live.' : 'Nothing to do right now.', more: 0, all: [] };
    }
    return { lvl: acts[0].lvl, text: acts[0].text, href: acts[0].href, more: acts.length - 1, all: acts };
  }

  function build(input) {
    var I = isObj(input) ? input : {}, lite = isObj(I.lite) ? I.lite : {}, now = num(I.now) || Math.floor(Date.now() / 1000);
    var t = num(lite.t), every = num(lite.every_s);
    var ageS = t == null ? null : Math.max(0, now - t);
    var limit = Math.max(STALE_S, (every || 0) + 120);
    var ageText = ageS == null ? 'no report' : ageS < 60 ? 'just now' : ageS < 3600 ? Math.floor(ageS / 60) + ' min' : ageS < 86400 ? Math.floor(ageS / 3600) + ' h ' + Math.floor((ageS % 3600) / 60) + ' min' : Math.floor(ageS / 86400) + ' days';
    var rep = { t: t, ageS: ageS, ageText: ageText, stale: ageS != null && ageS > limit };
    var xt = num(lite.ext_t), xs = xt == null ? null : Math.max(0, now - xt);       // D7: the glance / payout rows ride the slower ext post
    rep.extAgeS = xs; rep.extStale = xs != null && xs > EXT_OLD_S;
    rep.extText = xs == null ? '' : xs < 3600 ? Math.floor(xs / 60) + ' min ago' : Math.floor(xs / 3600) + ' h ago';
    var accts = accounts(lite, now, { memo: I.memo }), wins = windows(lite, accts, now);
    if (rep.extStale) accts.forEach(function (a) { a.roomText += ' · as of ' + rep.extText; a.old = true; });
    var mk = market(I.M || null, I.ix || null, I.hubs || null, lite, now);
    return { now: now, report: rep, accounts: accts, windows: wins, windowText: wins.filter(function (w) { return w.text; }).map(function (w) { return w.text; }).join(' · '), market: mk, todo: todo(lite, accts, wins, rep, now) };
  }

  var api = { plainNar: plainNar, sessionOpen: sessionOpen, inWindow: inWindow, build: build, accounts: accounts, windows: windows, market: market, todo: todo, roomLevel: roomLevel, ampm: ampm, untilEt: untilEt, STOP_F: STOP_F, AMBER_F: AMBER_F };
  if (typeof module === 'object' && module.exports) module.exports = api;
  if (root) root.TodayCore = api;
})(typeof window !== 'undefined' ? window : typeof globalThis !== 'undefined' ? globalThis : this);
