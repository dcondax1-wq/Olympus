// THE MACHINE ROOM (DASH v5 lane "system", 2026-12-03): a mission-control view of the bot PC for the NQ page.
// Read only: it draws the PC's public status post (pc_feed.js / nqfeed.js: the ~15 min core post + the ~hourly ext part), plus the
// site's own data_health.json, econ_calendar.json and december.json. It sends nothing, arms nothing, trades nothing.
//   window.NQX.system.mount(el, ctx)   ctx = { feed: <the PC post or null>, base: <URL of the nq folder>, demo: <true = fixture> }
//   window.NQX.system.model(post, extra, nowS)   the pure part (node-testable): every number + its age, no DOM
// Truth rules: every line says how old it is; a silent PC = a red banner and no green anywhere; BLITZ (blitz / acctc / acctrb*) is
// never shown; broker ids are cut to their last 4. Text only through textContent. ES5-style for Safari 16.
(function (root) {
  'use strict';
  var NQX = root.NQX = root.NQX || {};
  var MINT_S = 20 * 60, GOLD_S = 60 * 60;          // heartbeat: mint < 20 min, gold < 60 min, red after (owner lane spec)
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
  var LANES = [
    { id: 'lit', name: 'Zlarior', sub: 'LIT · Builder 50K', acc: function (l) { return /zlarior/i.test(l) && /50k/i.test(l); }, k7: ['mffu50k_eval', 'lit', 'zlarior'] },
    { id: 'atlas', name: 'ATLAS', sub: 'EMA · MACD · S/R · 25K funded', acc: function (l) { return /atlas/i.test(l); }, k7: ['atlas'] }
  ];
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
  function laneAcc(L, id) {
    var a = accounts(L).filter(function (x) { return x.lanes.indexOf(id) >= 0; }), n = a.filter(function (x) { return x.armed; }).length;
    return { n: n, of: a.length, lvl: !a.length ? 'grey' : n === a.length ? 'mint' : 'red',
      say: !a.length ? 'No account sent.' : n + ' of ' + a.length + ' armed: ' + a.map(function (x) { return x.name + (x.shared ? ' (shared)' : '') + (x.armed ? '' : ' NOT armed'); }).join(', ') };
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

  function lanes(L, now, silent) {
    var G = glanceOf(L), gT = G ? num(G.t) : null, gAge = gT != null ? now - gT : null;
    var ck = isObj(L.ck) ? L.ck : {}, ar = isObj(L.ar) ? L.ar : {}, glog = isObj(L.glog) ? L.glog : {};
    var k7 = isObj(L.k7) ? arr(L.k7.a) : [];
    var win = updWindow(L, now);
    return LANES.map(function (D) {
      var b = botOf(G, D.id), a = Array.isArray(ar[D.id]) ? ar[D.id] : null;
      var on = a ? !!a[0] : b ? !!b.on : null, armed = a ? !!a[1] : b ? !!b.armed : null;
      var row = arr(ck.acc).filter(function (r) { return Array.isArray(r) && D.acc(String(r[0])); })[0] || null;
      var k = k7.filter(function (x) { return isObj(x) && D.k7.indexOf(x.id) >= 0; })[0] || null;
      var px = b ? num(b.px) : null;
      var feedLvl = !b ? 'grey' : lvlOfAge(gAge, MINT_S, GOLD_S);
      var logs = arr(glog[D.id]).filter(Array.isArray).concat(b ? arr(b.log).filter(Array.isArray) : []);
      var log = logs.filter(function (r) { return !/^Now:/i.test(String(r[1] || '')); })[0] || logs[0] || null;   // a real decision, not the 'Now:' echo
      var kaOn = row ? (row[3] == null ? null : !!row[3]) : k ? !!k.on : null;
      var left = k ? num(k.left) : null;
      var kaLvl = kaOn === false ? 'red' : k ? (k.lvl === 'bad' ? 'red' : k.lvl === 'warn' ? 'gold' : 'mint') : kaOn ? 'mint' : 'grey';
      var o = {
        id: D.id, name: D.name, sub: D.sub,
        on: on, armed: armed,
        mode: b && b.mode ? mask(b.mode) : '',
        day: b ? num(b.day) : null, room: b ? num(b.room) : null, mll: b ? num(b.mll) : null,
        feed: { lvl: feedLvl, say: !b ? 'The PC did not send this lane.' : (px != null ? 'NQ ' + px.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 }) + ' · ' : '') + 'read ' + ago(gAge) },
        now: b ? mask([b.stage, b.wait].filter(Boolean).join(' · ')) : '', stage: b && b.stage ? mask(b.stage) : '', wait: b && b.wait ? mask(b.wait) : '',
        last: log ? { at: String(log[0] || '').slice(0, 5) + ' ET', say: cut(mask(log[1]), 160) } : null,
        ka: { lvl: kaLvl, say: kaOn === false ? 'Keep-alive OFF: MFFU closes the account after 7 days with no trade.' :
          (kaOn ? 'Keep-alive on' : 'Keep-alive not sent') + (left != null ? ' · ' + left + ' day' + (left === 1 ? '' : 's') + ' left on the 7-day clock' : '') + (k && k.hard ? ' (MFFU last day ' + k.hard + ')' : '') },
        win: win, acc: laneAcc(L, D.id), age: b ? gAge : null, stale: !!silent
      };
      if (silent) { ['feed', 'ka', 'win', 'acc'].forEach(function (x) { if (o[x].lvl === 'mint') o[x].lvl = 'grey'; }); }
      return o;
    });
  }
  function armedCount(L) {   // unique accounts (a shared Rapid counts once)
    var a = accounts(L);
    return { n: a.filter(function (x) { return x.armed; }).length, of: a.length, shared: a.filter(function (x) { return x.shared; }).length };
  }

  // "what the bot is doing right now" in one sentence, from the glance (+ the model state line)
  function nowLine(L, lns, silent, age) {
    if (silent) return 'The PC has been silent for ' + ageText(age) + ': nobody can say what the bot is doing right now.';
    var bits = [];
    lns.forEach(function (l) {
      if (l.on === false) { bits.push(l.name + ' is off'); return; }
      if (l.armed === false) { bits.push(l.name + ' runs but is NOT armed'); return; }
      var segs = l.wait.replace(/\s*\(no entries yet\)/i, '').replace(/…$/, '').split(/:\s/), w = l.stage ? l.stage + ', ' : '', n = 0;
      while (n < segs.length && (n === 0 || (w + ': ' + segs[n]).length < 80)) { var sg = segs[n]; if ((n || w) && /^[A-Z][a-z]/.test(sg)) sg = sg.charAt(0).toLowerCase() + sg.slice(1); w += (n ? ': ' : '') + sg.replace(/\s*\([^)]*$/, '').replace(/\.$/, ''); n++; }
      w = w.replace(/,\s*$/, '');
      if (w) bits.push(l.name + ': ' + (/^[A-Z][a-z]/.test(w) ? w.charAt(0).toLowerCase() + w.slice(1) : w));
    });
    if (!bits.length && L.model_state) bits.push(mask(L.model_state));
    var c = armedCount(L);
    var s = bits.join('. ');
    if (c.of) s += (s ? '. ' : '') + 'Accounts: ' + c.n + ' of ' + c.of + ' armed' + (c.shared ? ' (' + c.shared + ' shared by both lanes, counted once)' : '') + '.';
    return s || 'The PC did not say what it is doing.';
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

  // the alerts timeline: the last 24 h, newest first; repeats of the same sentence fold into one row "×3"
  var CAT_ICON = { problems: '⚠', trades: '⇄', money: '$', updates: '↻' };
  function alerts24(list, now) {
    var rows = arr(list).filter(function (x) { return isObj(x) && num(x.t) != null && now - x.t <= 86400 && now - x.t >= -300 && x.text; })
      .sort(function (a, b) { return b.t - a.t; });
    var out = [], counts = { problems: 0, trades: 0, money: 0, updates: 0 };
    rows.forEach(function (x) {
      var cat = counts[x.cat] != null ? x.cat : 'updates', txt = mask(x.text);
      counts[cat]++;
      var prev = out[out.length - 1];
      if (prev && prev.say === txt) { prev.n++; prev.first = x.t; return; }
      out.push({ t: x.t, first: x.t, at: etHM(x.t), cat: cat, icon: CAT_ICON[cat], say: txt, n: 1 });
    });
    return { rows: out.slice(0, 24), counts: counts, total: rows.length };
  }

  // data health: bar files (NQ / ES groups), the ES-NQ cross check, the roll, the news calendar, the tick recorder
  var DH = { green: 'mint', amber: 'gold', red: 'red' };
  function dataRows(L, x, now) {
    var out = [], dh = isObj(x.dh) ? x.dh : null;
    if (dh) {
      var dAge = num(dh.built_t) != null ? now - dh.built_t : null, old = dAge == null || dAge > 36 * 3600;
      ['NQ', 'ES'].forEach(function (s) {
        var fs = arr(dh.files).filter(function (f) { return isObj(f) && String(f.file || '').indexOf(s + '_') === 0; });
        if (!fs.length) return;
        var lv = worst(fs.map(function (f) { return DH[f.status] || 'grey'; })), bad = fs.filter(function (f) { return DH[f.status] === lv; })[0];
        var last = fs.map(function (f) { return f.last; }).filter(Boolean)[0];
        out.push({ id: 'bars' + s, lvl: old && lv === 'mint' ? 'gold' : lv, title: s + ' bars (' + fs.length + ' files)',
          say: (lv === 'mint' ? 'All current' : cut(bad && bad.say || bad && bad.file || '', 90)) + (last ? '. Last bar ' + last : '') + '.', age: dAge });
      });
      arr(dh.cross).forEach(function (c, i) {
        if (!isObj(c) || !DH[c.status]) return;   // a cross check that could not run yet is not a data problem
        out.push({ id: 'cross' + i, lvl: DH[c.status] || 'grey', title: c.what || 'ES / NQ match', say: cut(c.say, 90), age: dAge });
      });
    } else out.push({ id: 'bars', lvl: 'grey', title: 'Bar feeds', say: 'The data check could not be read.', age: null });
    var rd = isObj(x.dec) ? String(x.dec.roll_day || '') : '';
    if (/^\d{4}-\d{2}-\d{2}$/.test(rd)) {
      var p = etParts(now), dl = p ? Math.round((Date.parse(rd + 'T12:00:00Z') - Date.parse(p.day + 'T12:00:00Z')) / 86400000) : null;
      out.push({ id: 'roll', lvl: dl == null ? 'grey' : dl < 0 ? 'mint' : dl <= 3 ? 'gold' : 'mint', title: 'Contract roll',
        say: dl == null ? 'Roll day ' + rd + '.' : dl < 0 ? 'Rolled on ' + rd + ' (front month now).' : dl === 0 ? 'Roll day is TODAY (' + rd + ').' : 'Roll on ' + rd + ': in ' + dl + ' day' + (dl === 1 ? '' : 's') + '.',
        age: num(x.dec.made_t) != null ? now - x.dec.made_t : null });
    }
    if (isObj(x.cal)) {
      var cAge = num(x.cal.built_t) != null ? now - x.cal.built_t : null;
      out.push({ id: 'cal', lvl: lvlOfAge(cAge, 36 * 3600, 72 * 3600), title: 'News calendar', say: cAge == null ? 'No build time on it.' : cAge < 36 * 3600 ? 'Fresh: CPI / NFP / FOMC days known.' : 'Old: the news days may be missing.', age: cAge });
    }
    var tr = isObj(L && L.tr) ? L.tr : null;
    if (tr) out.push({ id: 'ticks', lvl: tr.on ? (num(tr.e) ? 'gold' : 'mint') : 'gold', title: 'Order-flow recorder', say: (tr.on ? 'Recording' : 'OFF') + (num(tr.d) != null ? ': ' + tr.d + ' tick days' + (tr.l ? ', last ' + tr.l : '') : '') + '.', age: null, post: true });
    return out;
  }

  /** the whole room in plain numbers. extra = { dh, cal, dec, alerts: [] } */
  function model(post, extra, now) {
    extra = extra || {};
    now = num(now) != null ? +now : Date.now() / 1000;
    var L = isObj(post) ? post : null;
    if (!L) return { none: true, beat: { lvl: 'red', age: null, say: 'No post from the PC on this phone yet.' }, lanes: [], line: 'No PC post yet: nothing to show, nothing made up.', actions: [], alerts: alerts24(extra.alerts, now), data: dataRows(null, extra, now) };
    var t = postT(L), age = t != null ? now - t : null, lvl = lvlOfAge(age, MINT_S, GOLD_S), silent = lvl === 'red';
    var ext = num(L.ext_t), extAge = ext != null ? now - ext : null;
    var ck = isObj(L.ck) ? L.ck : {}, up = isObj(ck.up) ? ck.up : {}, rc = isObj(L.rc) ? L.rc : null, al = isObj(L.al) ? L.al : {};
    var rcLast = rc && rc.last ? mask(String(rc.last).replace(/^remote:\s*/i, '').replace(/^last\s+(cmd\s+)?/i, '')) : '';
    var lns = lanes(L, now, silent);
    return {
      none: false, silent: silent,
      beat: { lvl: lvl, age: age, t: t, frac: age == null ? 1 : Math.min(1, age / GOLD_S),
        say: age == null ? 'The post has no time on it.' : silent ? 'SILENT for ' + ageText(age) : 'Last post ' + ago(age) },
      ext: { age: extAge, lvl: extAge == null ? 'grey' : lvlOfAge(extAge, 2 * 3600, 6 * 3600) },
      version: { v: up.v ? String(up.v).replace(/[^0-9a-z]/gi, '').slice(0, 7) : '', pend: up.p ? String(up.p).replace(/[^0-9a-z]/gi, '').slice(0, 7) : '',
        upd: num(al.ut) != null ? now - al.ut : null,
        rc: rc ? { on: !!rc.on, say: rcLast, st: String(rc.st || ''), age: num(rc.t) != null ? now - rc.t : null } : null,
        seen: rc && rc.seen ? { v: String(rc.seen).replace(/[^0-9a-z]/gi, '').slice(0, 7), age: num(rc.seen_t) != null ? now - rc.seen_t : null } : null },
      verdict: isObj(L.pc_verdict) ? { label: mask(L.pc_verdict.label || L.pc_verdict.code || ''), lvl: L.pc_verdict.level === 'good' ? 'mint' : L.pc_verdict.level === 'bad' ? 'red' : 'gold' } : null,
      lanes: lns, armed: armedCount(L),
      line: nowLine(L, lns, silent, age),
      actions: actions(L, now, silent),
      alerts: alerts24(extra.alerts, now),
      data: dataRows(L, extra, now).map(function (r) { if (silent && r.post && r.lvl === 'mint') r.lvl = 'grey'; return r; })
    };
  }

  // ================================================================================================ DOM
  var SVGNS = 'http://www.w3.org/2000/svg';
  function el(tag, cls, txt) { var e = document.createElement(tag); if (cls) e.className = cls; if (txt != null) e.textContent = String(txt); return e; }
  function sv(tag, at) { var e = document.createElementNS(SVGNS, tag); for (var k in at) e.setAttribute(k, at[k]); return e; }
  // DASH v5 design system (nq/x-design.css, lane design): x-card / x-card__head / x-card__title / x-age / x-pill[data-state].
  // Our own .xs-* look stays as the fallback when x-design.css is not on the page (the root gets "x-on" when NQX.design is there).
  var PSTATE = { mint: 'go', gold: 'wait', red: 'halt', grey: 'off', violet: 'off' };
  var AGE_CLS = { mint: 'fresh', gold: 'stale', red: 'old', grey: 'none' };
  function pill(txt, lvl) { var p = el('span', 'x-pill x-pill--sm xs-pill ' + (lvl || 'grey'), txt); p.setAttribute('data-state', PSTATE[lvl] || 'off'); return p; }
  var SAMPLE = false;   // demo mode: every age chip becomes a DEMO chip (x-age--demo), so no sample number can pass for live
  function ageTag(s, prefix, lvl) {   // the age chip: fresh / stale / old by the caller's own rule (each part of the PC has its own rhythm)
    if (SAMPLE) return el('span', 'x-age x-age--demo xs-age xs-demo', 'DEMO' + (s == null ? '' : ' · ' + ageText(s)));
    var c = el('span', 'x-age x-age--' + (s == null ? 'none' : AGE_CLS[lvl || 'mint'] || 'none') + ' xs-age', s == null ? (prefix === 'demo' ? 'demo' : 'no time') : (prefix || '') + ago(s));
    return c;
  }
  function sectionHead(title, sub, age, lvl) {
    var h = el('div', 'x-card__head xs-h'); h.appendChild(el('h3', 'x-card__title', title));
    if (sub) h.appendChild(el('span', 'xs-hs', sub));
    if (age !== undefined) h.appendChild(ageTag(age, '', lvl));
    return h;
  }
  function emptyLine(text, kind, since) {
    var D = root.NQX && root.NQX.design;
    if (D && D.empty) return D.empty({ kind: kind || 'empty', title: text, since: since });
    return el('p', 'xs-ok', text);
  }

  function drawBeat(m) {
    var B = m.beat, box = el('section', 'x-card x-card--raise xs-beat ' + B.lvl);
    box.setAttribute('aria-live', 'polite');
    var ring = el('div', 'xs-ring');
    var s = sv('svg', { viewBox: '0 0 120 120', 'aria-hidden': 'true' });
    s.appendChild(sv('circle', { cx: 60, cy: 60, r: 52, 'class': 'xs-rt' }));
    var C = 2 * Math.PI * 52, arc = sv('circle', { cx: 60, cy: 60, r: 52, 'class': 'xs-ra', 'stroke-dasharray': (C * (1 - B.frac)).toFixed(1) + ' ' + C.toFixed(1), transform: 'rotate(-90 60 60)' });
    s.appendChild(arc);
    ring.appendChild(s);
    ring.appendChild(el('span', 'xs-pulse'));
    ring.appendChild(el('span', 'xs-pulse b'));
    var mid = el('div', 'xs-rmid');
    mid.appendChild(el('b', null, B.age == null ? '—' : ageText(B.age)));
    mid.appendChild(el('small', null, m.none ? 'no post' : B.lvl === 'red' ? 'silent' : 'since post'));
    ring.appendChild(mid);
    box.appendChild(ring);
    var txt = el('div', 'xs-bt');
    var kh = el('div', 'xs-k', 'PC HEARTBEAT'); if (SAMPLE) { kh.appendChild(document.createTextNode(' ')); kh.appendChild(ageTag(B.age)); } txt.appendChild(kh);
    txt.appendChild(el('div', 'xs-big', B.say));
    if (m.verdict && !m.silent) txt.appendChild(pill(m.verdict.label, m.verdict.lvl));
    var ecg = sv('svg', { viewBox: '0 0 240 40', 'class': 'xs-ecg', preserveAspectRatio: 'none', 'aria-hidden': 'true' });
    var g = sv('g', { 'class': 'xs-ecgg' });
    var beat = 'l14 0 l4 -6 l4 6 l6 0 l3 8 l5 -30 l5 30 l3 -8 l16 0';
    var d = B.lvl === 'red' ? 'M0 22 L480 22' : 'M0 22 ' + new Array(9).join(beat + ' ');
    g.appendChild(sv('path', { d: d }));
    ecg.appendChild(g);
    txt.appendChild(ecg);
    if (!m.none) {
      var V = m.version, meta = el('div', 'xs-ver');
      meta.appendChild(el('span', null, 'Bot version '));
      meta.appendChild(el('b', null, V.v || 'not sent'));
      if (V.pend) { meta.appendChild(el('span', null, ' · newer ')); meta.appendChild(el('b', 'gold', V.pend)); meta.appendChild(el('span', null, ' waiting')); }
      txt.appendChild(meta);
      var ln = [];
      if (V.upd != null) ln.push('Last update installed ' + ago(V.upd));
      if (V.rc) ln.push('Phone command: ' + (V.rc.on ? (V.rc.say || 'none yet') : 'off') + (V.rc.age != null ? ' (' + ago(V.rc.age) + ')' : ''));
      if (V.seen) ln.push('Newest code seen ' + V.seen.v + (V.seen.age != null ? ', ' + ago(V.seen.age) : ''));
      ln.push('Hourly report ' + ago(m.ext.age));
      ln.forEach(function (x) { txt.appendChild(el('div', 'xs-sm', x)); });
    }
    box.appendChild(txt);
    return box;
  }

  function drawLane(l) {
    var c = el('article', 'x-card xs-lane');
    c.setAttribute('data-lane', l.id);
    var hd = el('div', 'xs-lh');
    var nm = el('div'); nm.appendChild(el('b', 'xs-ln', l.name)); nm.appendChild(el('div', 'xs-lsub', l.sub)); nm.appendChild(ageTag(l.age, 'read ', l.feed.lvl)); hd.appendChild(nm);
    var ps = el('div', 'xs-pills');
    var was = l.stale ? ' (last post)' : '';   // a silent PC: the pills say what it LAST said, hollow, never green
    ps.appendChild(pill((l.on == null ? 'ON ?' : l.on ? 'ON' : 'OFF') + was, l.stale || l.on == null ? 'grey' : l.on ? 'mint' : 'red'));
    ps.appendChild(pill((l.armed == null ? 'ARMED ?' : l.armed ? 'ARMED' : 'NOT ARMED') + was, l.stale || l.armed == null ? 'grey' : l.armed ? 'gold' : 'red'));
    hd.appendChild(ps);
    c.appendChild(hd);
    if (l.day != null || l.room != null) {
      var mn = el('div', 'xs-money');
      var d1 = el('div'); d1.appendChild(el('small', null, 'Today')); d1.appendChild(el('b', l.day > 0 ? 'mint' : l.day < 0 ? 'red' : '', l.day == null ? '—' : usd(l.day, true))); mn.appendChild(d1);
      var d2 = el('div'); d2.appendChild(el('small', null, 'Room to the floor')); d2.appendChild(el('b', null, l.room == null ? '—' : usd(l.room))); mn.appendChild(d2);
      if (l.room != null && l.mll) {
        var bar = el('div', 'xs-bar'), f = el('i'); f.style.width = Math.max(2, Math.min(100, 100 * l.room / l.mll)).toFixed(0) + '%'; bar.appendChild(f); mn.appendChild(bar);
      }
      c.appendChild(mn);
    }
    if (l.now) { var nw = el('div', 'xs-now'); nw.appendChild(el('small', null, 'Now')); nw.appendChild(el('span', null, l.now)); c.appendChild(nw); }
    var rows = el('ul', 'xs-rows');
    function row(lv, k, v) { var li = el('li', lv); li.appendChild(el('i', 'xs-dot')); li.appendChild(el('span', 'xs-rk', k)); li.appendChild(el('span', 'xs-rv', v)); rows.appendChild(li); }
    row(l.acc.lvl, 'Accounts', l.acc.say);
    row(l.feed.lvl, 'Feed', l.feed.say);
    row('violet', 'Last decision', l.last ? l.last.at + ' · ' + l.last.say : 'none sent');
    row(l.ka.lvl, '7-day rule', l.ka.say);
    row(l.win.lvl, 'Updates', l.win.say);
    c.appendChild(rows);
    return c;
  }

  function drawActions(m) {
    var s = el('section', 'x-card xs-sec');
    s.appendChild(sectionHead('Needs you', m.actions.length ? m.actions.length + ' item' + (m.actions.length === 1 ? '' : 's') : '', m.none ? null : m.beat.age, m.beat.lvl));
    if (!m.actions.length) { s.appendChild(emptyLine(m.none ? 'No PC post yet, so no checks.' : 'Nothing needs you at the PC.', 'empty')); return s; }
    var ul = el('ul', 'xs-acts');
    m.actions.forEach(function (a, i) {
      var li = el('li', 'xs-act ' + a.lvl); li.style.setProperty('--i', i);
      li.appendChild(el('div', 'xs-at', a.title));
      li.appendChild(el('div', 'xs-as', a.say));
      if (a.fix) { var f = el('div', 'xs-fix'); f.appendChild(el('b', null, 'The fix: ')); f.appendChild(document.createTextNode(a.fix)); li.appendChild(f); }
      ul.appendChild(li);
    });
    s.appendChild(ul);
    return s;
  }

  function drawAlerts(m, loaded) {
    var A = m.alerts, s = el('section', 'x-card xs-sec xs-alerts'), nA = A.rows.length ? Date.now() / 1000 - A.rows[0].t : null;
    s.appendChild(sectionHead('Alerts · last 24 h', A.total ? A.total + ' notice' + (A.total === 1 ? '' : 's') : '', nA, nA == null ? 'grey' : nA < 3600 ? 'mint' : 'gold'));
    var chips = el('div', 'xs-chips');
    [['problems', 'Problems', 'red'], ['trades', 'Trades', 'gold'], ['money', 'Money', 'mint'], ['updates', 'Updates', 'violet']].forEach(function (c) {
      var p = el('span', 'xs-chip ' + c[2]); p.appendChild(el('b', null, String(A.counts[c[0]]))); p.appendChild(document.createTextNode(' ' + c[1])); chips.appendChild(p);
    });
    s.appendChild(chips);
    if (!A.rows.length) { s.appendChild(loaded ? emptyLine('No notice from the PC in the last 24 hours.', 'empty') : el('div', 'x-skel x-skel--line xs-sk')); return s; }
    var ol = el('ol', 'xs-tl');
    A.rows.forEach(function (r) {
      var li = el('li', r.cat);
      li.appendChild(el('span', 'xs-ti', r.icon));
      var tm = el('div', 'xs-tt', r.at + ' · ' + ageText(Date.now() / 1000 - r.t) + ' ago' + (r.n > 1 ? ' · ×' + r.n + ' since ' + etHM(r.first) : ''));
      li.appendChild(tm);
      li.appendChild(el('div', 'xs-tx', r.say));
      ol.appendChild(li);
    });
    s.appendChild(ol);
    return s;
  }

  function drawData(m, loaded) {
    var s = el('section', 'x-card xs-sec');
    s.appendChild(sectionHead('Data health', loaded ? '' : 'loading...'));
    var ul = el('ul', 'xs-data');
    m.data.forEach(function (r) {
      var li = el('li', r.lvl); li.appendChild(el('i', 'xs-dot'));
      var b = el('div'); b.appendChild(el('b', null, r.title)); b.appendChild(el('span', null, r.say)); li.appendChild(b);
      li.appendChild(r.post ? el('span', 'x-age x-age--none xs-age', 'with the post') : ageTag(r.age, '', r.age == null ? 'grey' : r.age < 36 * 3600 ? 'mint' : r.age < 72 * 3600 ? 'gold' : 'red'));
      ul.appendChild(li);
    });
    s.appendChild(ul);
    return s;
  }

  function skeleton(host) {
    host.textContent = '';
    var w = el('div', 'xs xs-skel');
    w.appendChild(el('div', 'xs-sk big')); w.appendChild(el('div', 'xs-sk')); w.appendChild(el('div', 'xs-sk')); host.appendChild(w);
  }

  function loadScript(src) {
    return new Promise(function (res) { var s = document.createElement('script'); s.src = src; s.onload = res; s.onerror = res; document.head.appendChild(s); });
  }
  function getJSON(url) {
    return fetch(url, { cache: 'no-store' }).then(function (r) { return r.ok ? r.json() : null; }).catch(function () { return null; });
  }
  function parseET(s) {   // "2026-12-02 08:53 ET" -> epoch s (Dec = EST; summer EDT detected through Intl)
    var m = /^(\d{4})-(\d{2})-(\d{2}) (\d{2}):(\d{2})/.exec(String(s || ''));
    if (!m) return null;
    var guess = Date.UTC(+m[1], +m[2] - 1, +m[3], +m[4] + 5, +m[5]) / 1000, p = etParts(guess);
    return p && p.h !== +m[4] ? guess - 3600 : guess;
  }
  function shiftTimes(o, d) {   // demo: every epoch second in the fixture moved to "now"
    if (Array.isArray(o)) return o.map(function (x) { return shiftTimes(x, d); });
    if (isObj(o)) { var r = {}; for (var k in o) r[k] = shiftTimes(o[k], d); return r; }
    return typeof o === 'number' && o > 1.7e9 && o < 2.2e9 ? o + d : o;
  }

  function mount(host, ctx) {
    ctx = ctx || {};
    var base = String(ctx.base || '').replace(/\/?$/, '/');
    var st = { post: null, extra: { alerts: [] }, sample: false, dataLoaded: false, alertsLoaded: false, timer: 0 };
    skeleton(host);
    function pickPost(f) { return isObj(f) ? (isObj(f.lite) ? f.lite : f.ck || f.t || f.ar ? f : null) : null; }
    function alertsFrom(post) {
      var C = root.ALERTS_CORE, keep = [];
      try { var s = localStorage.getItem('olympus.alerts.v1'); keep = s ? JSON.parse(s) : []; } catch (e) { keep = []; }
      if (st.sample) return st.extra.alerts;
      if (!C) return arr(keep);
      return C.merge(arr(keep), post ? C.extract(post) : [], Date.now() / 1000);
    }
    function render() {
      var now = Date.now() / 1000;
      SAMPLE = !!st.sample;
      if (!st.sample) st.extra.alerts = alertsFrom(st.post);
      var m = model(st.post, st.extra, now);
      var w = el('div', 'x-root xs' + (m.silent ? ' silent' : '') + (root.NQX && root.NQX.design ? ' x-on' : ''));
      w.style.setProperty('--ph', (-(Date.now() % 4800) / 1000).toFixed(2) + 's');   // the pulse / trace keep their phase across the 15 s redraw
      if (st.sample) w.appendChild(el('div', 'xs-banner sample', 'DEMO · SAMPLE DATA: a cleaned post of Nov 27 moved to now. Not your PC right now.'));
      if (m.silent) w.appendChild(el('div', 'xs-banner', 'PC SILENT for ' + ageText(m.beat.age) + '. Everything below is its last post, not live: no green until it posts again.'));
      if (m.none && !st.sample) w.appendChild(el('div', 'xs-banner', 'No PC post on this phone yet. Nothing below is made up.'));
      var top = el('div', 'xs-top');
      top.appendChild(el('h2', 'xs-title', 'The Machine Room'));
      top.appendChild(el('span', 'xs-ro', 'read only'));
      w.appendChild(top);
      w.appendChild(drawBeat(m));
      var nl = el('div', 'x-card x-card--flat xs-line'), nh = el('div', 'x-card__head xs-h');
      nh.appendChild(el('h3', 'x-card__title', 'Right now')); nh.appendChild(ageTag(m.beat.age, '', m.beat.lvl)); nl.appendChild(nh);
      nl.appendChild(el('p', null, m.line)); w.appendChild(nl);
      if (m.lanes.length) {
        var lg = el('div', 'xs-lanes'); m.lanes.forEach(function (l) { lg.appendChild(drawLane(l)); }); w.appendChild(lg);
      }
      var below = el('div', 'xs-below');
      below.appendChild(drawActions(m));
      below.appendChild(drawAlerts(m, st.alertsLoaded || st.sample));
      below.appendChild(drawData(m, st.dataLoaded));
      w.appendChild(below);
      w.appendChild(el('p', 'xs-foot', 'Reads the PC\'s public status post only (core ~15 min, report ~hourly). Nothing here arms or trades. Ages count up live.'));
      host.textContent = '';
      host.appendChild(w);
      watchBelow(below);
    }
    var io = null, belowDone = false;
    function watchBelow(node) {
      if (belowDone) return;
      if (!('IntersectionObserver' in root)) { loadBelow(); return; }
      if (io) io.disconnect();
      io = new IntersectionObserver(function (es) { if (es.some(function (e) { return e.isIntersecting; })) { io.disconnect(); loadBelow(); } }, { rootMargin: '600px' });
      io.observe(node);
    }
    function loadBelow() {
      if (belowDone || st.sample) return;
      belowDone = true;
      var need = [];
      if (!root.PCHEALTH) need.push(loadScript(base + 'pchealth_core.js'));
      if (!root.ALERTS_CORE) need.push(loadScript(base + 'alerts_core.js'));
      Promise.all(need.concat([getJSON(base + 'data_health.json'), getJSON(base + 'econ_calendar.json'), getJSON(base + 'december.json')])).then(function (r) {
        var dh = r[need.length], cal = r[need.length + 1], dec = r[need.length + 2];
        if (dh) st.extra.dh = dh;
        if (cal) st.extra.cal = { built_t: num(cal.built_t) != null ? cal.built_t : parseET(cal.built) };
        if (dec) st.extra.dec = { roll_day: isObj(dec.summary) ? dec.summary.roll_day : null, made_t: Date.parse(String(dec.made || '').replace(' UTC', 'Z').replace(' ', 'T')) / 1000 || null };
        st.dataLoaded = true;
        render();
        history();
      });
    }
    function history() {   // the last 24 h of the PC's own signed posts on its public ntfy topic (same as nq/alerts.html)
      var F = root.PC_FEED, C = root.ALERTS_CORE;
      if (!C) { st.alertsLoaded = true; render(); return; }
      getJSON(base + '../status_feed.json').then(function (cfg) {
        if (!cfg || !/^[A-Za-z0-9_-]{1,64}$/.test(String(cfg.topic || ''))) return null;
        var nb = String(cfg.ntfy || 'https://ntfy.sh').replace(/\/+$/, '');
        if (!/^https:\/\//.test(nb)) return null;
        return fetch(nb + '/' + encodeURIComponent(cfg.topic) + '/json?poll=1&since=24h', { cache: 'no-store' }).then(function (r) { return r.ok ? r.text() : ''; }).then(function (t) {
          var ks = F && F.feedKeys ? F.feedKeys(cfg) : [];
          return ks.length && F.keepSigned ? F.keepSigned(t, ks) : (F ? '' : t);
        });
      }).then(function (t) {
        if (t) {
          var fresh = []; C.posts(t).forEach(function (p) { if (p && +p.t) fresh = fresh.concat(C.extract(p)); });
          var keep = C.merge(alertsFrom(st.post), fresh, Date.now() / 1000);
          try { localStorage.setItem('olympus.alerts.v1', JSON.stringify(keep)); } catch (e) { /* private mode */ }
        }
        st.alertsLoaded = true; render();
      }, function () { st.alertsLoaded = true; render(); });
    }
    function demo() {
      return getJSON(base + 'x-system-demo.json').then(function (fx) {
        if (!fx) { render(); return; }
        var d = Math.round(Date.now() / 1000 - 240 - fx.anchor), s = shiftTimes(fx, d);
        st.sample = true; st.post = s.post; st.extra = { dh: s.dh, cal: s.cal, dec: s.dec, alerts: s.alerts };
        st.dataLoaded = st.alertsLoaded = true;
        if (!root.PCHEALTH) loadScript(base + 'pchealth_core.js').then(render); else render();
      });
    }
    if (ctx.demo) demo();
    else {
      st.post = pickPost(ctx.feed);
      var Q = root.NQ_FEED;
      if (!st.post && Q && Q.cached) st.post = pickPost(Q.cached());
      if (Q && Q.on) Q.on(function (j) { var p = pickPost(j); if (p && (!st.post || (postT(p) || 0) >= (postT(st.post) || 0))) { st.post = p; render(); } });
      if (st.post) render();
      else {
        var got = Q && Q.latest ? Q.latest() : root.PC_FEED && root.PC_FEED.fetchLatest ? root.PC_FEED.fetchLatest({ feedUrl: new URL(base + '../status_feed.json', location.href).href }) : Promise.resolve(null);
        var late = setTimeout(function () { if (!st.post) render(); }, 6000);   // skeleton, then an honest "no post" (never a stale green)
        got.then(function (j) { clearTimeout(late); var p = pickPost(j); if (p) st.post = p; render(); }, function () { clearTimeout(late); render(); });
      }
    }
    st.timer = setInterval(function () { if (document.visibilityState !== 'hidden' && (st.post || st.sample)) render(); }, 15000);
    return { refresh: render, stop: function () { clearInterval(st.timer); if (io) io.disconnect(); } };
  }

  NQX.system = { mount: mount, model: model, mask: mask, ageText: ageText, MINT_S: MINT_S, GOLD_S: GOLD_S };
  if (typeof module !== 'undefined' && module.exports) module.exports = NQX.system;
})(typeof window !== 'undefined' ? window : globalThis);
