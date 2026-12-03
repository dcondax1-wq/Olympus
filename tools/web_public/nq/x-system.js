// SYSTEM, DASH v6 "OLYMPUS DECK" (lane system, 2026-12-03): the trading PC as a server rack. One glance: is the machine alive,
// what's broken, and the one fix. Read only: it draws the PC's public status post (pc_feed.js / nqfeed.js), nothing else.
// The data feeds (bars, calendar, roll, ticks, site build) live in the Data Ports section (lane ports): never here.
//   window.NQX.system.mount(el, ctx)   ctx = { feed, base, demo }   (3D via NQX.gl.view when the shared engine is on the page)
//   window.NQX.system.model(post, nowS)   pure + node-testable: every unit, its LED, its age
// Truth: every unit says how old it is; a silent PC = every LED grey "last said"; no green from a stand-in ("—" when not sent);
// BLITZ never; no part of an account id ever (public labels only). textContent only. ES5-style for Safari 16.
(function (root) {
  'use strict';
  var NQX = root.NQX = root.NQX || {};
  var MINT_S = 20 * 60, GOLD_S = 60 * 60;          // the PC pulse: mint < 20 min, gold < 60 min, red after
  var HIDE = /blitz|^acctc|^acctrb/i;
  var RANK = { red: 3, gold: 2, mint: 1, grey: 0 };
  function isObj(x) { return x !== null && typeof x === 'object' && !Array.isArray(x); }
  function arr(x) { return Array.isArray(x) ? x : []; }
  function num(v) { return v == null || v === '' || !isFinite(+v) ? null : +v; }
  function ageText(s) {
    if (s == null) return 'never';
    s = Math.max(0, Math.round(s));
    return s < 90 ? s + ' s' : s < 5400 ? Math.round(s / 60) + ' min' : s < 172800 ? (s / 3600).toFixed(1) + ' h' : Math.round(s / 86400) + ' days';
  }
  function cut(t, n) { t = String(t == null ? '' : t); return t.length <= n ? t : t.slice(0, n).replace(/\s+\S*$/, '').replace(/[\s,;:(-]+$/, '') + '…'; }
  function ago(s) { return s == null ? 'no time on it' : ageText(s) + ' ago'; }
  // privacy (lead 2026-12-03): the public page shows NO part of an account id, not even the last 4: any id or id fragment
  // becomes the word "account" (lanes and accounts are named by their public labels elsewhere); never BLITZ
  function mask(t) {
    return String(t == null ? '' : t).replace(/[\x00-\x1f\x7f]/g, ' ')
      .replace(/\b[A-Z]{3,}[A-Z0-9_-]*?(?:…|\.\.\.)?\d{3,}\b/g, 'account')
      .replace(/(?:…|\.\.\.)\d{3,}\b/g, 'account')
      .replace(/\d{6,}/g, 'account')
      .replace(/\b(ATLAS|LIT) account\b/g, '$1')
      .replace(/\bBLITZ\b/gi, 'a paper lane').replace(/\s+/g, ' ').trim();
  }
  function usd(v, sign) {
    v = num(v); if (v == null) return '';
    var a = Math.round(Math.abs(v)), s = a.toString().replace(/\B(?=(\d{3})+(?!\d))/g, ',');
    return (v < 0 && a ? '-' : sign && v > 0 && a ? '+' : '') + '$' + s;
  }
  var ETF = null;
  function etParts(t) {
    try {
      ETF = ETF || new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', hour12: false, weekday: 'short', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit' });
      var o = {}; ETF.formatToParts(new Date(t * 1000)).forEach(function (p) { o[p.type] = p.value; });
      var h = +o.hour % 24;
      return { wd: o.weekday, day: o.year + '-' + o.month + '-' + o.day, h: h, m: +o.minute, hm: (h < 10 ? '0' : '') + h + ':' + o.minute };
    } catch (e) { return null; }
  }
  function etHM(t) { var p = etParts(t); return p ? p.hm + ' ET' : ''; }
  function lvlOfAge(s, a, b) { return s == null ? 'red' : s < a ? 'mint' : s < b ? 'gold' : 'red'; }
  function worst(list) { return list.reduce(function (m, x) { return RANK[x] > RANK[m] ? x : m; }, 'grey'); }

  // ------------------------------------------------------------------------------------------------ the post's parts
  function postT(L) {
    var ts = [L.t, L.ext_t, isObj(L.reporter) ? L.reporter.t : null, isObj(L.pc) ? L.pc.t : null].map(num).filter(function (x) { return x != null; });
    return ts.length ? Math.max.apply(null, ts) : null;
  }
  function glanceOf(L) { return isObj(L.pc) && isObj(L.pc.glance) ? L.pc.glance : isObj(L.glance) ? L.glance : null; }
  function botOf(G, id) { return G ? arr(G.bots).filter(function (b) { return isObj(b) && b.id === id; })[0] || null : null; }
  var ACC_NAMES = { lit: 'Zlarior 50K', atlas: 'ATLAS 25K', rapid: 'Rapid EOD 25K', rapid2: 'Rapid EOD #2', rapid3: 'Rapid EOD #3', b25k_2: 'Zlarior 25K #2' };
  // which lane trades which account (engine/brain_glance.extra): ATLAS = atlas; a Rapid = LIT + ATLAS when LIT is flat (SHARED,
  // counted once); every other extra account trades the LIT setups. QA 2026-12-03: lanes and accounts shown apart, never double-counted.
  function lanesOfAcc(k) { return k === 'atlas' ? ['atlas'] : /^rapid/.test(k) ? ['lit', 'atlas'] : ['lit']; }
  function accounts(L) {
    var ar = isObj(L.ar) ? L.ar : {};
    return Object.keys(ar).filter(function (k) { return !HIDE.test(k) && Array.isArray(ar[k]); }).map(function (k) {
      return { id: k, name: ACC_NAMES[k] || 'Extra account', on: !!ar[k][0], armed: !!ar[k][1], lanes: lanesOfAcc(k), shared: lanesOfAcc(k).length > 1 };
    });
  }
  // the hourly auto-update: only when flat and outside 01:50-16:00 ET (pchealth wording, engine/auto_update)
  function updWindow(L, now) {
    var p = etParts(now), up = isObj(L.ck) && isObj(L.ck.up) ? L.ck.up : {};
    var pos = isObj(L.pc) && L.pc.position;
    var blk = arr(up.b).filter(Boolean).length;
    if (!p) return { lvl: 'grey', say: 'Update window: unknown' };
    var m = p.h * 60 + p.m, shut = m >= 110 && m < 960;
    var pend = up.p ? ' Waiting: ' + String(up.p).slice(0, 7) + '.' : '';
    if (blk) return { lvl: 'red', say: 'Update HELD BACK by a local file.' + pend };
    if (shut) return { lvl: up.p ? 'gold' : 'mint', say: 'Update window shut until 16:00 ET (trading hours).' + pend };
    if (pos) return { lvl: 'gold', say: 'Update window open, but waits until the trade is closed.' + pend };
    return { lvl: 'mint', say: 'Update window open: it updates itself within the hour.' + pend };
  }

  // the action cards: the ONE thing at the PC (ck.need) first, then every red / amber check of pchealth_core with its one fix
  var NEED_TITLE = { server: 'Bot server down', nt: 'NinjaTrader closed', nt_conn: 'NinjaTrader not connected', arm: 'An account is not armed',
    resume: 'Auto-resume off', update: 'Update held back', clock: 'PC clock off', keepalive: 'Keep-alive off', nt_auto: 'Connect on startup off', ka_hedge: 'Keep-alive hedge check' };
  var NEED_CHECK = { server: 'server', nt: 'nt', nt_conn: 'nt', nt_auto: 'nt', arm: 'armed', resume: 'resume', update: 'version', clock: 'clock', keepalive: 'keepalive' };
  function actions(L, now, silent) {
    var out = [], ck = isObj(L.ck) ? L.ck : {}, skip = {};
    if (isObj(ck.need) && ck.need.t) {
      var k = String(ck.need.k || ''), txt = mask(ck.need.t), i = txt.indexOf(': ');
      skip[NEED_CHECK[k] || '-'] = 1;
      out.push({ id: 'need', lvl: 'red', title: NEED_TITLE[k] || 'Needs you at the PC', say: i > 0 ? txt.slice(0, i) + '.' : txt, fix: i > 0 ? txt.slice(i + 2) : null, pin: true });
    }
    var H = root.PCHEALTH;
    if (H && H.checks) {
      var r = H.checks(L, { now: now });
      r.checks.forEach(function (c) {
        if (c.id === 'report' || skip[c.id] || (c.state !== 'red' && c.state !== 'amber')) return;
        if (c.state !== 'red' && (!c.fix || /^Nothing to do/i.test(c.fix))) return;   // an action card = something with a fix; info lives elsewhere
        out.push({ id: c.id, lvl: c.state === 'red' ? 'red' : 'gold', title: c.title, say: mask(c.say), fix: c.fix ? mask(c.fix) : null });
      });
    }
    if (silent) out.unshift({ id: 'silent', lvl: 'red', title: 'The PC is silent', say: 'No post for a while: the checks below are from its last post.', fix: 'Is the PC on and awake? On the PC: TRADE_HOME, press 1 (Status).', pin: true });
    return out.slice(0, 8);
  }


  // ------------------------------------------------------------------------------------------------ the rack units
  function unit(id, label, lvl, val, age, more, fix, fr, st) { return { id: id, label: label, lvl: lvl, val: val, age: age, more: more || '', fix: fix || null, fr: fr || MINT_S, st: st || GOLD_S }; }
  function lastEvent(L, kind) {
    var ev = isObj(L.brd) ? arr(L.brd.ev) : [];
    return ev.filter(function (e) { return Array.isArray(e) && e[1] === kind && num(e[0]) != null; }).sort(function (a, b) { return b[0] - a[0]; })[0] || null;
  }
  var PORTS_NOW = null;   // NQX.ports.health(ctx) result while model() runs (its per-port list)
  function units(L, now, postAge) {
    var ck = isObj(L.ck) ? L.ck : {}, rep = isObj(L.reporter) ? L.reporter : {}, sh = isObj(L.sh) ? L.sh : null, al = isObj(L.al) ? L.al : {};
    var pv = isObj(L.pc_verdict) ? L.pc_verdict : null, out = [];
    // 1 the bot server (+ its own verdict word)
    var srv = ck.srv != null ? !!ck.srv : rep.server != null ? !!rep.server : null;
    out.push(unit('server', 'Bot server', srv === false || (pv && pv.level === 'bad') ? 'red' : srv == null ? 'grey' : 'mint',
      srv === false ? 'DOWN' : srv ? (pv && pv.code ? mask(String(pv.code)).replace(/_/g, ' ').toLowerCase() : 'up') : '—', postAge,
      pv ? mask(pv.label || '') : '', srv === false ? 'On the PC: TRADE_HOME, press 2 (Start bot).' : null));
    // 2 NinjaTrader: Data Ports owns its port (lead 2026-12-03): one plain line here, no age / score of its own, tap -> #ports.
    //   Its state comes from NQX.ports when the section exposes it (ports.nt), else the same PC field ck.nt (one source, same words).
    var nt = Array.isArray(ck.nt) ? ck.nt : null;
    var ntV = !nt ? (rep.nt === false ? 'closed' : rep.nt ? 'running' : '—') : nt[0] === 0 ? 'closed' : nt[1] === 0 ? 'not linked' : nt[2] === 0 ? 'no auto-login' : 'linked';
    var ntU = unit('nt', 'NinjaTrader', !nt ? (rep.nt === false ? 'red' : rep.nt ? 'mint' : 'grey') : nt[0] === 0 || nt[1] === 0 ? 'red' : nt[2] === 0 ? 'gold' : 'mint', ntV, null);
    ntU.link = '#ports'; ntU.info = true; out.push(ntU);
    var PN = isObj(PORTS_NOW) ? arr(PORTS_NOW.ports).filter(function (x) { return isObj(x) && x.id === 'nt'; })[0] : null;
    if (PN) { ntU.lvl = { live: 'mint', late: 'gold', warn: 'gold', stale: 'red', down: 'red' }[PN.state] || 'grey'; ntU.val = mask(PN.label || ntV); }   // Ports' words: one source
    // 3 one unit per account: armed? (public labels; a shared Rapid once)
    var k7 = isObj(L.k7) ? arr(L.k7.a) : [];
    accounts(L).forEach(function (a) {
      var k = k7.filter(function (x) { return isObj(x) && (x.id === a.id || (a.id === 'lit' && x.id === 'mffu50k_eval')); })[0];
      var left = k ? num(k.left) : null;
      out.push(unit('acc_' + a.id, a.name, a.armed ? (k && k.lvl === 'bad' ? 'red' : k && k.lvl === 'warn' ? 'gold' : 'mint') : 'red',
        a.armed ? 'armed' : a.on ? 'NOT armed' : 'off', postAge,
        (a.shared ? 'Traded by Zlarior and ATLAS. ' : '') + (left != null ? left + ' day' + (left === 1 ? '' : 's') + ' left on the 7-day rule.' : ''),
        a.armed ? null : 'On the PC: TRADE_HOME, press 2 and type your arm phrase yourself.'));
    });
    // 4 the bot update: version, a waiting version, held back, when it may update (16:00-01:50 ET, flat only)
    var up = isObj(ck.up) ? ck.up : {}, win = updWindow(L, now), ut = num(al.ut);
    var v = up.v ? String(up.v).replace(/[^0-9a-z]/gi, '').slice(0, 7) : '';
    out.push(unit('update', 'Update', win.lvl === 'red' ? 'red' : !v ? 'grey' : up.p ? 'gold' : 'mint',
      win.lvl === 'red' ? 'HELD BACK' : up.p ? 'new build' : v ? 'up to date' : '—', ut != null ? now - ut : null,
      (v ? 'Running ' + v + (up.p ? ', next ' + String(up.p).replace(/[^0-9a-z]/gi, '').slice(0, 7) : '') + '. ' : '') + fastLine(up) + ' ' + win.say.replace(/ Waiting: \w+\./, ''),
      win.lvl === 'red' ? 'Send /update force in Telegram, or UPDATE.bat on the PC.' : null, 3 * 86400, 14 * 86400));
    // 5 disk
    var free = sh ? num(sh.free) : null, shAge = sh && num(sh.t) != null ? now - sh.t : null;
    out.push(unit('disk', 'Disk', free == null ? 'grey' : free < 8 ? 'red' : free < 15 ? 'gold' : 'mint', free == null ? '—' : free + ' GB free', shAge,
      sh && num(sh.bot) != null ? 'Bot folder ' + num(sh.bot) + ' GB.' : '', free != null && free < 15 ? 'TRADE_HOME.bat, menu 14 (clean storage).' : null, 2 * 3600, 6 * 3600));
    // 6 CPU: the PC does not send it (honest "—", never a made-up %)
    var cpu = isObj(L.sys) ? num(L.sys.cpu) : null;
    out.push(unit('cpu', 'CPU', cpu == null ? 'grey' : cpu > 90 ? 'red' : cpu > 70 ? 'gold' : 'mint', cpu == null ? '—' : Math.round(cpu) + '%', cpu == null ? null : postAge,
      cpu == null ? 'The PC does not send its CPU load yet.' : ''));
    // 7 clock drift
    var clk = Array.isArray(ck.clk) ? ck.clk : null, off = clk ? num(clk[1]) : null;
    out.push(unit('clock', 'Clock', !clk ? 'grey' : clk[0] ? 'mint' : 'red', !clk ? '—' : off == null || Math.abs(off) < 1 ? 'on time' : (off > 0 ? '+' : '') + off + ' s', postAge,
      '', clk && !clk[0] ? 'Right-click FIX_CLOCK.bat > Run as administrator.' : null));
    // 8 last restart (the board's "bot started" event)
    var bs = lastEvent(L, 'bot_started');
    out.push(unit('restart', 'Last restart', bs ? 'violet' : 'grey', bs ? etHM(bs[0]) : '—', bs ? now - bs[0] : null, bs ? 'The bot server started (info, not scored).' : 'No restart in the post.', null, 30 * 86400, 60 * 86400));
    // 9 alerts delivery: Telegram set up, the ntfy channel (last check, budget), the last answer, phone commands
    var df = isObj(L.df) ? L.df : null, rc = isObj(L.rc) ? L.rc : null;
    var p = df && Array.isArray(df.p) ? df.p : null, pAge = p && num(p[0]) != null ? now - p[0] : null;
    var used = df && Array.isArray(df.nu) ? num(df.nu[0]) : null;
    var aL = al.tg === false || (p && !p[1]) || (used != null && used >= 200) ? 'gold' : al.tg || p ? 'mint' : 'grey';
    if (used != null && used >= 245) aL = 'red';
    out.push(unit('alerts', 'Alerts', aL,
      (al.tg === true ? 'Telegram on' : al.tg === false ? 'Telegram off' : 'Telegram —') + (used != null ? ' · ntfy ' + used + '/250' : ''), pAge != null ? pAge : df && num(df.s) != null ? now - df.s : null,
      (p ? 'Last data check ' + ago(pAge) + (p[1] ? '.' : ' FAILED.') + ' ' : '') + (df && num(df.s) != null ? 'Last answer sent ' + ago(now - df.s) + '. ' : '') +
        (rc ? 'Phone commands ' + (rc.on ? 'on' : 'off') + (rc.last ? ', last: ' + mask(String(rc.last).replace(/^remote:\s*/i, '').replace(/^last\s+(cmd\s+)?/i, '')) : '') + '.' : ''),
      al.tg === false ? 'TRADE_HOME, press 5 (Phone alerts).' : null));
    return out;
  }

  // the update lanes (lead 2026-12-03): screen-only updates apply every 15 min, even in trading hours; bot code midday only with
  // the PC's fast_update flag, else 16:00-01:50 ET when flat. Until the PC reports the flag (ck.up.fu / fast_update) it shows OFF.
  function fastLine(up) {
    var f = up.fu != null ? up.fu : up.fast_update, on = f === true || f === 1;
    return 'Screen updates: every 15 min · Bot code: ' + (on ? 'midday ON (fast update)' : 'after 16:00 (midday OFF)') + '.';
  }

  // how often each blade is checked (real: the PC posts every ~15 min, self-heal + the alert channel hourly, an update when it lands)
  var CADENCE = { server: 'every 15 min', nt: 'every 15 min', accounts: 'every 15 min', feeds: 'per feed', alerts: 'hourly', update: 'when it installs', disk: 'hourly', clock: 'every 15 min' };

  /** the whole System section in plain numbers */
  function model(post, now, ports) {
    now = num(now) != null ? +now : Date.now() / 1000;
    var L = isObj(post) ? post : null;
    if (!L) {   // critic v7 r1: no post still draws the rack, dark: every blade '—', LEDs off, a red NO SIGNAL scan (never a black void)
      var OFF = [['server', 'Bot server'], ['nt', 'NinjaTrader'], ['accounts', 'Accounts'], ['alerts', 'Alerts'], ['update', 'Update'], ['disk', 'Disk'], ['clock', 'Clock']];
      return { none: true, pulse: { lvl: 'red', age: null, frac: 1 }, score: null, actions: [], updated: null, tele: [],
        units: OFF.map(function (x) { var u = unit(x[0], x[1], 'grey', '—', null); u.code = CADENCE[x[0]] || ''; u.offline = true; return u; }) };
    }
    var t = postT(L), age = t != null ? now - t : null, lvl = lvlOfAge(age, MINT_S, GOLD_S), silent = lvl === 'red';
    PORTS_NOW = ports || null;
    var us = units(L, now, age);
    PORTS_NOW = null;
    if (isObj(ports) && num(ports.total) != null && num(ports.live) != null) {   // the data feeds: ONE line from NQX.ports.health (the same numbers as the section), tap -> #ports
      var w = isObj(ports.worst) ? ports.worst : null, fu = unit('feeds', 'Data feeds', ports.live === ports.total ? 'mint' : w && /down|stale/i.test(w.state) ? 'red' : 'gold',
        ports.live + '/' + ports.total + ' live', null);
      fu.link = '#ports'; fu.info = true; us.push(fu);
    }
    // v7 blades: the accounts fold into ONE blade (n/N armed; the list behind the tap); CPU + last restart go to the telemetry strip
    var accs = us.filter(function (u) { return /^acc_/.test(u.id); }), tele = [];
    if (accs.length) {
      var arm = accs.filter(function (u) { return u.val === 'armed'; }).length, bad = accs.filter(function (u) { return u.val !== 'armed'; });
      var ab = unit('accounts', 'Accounts', worst(accs.map(function (u) { return u.lvl; })), arm + '/' + accs.length + ' armed', accs[0].age,
        accs.map(function (u) { return u.label + ': ' + u.val + (u.more ? ' (' + u.more.replace(/\.$/, '') + ')' : ''); }).join(' · '), bad.length ? bad[0].fix : null);
      ab.accs = accs.map(function (u) { return { label: u.label, val: u.val, lvl: u.lvl }; });
      us.splice(us.indexOf(accs[0]), accs.length, ab);
    }
    ['cpu', 'restart'].forEach(function (id) {
      var u = us.filter(function (x) { return x.id === id; })[0];
      if (u) { us.splice(us.indexOf(u), 1); tele.push({ k: id === 'cpu' ? 'CPU' : 'RESTART', v: u.val, age: u.age }); }
    });
    var ORDER = ['server', 'nt', 'accounts', 'feeds', 'alerts', 'update', 'disk', 'clock'];
    us.sort(function (a, b) { return ORDER.indexOf(a.id) - ORDER.indexOf(b.id); });
    us.forEach(function (u) { u.code = CADENCE[u.id] || ''; });   // critic v8 r2: plain words (how often it is checked), never a field name
    if (silent) us.forEach(function (u) { if (u.lvl !== 'red') u.lvl = 'grey'; u.was = true; });   // a silent PC: no green, each unit says what it LAST said
    var known = us.filter(function (u) { return u.lvl !== 'grey' && u.lvl !== 'violet' && !u.info; }), ok = known.filter(function (u) { return u.lvl === 'mint'; });
    var upd = us.filter(function (u) { return u.id === 'update'; })[0];
    var ck = isObj(L.ck) ? L.ck : {}, v = isObj(ck.up) && ck.up.v ? String(ck.up.v).replace(/[^0-9a-z]/gi, '').slice(0, 7) : '';
    return {
      none: false, silent: silent,
      pulse: { lvl: lvl, age: age, frac: age == null ? 1 : Math.min(1, age / GOLD_S) },
      units: us,
      score: silent ? null : { ok: ok.length, of: known.length, lvl: worst(known.map(function (u) { return u.lvl; })) },
      updated: { v: v, age: upd ? upd.age : null },
      tele: tele,
      actions: actions(L, now, silent)
    };
  }

  // ================================================================================================ DOM
  var SVGNS = 'http://www.w3.org/2000/svg';
  function el(tag, cls, txt) { var e = document.createElement(tag); if (cls) e.className = cls; if (txt != null) e.textContent = String(txt); return e; }
  function sv(tag, at) { var e = document.createElementNS(SVGNS, tag); for (var k in at) e.setAttribute(k, at[k]); return e; }
  var AGE_CLS = { mint: 'fresh', gold: 'stale', red: 'old', grey: 'none', violet: 'fresh' };
  var SAMPLE = false, LOADING = false;   // LOADING = the first paint before any post: the dark rack at its final size (motion: CLS), no verdict yet
  function short(s) { s = Math.max(0, Math.round(s)); return s < 90 ? s + 's' : s < 5400 ? Math.round(s / 60) + 'm' : s < 172800 ? Math.round(s / 3600) + 'h' : Math.round(s / 86400) + 'd'; }
  function D() { return root.NQX && root.NQX.design; }
  function ageTag(s, lvl, compact, fr, stl) {   // v6: design's ONE age chip (LIVE / "7 min" / red STALE 14:02 / DEMO), our own as the fallback
    var X = D();
    if (X && X.age) return X.age(s == null ? null : Date.now() - s * 1000, { fresh: fr || MINT_S, stale: stl || GOLD_S, demo: SAMPLE }).el;
    if (SAMPLE) return el('span', 'x-age x-age--demo xs-age xs-demo', compact ? (s == null ? 'DEMO' : short(s)) : 'DEMO' + (s == null ? '' : ' · ' + ageText(s)));
    if (compact) return el('span', 'x-age x-age--' + (s == null ? 'none' : AGE_CLS[lvl || 'mint'] || 'none') + ' xs-age', s == null ? '—' : short(s));
    return el('span', 'x-age x-age--' + (s == null ? 'none' : AGE_CLS[lvl || 'mint'] || 'none') + ' xs-age', s == null ? '—' : ageText(s));
  }
  var LVL_WORD = { mint: 'OK', gold: 'watch', red: 'needs you', grey: 'not sent', violet: 'info' };

  // v7 "OLYMPUS 3000": holo panels (HUD corner brackets, an edge light sweep, mono micro-labels); a scan line only when a NEW post lands
  // design v7 owns the holo panel (NQX.design.holo: edge light, HUD brackets, scan line); ours is the fallback. Micro-labels name
  // REAL meta only (design rule): the source fields, never a made-up code.
  function holo(cls, micro, z, live) {
    var p = el('section', 'x-card xs-holo ' + cls), X = D();
    if (X && X.holo) { X.holo(p, { z: z || 2, live: !!live }); if (micro) p.appendChild(el('span', 'x-micro xs-micro', micro)); return p; }
    ['tl', 'tr', 'bl', 'br'].forEach(function (k) { p.appendChild(el('i', 'xs-br ' + k)); });
    if (micro) p.appendChild(el('div', 'xs-micro', micro));
    return p;
  }
  // the node head: the PC's pulse ring + the machine health score + the build chip
  function drawHead(m) {
    var P = m.pulse, box = holo('xs-head ' + P.lvl + (m.none ? ' none' : ''), 'From the PC report', 3, !m.none && !m.silent);
    var row = el('div', 'xs-hrow');
    var ring = el('div', 'xs-ring'), s = sv('svg', { viewBox: '0 0 120 120', 'aria-hidden': 'true' }), C = 2 * Math.PI * 52;
    s.appendChild(sv('circle', { cx: 60, cy: 60, r: 52, 'class': 'xs-rt' }));
    for (var k = 0; k < 60; k++) {   // the tick ring: a HUD dial (decor, no data)
      var a = k / 60 * 2 * Math.PI, r1 = k % 5 ? 57 : 55;
      s.appendChild(sv('line', { x1: (60 + r1 * Math.cos(a)).toFixed(1), y1: (60 + r1 * Math.sin(a)).toFixed(1), x2: (60 + 59 * Math.cos(a)).toFixed(1), y2: (60 + 59 * Math.sin(a)).toFixed(1), 'class': 'xs-tk' }));
    }
    s.appendChild(sv('circle', { cx: 60, cy: 60, r: 52, 'class': 'xs-ra', 'stroke-dasharray': (C * (1 - P.frac)).toFixed(1) + ' ' + C.toFixed(1), transform: 'rotate(-90 60 60)' }));
    ring.appendChild(s); ring.appendChild(el('span', 'xs-pulse')); ring.appendChild(el('span', 'xs-pulse b'));
    var mid = el('div', 'xs-rmid'); mid.appendChild(el('b', 'x-num' + (m.none ? ' xs-nodash' : ''), P.age == null ? '—' : ageText(P.age))); mid.appendChild(el('small', null, m.none ? 'waiting' : m.silent ? 'silent' : 'PC seen'));
    ring.appendChild(mid); row.appendChild(ring);
    var r = el('div', 'xs-score');
    r.appendChild(el('small', 'xs-k', 'MACHINE HEALTH'));
    var big = el('div', 'xs-big x-num');
    if (m.score) { var sb = el('b', m.score.lvl, String(m.score.ok)); sb.setAttribute('data-dec', String(m.score.ok)); big.appendChild(sb); big.appendChild(el('span', null, '/' + m.score.of)); big.appendChild(el('em', null, ' OK')); }
    else big.appendChild(el('b', 'grey xs-dash', '—'));
    r.appendChild(big);
    if (m.none) {   // critic v7 r1: ONE mark: the glowing "—" in the ring + the chip; no big empty score
      r.textContent = ''; r.appendChild(el('small', 'xs-k', 'MACHINE HEALTH')); r.appendChild(el('span', 'x-age xs-none', LOADING ? 'loading…' : 'no post'));
      row.appendChild(r); box.appendChild(row); return box;
    }
    if (m.updated && m.updated.v) { var u = el('div', 'xs-upd'); u.appendChild(el('code', null, 'Build ' + m.updated.v + (m.updated.age != null ? ' · ' + ageText(m.updated.age) : ''))); r.appendChild(u); }
    r.appendChild(ageTag(P.age, P.lvl, false, MINT_S, GOLD_S));
    row.appendChild(r); box.appendChild(row);
    return box;
  }

  // the rack: blades with 3 status LEDs, a mono code, the value and its age; the heartbeat runs down the spine; a red blade shows
  // its one-line fix right there; tap = the detail. Owned-elsewhere blades (NinjaTrader, feeds) are links to #ports.
  function drawRack(m) {
    var rack = holo('xs-rack' + (m.none && !LOADING ? ' offline' : ''), m.none ? (LOADING ? 'From the PC report · connecting' : 'NO SIGNAL · waiting for the PC') : 'From the PC report', 2), body = el('div', 'xs-chassis');
    if (m.none) body.appendChild(el('i', 'xs-nosig' + (LOADING ? ' idle' : '')));   // same box either way: the scan only runs once we KNOW there is no post
    rack.setAttribute('aria-label', 'The trading PC, blade by blade');
    var spine = el('div', 'xs-spine ' + m.pulse.lvl); spine.setAttribute('aria-hidden', 'true'); spine.appendChild(el('i', 'xs-beam')); body.appendChild(spine);
    m.units.forEach(function (u, i) {
      var leds = el('span', 'xs-leds' + (u.lvl === 'red' ? ' blink' : '')); leds.appendChild(el('i')); leds.appendChild(el('i')); leds.appendChild(el('i'));
      var name = el('span', 'xs-ul'); name.appendChild(el('small', 'xs-code', u.code || '')); name.appendChild(document.createTextNode(u.label));
      var val = el('span', 'xs-uv', (u.was ? 'was: ' : '') + u.val);
      if (u.offline) {   // no post: a dark blade, nothing to open
        var od = el('div', 'xs-u grey xs-off'); od.style.setProperty('--i', i); od.setAttribute('data-id', u.id);
        var row0 = el('div', 'xs-row0'); row0.appendChild(leds); row0.appendChild(name); row0.appendChild(val); od.appendChild(row0);
        body.appendChild(od); return;
      }
      if (u.link) {
        var a = el('a', 'xs-u xs-link ' + u.lvl); a.href = u.link; a.style.setProperty('--i', i); a.setAttribute('data-id', u.id);
        a.appendChild(leds); a.appendChild(name); a.appendChild(val); a.appendChild(el('span', 'xs-go', '›'));
        body.appendChild(a); return;
      }
      var d = el('details', 'xs-u ' + u.lvl); d.style.setProperty('--i', i); d.setAttribute('data-id', u.id);
      var su = el('summary'); su.appendChild(leds); su.appendChild(name); su.appendChild(val); su.appendChild(ageTag(u.age, u.lvl, true, u.fr, u.st));
      d.appendChild(su);
      if (u.lvl === 'red' && u.fix && !u.was) d.appendChild(el('p', 'xs-fixline', u.fix));   // a fault glows red WITH its one-line fix, no tap needed
      var more = el('div', 'xs-more');
      var stl = el('div', 'xs-stl'); stl.appendChild(el('span', 'xs-st ' + u.lvl, u.was ? 'last post' : LVL_WORD[u.lvl])); stl.appendChild(el('span', null, u.age == null ? 'no time on it' : ago(u.age))); more.appendChild(stl);
      var X = D();
      if (u.accs) {
        var ul = el('div', 'xs-accs');
        u.accs.forEach(function (a2) {
          var r2 = el('div', 'xs-acc'); r2.appendChild(el('span', null, a2.label));
          if (X && X.pill) r2.appendChild(X.pill(a2.val === 'armed' ? 'go' : a2.val === 'off' ? 'off' : 'halt', a2.val, { sm: true })); else r2.appendChild(el('b', 'xs-st ' + a2.lvl, a2.val));
          ul.appendChild(r2);
        });
        more.appendChild(ul);
      } else if (u.more) more.appendChild(el('p', null, u.more));
      if (u.fix && u.lvl !== 'red') { var f = el('p', 'xs-fix'); f.appendChild(el('b', null, 'Fix ')); f.appendChild(document.createTextNode(u.fix)); more.appendChild(f); }
      d.appendChild(more);
      body.appendChild(d);
    });
    rack.appendChild(body);
    if (m.tele && m.tele.length || (m.updated && m.updated.v)) {   // the HUD telemetry strip: small facts that are not blades
      var tl = el('div', 'xs-tele');
      (m.tele || []).forEach(function (x) { var c = el('span'); c.appendChild(el('small', null, x.k)); c.appendChild(el('b', null, x.v + (x.age != null ? ' · ' + short(x.age) : ''))); tl.appendChild(c); });
      rack.appendChild(tl);
    }
    return rack;
  }

  // the 2D rack picture (poster): a tilted CSS rack whose LEDs are the units' REAL states; the 3D view replaces it in place
  function drawPoster(m) {
    var po = el('div', 'xs-poster'), box = el('div', 'xs-mini');
    po.setAttribute('aria-hidden', 'true');
    m.units.forEach(function (u) {
      var sl = el('div', 'xs-slab ' + u.lvl); sl.appendChild(el('i')); sl.appendChild(el('i')); sl.appendChild(el('i')); sl.appendChild(el('b')); box.appendChild(sl);
    });
    po.appendChild(box);
    return po;
  }

  function drawNeeds(m) {
    var s = holo('xs-needs', 'From the PC report', 1), h = el('div', 'x-card__head');
    var X = D(), tt = el('h3', 'x-card__title', 'Needs you');
    if (X && X.icon) tt.insertBefore(X.icon('alert'), tt.firstChild);
    h.appendChild(tt); h.appendChild(el('span', 'xs-n x-num', String(m.actions.length)));
    s.appendChild(h);
    if (!m.actions.length) { s.appendChild(el('p', 'xs-ok', 'Nothing. All quiet.')); return s; }
    m.actions.forEach(function (a) {
      var d = el('details', 'xs-need ' + a.lvl), su = el('summary');
      su.appendChild(el('i', 'xs-led')); su.appendChild(el('span', null, a.title)); d.appendChild(su);
      if (a.lvl === 'red' && a.fix) d.appendChild(el('p', 'xs-fixline', a.fix));
      var more = el('div', 'xs-more');
      more.appendChild(el('p', null, cut(a.say, 120)));
      if (a.fix && a.lvl !== 'red') { var f = el('p', 'xs-fix'); f.appendChild(el('b', null, 'Fix ')); f.appendChild(document.createTextNode(a.fix)); more.appendChild(f); }
      d.appendChild(more); s.appendChild(d);
    });
    return s;
  }

  // ------------------------------------------------------------------------------------------------ 3D: the rack in the shared engine
  // NQX.gl.view(el, setup) (lane gl): ONE WebGL context for the page; we never make our own. setup gets {scene, camera, THREE, el, quality}.
  var HEX = { mint: 0x77db89, gold: 0xf1c14b, red: 0xff5a6e, grey: 0x4a4458, violet: 0x9d59ee };
  function hx(c, d) { var m = /^#?([0-9a-f]{6})$/i.exec(String(c || '')); return m ? parseInt(m[1], 16) : typeof c === 'number' ? c : d; }
  function rackScene(getUnits, onDrawn, getPulse) {   // onDrawn: called once, on the first real frame (critic r2: no reserved gap until 3D draws)
    return function (o) {
      if (o.C) { HEX.mint = hx(o.C.mint, HEX.mint); HEX.gold = hx(o.C.gold, HEX.gold); HEX.red = hx(o.C.red, HEX.red); HEX.violet = hx(o.C.violet, HEX.violet); }
      var T = o.THREE, scene = o.scene, cam = o.camera, n = Math.max(1, getUnits().length), H = 0.26, top = n * H / 2;
      var grp = new T.Group(), leds = [], glows = [], made = [];
      function keep(x) { made.push(x); return x; }
      var bodyM = keep(new T.MeshBasicMaterial({ color: 0x0d0a14 })), unitM = keep(new T.MeshBasicMaterial({ color: 0x16131e }));
      var edgeM = keep(new T.LineBasicMaterial({ color: 0x9d59ee, transparent: true, opacity: 0.85 })), edge2 = keep(new T.LineBasicMaterial({ color: 0x4d2e76 }));
      var shell = keep(new T.BoxGeometry(2.4, n * H + 0.3, 1.3));
      grp.add(new T.Mesh(shell, bodyM)); grp.add(new T.LineSegments(keep(new T.EdgesGeometry(shell)), edgeM));
      var uG = keep(new T.BoxGeometry(2.2, H * 0.82, 0.08)), uE = keep(new T.EdgesGeometry(uG)), ledG = keep(new T.SphereGeometry(0.055, 12, 8));
      var cv = document.createElement('canvas'); cv.width = cv.height = 64;
      var g2 = cv.getContext('2d'), rg = g2.createRadialGradient(32, 32, 0, 32, 32, 32);
      rg.addColorStop(0, 'rgba(255,255,255,1)'); rg.addColorStop(0.3, 'rgba(255,255,255,.35)'); rg.addColorStop(1, 'rgba(255,255,255,0)');
      g2.fillStyle = rg; g2.fillRect(0, 0, 64, 64);
      var glowT = keep(new T.CanvasTexture(cv));
      for (var i = 0; i < n; i++) {
        var y = top - H / 2 - i * H, slab = new T.Mesh(uG, unitM); slab.position.set(0, y, 0.66); grp.add(slab);
        var se = new T.LineSegments(uE, edge2); se.position.copy(slab.position); grp.add(se);
        for (var j = 0; j < 3; j++) {
          var lm = keep(new T.MeshBasicMaterial({ color: HEX.grey })), led = new T.Mesh(ledG, lm);
          led.position.set(-0.95 + j * 0.13, y, 0.72); grp.add(led); leds.push({ m: lm, i: i, j: j });
          var sm = keep(new T.SpriteMaterial({ map: glowT, color: HEX.grey, transparent: true, blending: T.AdditiveBlending, depthWrite: false })), sp = new T.Sprite(sm);
          sp.scale.set(0.42, 0.42, 1); sp.position.copy(led.position); grp.add(sp); glows.push({ m: sm, i: i, j: j });
        }
        for (var k = 0; k < 8; k++) {   // the drive-bay stripes: a little machine texture
          var b = new T.Mesh(keep(new T.BoxGeometry(0.1, H * 0.5, 0.02)), unitM); b.position.set(0.1 + k * 0.13, y, 0.71); grp.add(b);
        }
      }
      // v7: the heartbeat runs down the rack's front edge (colour = the PC pulse; none when silent) + a slow rise of violet motes
      var beatM = keep(new T.SpriteMaterial({ map: glowT, color: HEX.mint, transparent: true, blending: T.AdditiveBlending, depthWrite: false })), beat = new T.Sprite(beatM);
      beat.scale.set(0.3, 0.3, 1); grp.add(beat);   // the same size as Core's path pulses (one family)
      var rail = new T.Mesh(keep(new T.BoxGeometry(0.03, n * H + 0.2, 0.03)), keep(new T.MeshBasicMaterial({ color: 0x9d59ee, transparent: true, opacity: 0.7 })));
      rail.position.set(-1.21, 0, 0.66); grp.add(rail);
      var NP = o.quality === 'low' ? 40 : 90, pos = new Float32Array(NP * 3), seed = [];
      for (var q = 0; q < NP; q++) { seed.push(Math.random()); pos[q * 3] = (Math.random() - 0.5) * 3.6; pos[q * 3 + 1] = (Math.random() - 0.5) * (n * H + 1.2); pos[q * 3 + 2] = (Math.random() - 0.5) * 2.4; }
      var pg = keep(new T.BufferGeometry()); pg.setAttribute('position', new T.BufferAttribute(pos, 3));
      var motes = new T.Points(pg, keep(new T.PointsMaterial({ color: 0x9d59ee, size: 0.035, transparent: true, opacity: 0.75, blending: T.AdditiveBlending, depthWrite: false })));
      grp.add(motes);
      var span = n * H + 1.2, enc = null, cable = null, H7 = o.h || {};
      // gl v7: a holographic enclosure around the rack + a fiber uplink whose light pulses run at the PC's REAL post rhythm
      if (H7.holoMesh) { enc = H7.holoMesh(keep(new T.BoxGeometry(2.75, n * H + 0.7, 1.7)), { color: 'violet', opacity: 0.32, lines: 22 }); grp.add(enc); }
      if (H7.fiber) {
        cable = H7.fiber([[0.7, top + 0.15, -0.2], [1.1, top + 0.7, -0.5], [1.9, top + 1.3, -0.9], [3.2, top + 1.8, -1.4]], { radius: 0.03, color: 'violetMid', pulseColor: 'mint', speed: 0.3 });
        if (cable.setPulses) cable.setPulses([0, 0.34, 0.67]);
        grp.add(cable);
      }
      scene.add(grp);
      var fov = (cam.fov || 32) * Math.PI / 180, fit = 1;
      function frame(asp) {   // the whole rack in view whatever the box's shape
        var hh = n * H / 2 + 0.45, ww = 1.6, d = Math.max(hh / Math.tan(fov / 2), ww / (Math.tan(fov / 2) * Math.max(0.3, asp))) * 1.28;
        cam.position.set(d * 0.32, d * 0.12, d); cam.lookAt(0, 0, 0); fit = d;
      }
      frame(cam.aspect || 1.6);
      var on = o.quality !== 'low';
      return {
        update: function (dt, t) {
          if (onDrawn) { var f = onDrawn; onDrawn = null; f(); }
          var us = getUnits();
          grp.rotation.y = -0.22 + (on ? Math.sin(t * 0.25) * 0.1 : 0);
          var pl = getPulse ? getPulse() : 'mint', ph = (t % 2.4) / 2.4;
          beat.visible = pl === 'mint' || pl === 'gold'; beatM.color.setHex(HEX[pl] || HEX.mint);
          if (cable && cable.setSpeed) {   // uplink pulses: fresh post = brisk mint, late = slow gold, silent = still
            var cs = pl === 'mint' ? 0.32 : pl === 'gold' ? 0.1 : 0;
            if (cable.__s !== cs) { cable.__s = cs; cable.setSpeed(cs); if (cable.setColor) cable.setColor('violetMid', pl === 'gold' ? 'gold' : pl === 'mint' ? 'mint' : 'violetMid'); }
          }
          beat.position.set(-1.21, top + 0.1 - ph * (n * H + 0.2), 0.68); beatM.opacity = 0.9 * Math.sin(ph * Math.PI);
          if (on) { for (var q2 = 0; q2 < NP; q2++) { var y = pos[q2 * 3 + 1] + dt * (0.12 + seed[q2] * 0.2); pos[q2 * 3 + 1] = y > span / 2 ? -span / 2 : y; } pg.attributes.position.needsUpdate = true; }
          leds.forEach(function (L, idx) {
            var u = us[L.i] || { lvl: 'grey' }, c = HEX[u.lvl] || HEX.grey, lit = L.j === 0 || (u.lvl === 'mint' && L.j === 1 && ((t * 2 + L.i) % 3) < 1.6);
            var blink = u.lvl === 'red' && L.j === 0 ? (Math.sin(t * 7) > 0 ? 1 : 0.15) : 1;
            L.m.color.setHex(lit ? c : 0x1a1622); glows[idx].m.color.setHex(c); glows[idx].m.opacity = lit ? 0.9 * blink : 0;
          });
        },
        resize: function (w, h) { cam.aspect = w / Math.max(1, h); cam.updateProjectionMatrix(); frame(cam.aspect); },
        dispose: function () { scene.remove(grp); made.forEach(function (x) { if (x.dispose) x.dispose(); }); }
      };
    };
  }

  function loadScript(src) { return new Promise(function (res) { var s = document.createElement('script'); s.src = src; s.onload = res; s.onerror = res; document.head.appendChild(s); }); }
  function getJSON(url) { return fetch(url, { cache: 'no-store' }).then(function (r) { return r.ok ? r.json() : null; }).catch(function () { return null; }); }
  function shiftTimes(o, d) {
    if (Array.isArray(o)) return o.map(function (x) { return shiftTimes(x, d); });
    if (isObj(o)) { var r = {}; for (var k in o) r[k] = shiftTimes(o[k], d); return r; }
    return typeof o === 'number' && o > 1.7e9 && o < 2.2e9 ? o + d : o;
  }

  function mount(host, ctx) {
    ctx = ctx || {};
    var base = String(ctx.base || '').replace(/\/?$/, '/');
    var st = { post: null, sample: false, timer: 0, m: null };
    var stage = el('div', 'xs-stage'), vis = el('div', 'xs-vis'), glHost = el('div', 'xs-gl'), view = null;
    vis.appendChild(glHost);   // motion (CLS): ONE fixed picture box; the CSS rack poster sits under the 3D view and fades out when it draws
    glHost.setAttribute('aria-hidden', 'true');
    host.textContent = '';
    st.loading = true;   // motion: no skeleton -> rack jump; the first paint IS the rack (dark, 'loading…'), at its final height
    function pickPost(f) { return isObj(f) ? (isObj(f.lite) ? f.lite : f.ck || f.t || f.ar ? f : null) : null; }
    function want3d() {
      var G = root.NQX && root.NQX.gl;
      if (view || !G || !G.view) return;
      try {
        // gl-on = the view is live but has not drawn yet: its box sits UNDER the rack top (no gap, invisible) so the engine can size it;
        // has-gl = it drew a frame: the rack scene shows above the units. Poster (3D off) = our CSS-3D rack, neither class.
        view = G.view(glHost, rackScene(function () { return st.m ? st.m.units : []; }, function () { stage.classList.add('has-gl'); }, function () { return st.m ? (st.m.silent ? 'red' : st.m.pulse.lvl) : 'grey'; }), {
          poster: function () { stage.classList.remove('has-gl', 'gl-on'); return function () { stage.classList.add('gl-on'); }; },
          fx: { bloom: 0.9, threshold: 0.55 },   // gl v7 post-FX: the LEDs bloom
          host: stage   // gl: the card the view sits in (it lets the card's glass through)
        });
        glHost.addEventListener('nqx-gl-drawn', function () { stage.classList.add('has-gl'); });   // the engine's own first-frame signal too
        stage.classList.add('gl-on');
        if (G.ready && G.ready.then) G.ready.then(function (r) { if (r && r.quality === 'off') stage.classList.remove('has-gl', 'gl-on'); });
      } catch (e) { view = null; }
    }
    // the 3D switch (gl asked for it): Auto / High / Low / Off, NQX.gl.setQuality persists the owner's choice on this phone
    function qualityBar() {
      var G = root.NQX && root.NQX.gl;
      if (!G || !G.setQuality) return null;
      var stt0 = G.stats ? G.stats() : null;   // gl: G.choice = the saved choice ('auto' = none); stats().forced = what forces it now (?gl= or saved)
      var cur = stt0 && stt0.forced ? stt0.forced : G.choice || null;
      if (!cur) { try { cur = localStorage.getItem('nqgl.q'); } catch (e) { cur = null; } }
      var bar = el('div', 'xs-q'), lab = el('span', 'xs-qk', '3D');
      bar.setAttribute('role', 'group'); bar.setAttribute('aria-label', '3D quality'); bar.appendChild(lab);
      [['auto', 'Auto'], ['high', 'High'], ['low', 'Low'], ['off', 'Off']].forEach(function (q) {
        var b = el('button', 'xs-qb', q[1]); b.type = 'button'; b.setAttribute('aria-pressed', String((cur || 'auto') === q[0]));
        b.addEventListener('click', function () {
          if (q[0] === 'auto') { if (G.clearQuality) G.clearQuality(); } else G.setQuality(q[0], true);
          Array.prototype.forEach.call(bar.querySelectorAll('.xs-qb'), function (x) { x.setAttribute('aria-pressed', String(x === b)); });
        });
        bar.appendChild(b);
      });
      var stt = G.stats ? G.stats() : null;
      if (stt && stt.quality) bar.appendChild(el('span', 'xs-qs', stt.motionOff ? 'off by motion switch' : 'now ' + stt.quality));
      return bar;
    }
    function render() {
      SAMPLE = !!st.sample; LOADING = !!st.loading && !st.post && !st.sample;
      var m = st.m = model(st.post, Date.now() / 1000, st.ports);
      var pt = st.post ? postT(st.post) : null, fresh = pt != null && st.lastT != null && pt > st.lastT;
      st.lastT = pt;
      var w = el('div', 'x-root xs' + (m.silent ? ' silent' : '') + (fresh ? ' scan' : '') + (root.NQX && root.NQX.design ? ' x-on' : ''));
      w.style.setProperty('--ph', (-(Date.now() % 4800) / 1000).toFixed(2) + 's');
      var X = D();
      if (X && X.sechead) w.appendChild(X.sechead({ icon: 'system', title: 'System', sub: 'The trading PC', right: el('span', 'x-chip xs-ro', 'read only') }));
      else { var top = el('div', 'xs-top'); top.appendChild(el('h2', 'xs-title', 'System')); top.appendChild(el('span', 'xs-ro', 'read only')); w.appendChild(top); }
      if (st.sample) w.appendChild(el('div', 'xs-banner sample', 'DEMO: a cleaned Nov 27 post, not your PC.'));
      if (m.silent) w.appendChild(el('div', 'xs-banner', 'PC SILENT ' + ageText(m.pulse.age) + ' · showing its last post'));
      w.appendChild(drawHead(m));
      if (m.units.length) {
        var old = vis.querySelector('.xs-poster'); if (old) vis.removeChild(old);
        vis.insertBefore(drawPoster(m), glHost);
        stage.textContent = ''; stage.appendChild(vis); stage.appendChild(drawRack(m));
        var qb = qualityBar(); if (qb) stage.appendChild(qb);
        w.appendChild(stage);
      }
      var UP = root.NQX && root.NQX.updates;   // v8: the Updates feed (x-updates.js) replaces the old Needs-you card: ONE place for problems
      if (UP && UP.feed) { if (!st.feedHost) { st.feedHost = el('div', 'xs-feedhost'); UP.feed(st.feedHost, ctx); } w.appendChild(st.feedHost); }
      else if (!m.none) w.appendChild(drawNeeds(m));   // critic r0: with no post ONE empty state (the head card), not the same line 5 times
      host.textContent = ''; host.appendChild(w);
      if (X && fresh) {   // a NEW post: the scan line passes once over each panel, the score decodes in
        if (X.scan) Array.prototype.forEach.call(w.querySelectorAll('.xs-holo'), function (p) { X.scan(p); });
        var sbn = w.querySelector('[data-dec]'); if (sbn && X.decode) X.decode(sbn, sbn.getAttribute('data-dec'));
      }
      want3d();
    }
    function demo() {
      return getJSON(base + 'x-system-demo.json').then(function (fx) {
        if (!fx) { render(); return; }
        var s = shiftTimes(fx, Math.round(Date.now() / 1000 - 240 - fx.anchor));
        st.sample = true; st.post = s.post;
        if (!root.PCHEALTH) loadScript(base + 'pchealth_core.js').then(render); else render();
      });
    }
    if (ctx.demo) { render(); demo(); }
    else {
      st.post = pickPost(ctx.feed);
      var Q = root.NQ_FEED;
      if (!st.post && Q && Q.cached) st.post = pickPost(Q.cached());
      if (Q && Q.on) Q.on(function (j) { var p = pickPost(j); if (p && (!st.post || (postT(p) || 0) >= (postT(st.post) || 0))) { st.post = p; render(); } });
      var ready = root.PCHEALTH ? Promise.resolve() : loadScript(base + 'pchealth_core.js');
      if (st.post) ready.then(render);
      else {
        var got = Q && Q.latest ? Q.latest() : root.PC_FEED && root.PC_FEED.fetchLatest ? root.PC_FEED.fetchLatest({ feedUrl: new URL(base + '../status_feed.json', location.href).href }) : Promise.resolve(null);
        render();   // first paint: the loading rack
        var late = setTimeout(function () { st.loading = false; if (!st.post) render(); }, 6000);
        Promise.all([got, ready]).then(function (r) { clearTimeout(late); st.loading = false; var p = pickPost(r[0]); if (p) st.post = p; render(); }, function () { clearTimeout(late); st.loading = false; render(); });
      }
    }
    var P = root.NQX && root.NQX.ports;   // the data feeds line: the Ports section's own health (shared cache)
    if (P && P.health && !ctx.demo) P.health(ctx).then(function (h) { if (h && (h.total != null || Array.isArray(h.ports))) { st.ports = h; if (st.post) render(); } }, function () {});
    if (root.NQX && root.NQX.gl && root.NQX.gl.ready && root.NQX.gl.ready.then) root.NQX.gl.ready.then(want3d, function () {});
    // motion (v8 r2): the 15 s age redraw runs only while System is on screen (a hidden tab / another section = no work, no layout)
    var onScreen = true;
    if ('IntersectionObserver' in root) { try { new IntersectionObserver(function (es) { onScreen = es.some(function (e) { return e.isIntersecting; }); }).observe(host); } catch (e) { onScreen = true; } }
    st.timer = setInterval(function () { if (document.visibilityState !== 'hidden' && onScreen && (st.post || st.sample)) render(); }, 15000);
    return { refresh: render, stop: function () { clearInterval(st.timer); if (view && view.remove) view.remove(); view = null; } };
  }

  NQX.system = { mount: mount, model: model, mask: mask, ageText: ageText, rackScene: rackScene, MINT_S: MINT_S, GOLD_S: GOLD_S };
  if (typeof module !== 'undefined' && module.exports) module.exports = NQX.system;
})(typeof window !== 'undefined' ? window : globalThis);
