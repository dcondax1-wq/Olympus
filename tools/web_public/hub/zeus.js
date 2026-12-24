/* ZEUS (hub/zeus.html, 2026-11-18, night-zeushub): what the owner opens when he thinks "trading". One page, phone first:
 *   1. live strip   "PC reported X min ago" (red when silent) + each account: name, stage chip, balance, $ to pass / payout, today's $
 *                   Data + matching: ../olympus/zeus_core.js (ZEUS_CORE.fetchAll + summary, shared with the Zenith and Jarvis home
 *                   cards): PC_FEED.fetchLatest + board.json + accounts.json, BOARD_MODEL.pick for the PC age, MFFU_MODEL.cards for the rows
 *   2. ZEUS edge chip (../edge_chip.js) for Zlarior and ATLAS
 *   3. today        the next entry window of Zlarior and ATLAS (the PC's own window when it sent one, else the same hours as
 *                   engine/live_board.py: LIT 02:00-15:30, ATLAS MACD 02:00-05:00 + 09:30-11:00, EMA 03:00-09:30 not Mondays,
 *                   S/R 09:30-12:00; weekends + CME closures skipped, an early close ends entries 15 min before the halt) and the
 *                   news / early-close notes of the next 7 days from ../pythia/events.json (data/news + the CME holiday rules); none = skipped
 *   4. ZEUS learned the PC's nightly line (engine/zeus_learn.py: status ext "zl" = {d, t, s, p}) or the cloud copy hub/learned.json
 *                   (tools/learn_night.py), whichever is newer: one row per strategy, its date + source, ideas waiting on Decide
 *   5. big buttons  + the Safety and Add-an-account explanations (never a link: safety lives on the PC's private Tailscale link)
 * Read only: no write, no order, nothing armed. Text only through textContent. Classic script: window.ZEUS_HUB (module.exports in node:
 * the pure part, tests/test_zeus_hub.py). */
(function (root) {
  'use strict';
  var isObj = function (x) { return !!x && typeof x === 'object' && !Array.isArray(x); };
  var okN = function (v) { return typeof v === 'number' && isFinite(v); };
  var MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  var DOW = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
  // the bots' entry hours (ET minutes) = engine/live_board.py LIT_WINDOW / ATLAS_WINDOWS / ATLAS_NO_MONDAY
  var BOTS = {
    lit: { name: 'Zlarior', what: 'LIT', hours: '02:00-15:30 ET', note: 'most trades 02:00-08:00', parts: [{ k: 'LIT', r: [[120, 930]] }] },
    atlas: { name: 'ATLAS', what: 'EMA · MACD · S/R', hours: 'MACD 02:00-05:00 + 09:30-11:00 · EMA 03:00-09:30 (not Mon) · S/R 09:30-12:00',
             parts: [{ k: 'MACD', r: [[120, 300], [570, 660]] }, { k: 'EMA', r: [[180, 570]], noMon: true }, { k: 'S/R', r: [[570, 720]] }] }
  };

  var fmt = null;
  function et(tS) {                                       // {day 'yyyy-mm-dd', min, dow} of an epoch second in New York
    if (!fmt) fmt = new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', hourCycle: 'h23' });
    var p = {}; fmt.formatToParts(new Date(tS * 1000)).forEach(function (x) { p[x.type] = x.value; });
    var day = p.year + '-' + p.month + '-' + p.day;
    return { day: day, min: (+p.hour % 24) * 60 + (+p.minute), dow: new Date(day + 'T12:00:00Z').getUTCDay() };
  }
  function addDays(d, n) { var t = new Date(d + 'T12:00:00Z'); t.setUTCDate(t.getUTCDate() + n); return t.toISOString().slice(0, 10); }
  function dayDiff(a, b) { return Math.round((Date.parse(a + 'T12:00:00Z') - Date.parse(b + 'T12:00:00Z')) / 86400000); }
  function hm(m) { return ('0' + Math.floor(m / 60)).slice(-2) + ':' + ('0' + (m % 60)).slice(-2); }
  function toMin(s) { var m = /^(\d{1,2}):(\d{2})$/.exec(String(s || '')); return m ? +m[1] * 60 + (+m[2]) : null; }
  function dayWord(d, today) {
    var n = dayDiff(d, today);
    if (n === 0) return 'Today';
    if (n === 1) return 'Tomorrow';
    var t = new Date(d + 'T12:00:00Z');
    return DOW[t.getUTCDay()] + ' ' + MON[t.getUTCMonth()] + ' ' + t.getUTCDate();
  }
  function inWords(mins) {
    mins = Math.max(0, Math.round(mins));
    if (mins < 60) return mins + ' min';
    var h = Math.floor(mins / 60), m = mins % 60;
    if (h >= 24) return Math.round(h / 24 * 10) / 10 + ' days';
    return h + ' h' + (m ? ' ' + m + ' min' : '');
  }

  // closed days + early closes from pythia/events.json (closed: true / kind holiday = closed; kind early + close_et = early halt)
  function calendar(evj) {
    var cal = { closed: {}, early: {} };
    (isObj(evj) && Array.isArray(evj.events) ? evj.events : []).forEach(function (e) {
      if (!isObj(e) || !/^\d{4}-\d{2}-\d{2}$/.test(String(e.date || ''))) return;
      if (e.closed === true) cal.closed[e.date] = true;
      var c = toMin(e.close_et);
      if (e.kind === 'early' && c != null) cal.early[e.date] = c;
    });
    return cal;
  }

  // the first window that has not closed yet: {open, day, a, z, who, mins (to open, or to close when open), early}
  function nextWindow(nowS, parts, cal) {
    var n = et(nowS), c = cal || { closed: {}, early: {} }, best = null;
    for (var i = 0; i <= 12 && !best; i++) {
      var d = addDays(n.day, i), dow = new Date(d + 'T12:00:00Z').getUTCDay();
      if (dow === 0 || dow === 6 || c.closed[d]) continue;
      var ec = c.early[d];
      parts.forEach(function (p) {
        if (p.noMon && dow === 1) return;
        p.r.forEach(function (r) {
          var a = r[0], z = ec != null ? Math.min(r[1], ec - 15) : r[1];
          if (z <= a) return;
          if (i === 0 && z <= n.min) return;
          var open = i === 0 && a <= n.min;
          var w = { open: open, day: d, a: a, z: z, who: p.k, early: ec != null ? hm(ec) : null, mins: open ? z - n.min : i * 1440 + a - n.min };
          if (!best || (w.open && !best.open) || (w.open === best.open && (w.open ? w.z > best.z : w.mins < best.mins))) best = w;
        });
      });
    }
    return best;
  }

  // the PC's own window (board card lit / atlas "window": {open, open_t, close_t, who}) when it is still current
  function pcWindow(card, nowS) {
    var w = isObj(card) && isObj(card.window) ? card.window : null;
    if (!w || !okN(+w.open_t) || !okN(+w.close_t) || +w.close_t <= nowS) return null;
    var o = et(+w.open_t), z = et(+w.close_t), open = +w.open_t <= nowS;
    return { open: open, day: o.day, a: o.min, z: z.min, who: w.who || '', early: null, mins: open ? (+w.close_t - nowS) / 60 : (+w.open_t - nowS) / 60, pc: true };
  }

  function windowLine(key, nowS, cal, lite) {
    var B = BOTS[key], card = isObj(lite) && isObj(lite.board) ? lite.board[key] : null;
    var w = pcWindow(card, nowS) || nextWindow(nowS, B.parts, cal), today = et(nowS).day;
    if (!w) return { key: key, name: B.name, text: 'No entry window in the next days', sub: B.hours, open: false };
    var who = key === 'atlas' && w.who ? w.who + ' ' : '';
    var text = w.open ? 'Open now: ' + who + 'until ' + hm(w.z) + ' ET (' + inWords(w.mins) + ' left)'
      : 'Next: ' + dayWord(w.day, today) + ' ' + who + hm(w.a) + '-' + hm(w.z) + ' ET (in ' + inWords(w.mins) + ')';
    var sub = B.hours + (B.note ? ' · ' + B.note : '') + (w.early ? ' · early close ' + w.early + ' ET that day' : '') + (w.pc ? ' · from your PC' : '');
    return { key: key, name: B.name, text: text, sub: sub, open: !!w.open, day: w.day };
  }

  // news + early closes + closed days, today and the next `days` days (high / med news, every early close / holiday)
  function notes(evj, nowS, days) {
    if (!isObj(evj) || !Array.isArray(evj.events)) return null;
    var today = et(nowS).day, last = addDays(today, days == null ? 7 : days), out = [];
    evj.events.forEach(function (e) {
      if (!isObj(e) || !e.date || e.date < today || e.date > last) return;
      var shut = e.closed === true || e.kind === 'holiday', early = e.kind === 'early';
      if (!shut && !early && e.impact !== 'high' && e.impact !== 'med') return;
      out.push({ day: e.date, when: dayWord(e.date, today) + (e.time && !shut ? ' ' + e.time + ' ET' : ''), title: String(e.title || e.kind || ''),
                 kind: shut ? 'closed' : early ? 'early' : String(e.impact), today: e.date === today, check: !!e.verify });
    });
    out.sort(function (a, b) { return a.day < b.day ? -1 : a.day > b.day ? 1 : 0; });
    return { items: out.slice(0, 6), updated: evj.updated || null };
  }

  // the PC line, the account rows and their matching live in ../olympus/zeus_core.js (shared with the Zenith + Jarvis home cards)
  var ZC = root.ZEUS_CORE || (typeof require === 'function' ? require('../olympus/zeus_core.js') : null);
  var usd = ZC.usd, ago = ZC.ago, pcLine = ZC.pcLine, acctRow = ZC.acctRow;
  /** a day in pc_off.json = he switched the PC / bot off on purpose: calm words, never "START BOT" (12-24: the red bar told him to start it) */
  function plannedPc(pc, offDays, nowS) {
    if (!pc || !(pc.silent || pc.stopped) || !Array.isArray(offDays)) return pc;
    var day = new Intl.DateTimeFormat('en-CA', { timeZone: 'America/New_York' }).format(new Date(nowS * 1000));
    if (offDays.indexOf(day) < 0) return pc;
    return Object.assign({}, pc, { silent: false, planned: true, level: 'wait', text: 'PC off today (your choice). No trades, nothing to do. The numbers are its last report.' });
  }

  // ZEUS learned: lite.zl (the PC, {d, t, s, p}) vs learned.json (the cloud, {day, t, line, built, proposals}): the newer wins.
  // -> null (neither) or {day, when, rows [{name, text}], ideas, src, old}. Old = the learned day is more than 4 days back.
  function learned(lite, cloud, nowS) {
    var z = isObj(lite) && isObj(lite.zl) && typeof lite.zl.s === 'string' ? lite.zl : null;
    var c = isObj(cloud) && typeof cloud.line === 'string' && cloud.day ? cloud : null;
    if (!z && !c) return null;
    var useZ = z && (!c || (okN(z.t) ? z.t : 0) >= (okN(c.t) ? c.t : 0));
    var day = String(useZ ? z.d : c.day || '');
    var text = useZ ? z.s : String(c.line).replace(/^ZEUS learned [^:]*:\s*/, '');
    var rows = text.split(' \u00b7 ').filter(Boolean).slice(0, 5).map(function (x) {
      var m = /^(\S+)\s+(.*)$/.exec(x); return m ? { name: m[1], text: m[2] } : { name: '', text: x };
    });
    var t = useZ ? z.t : c.t, ideas = useZ ? (okN(z.p) ? z.p : 0) : (okN(c.proposals) ? c.proposals : 0);
    var md = /^(\d{4})-(\d{2})-(\d{2})$/.exec(day);
    var when = md ? MON[+md[2] - 1] + ' ' + (+md[3]) : day;
    var old = md && okN(nowS) ? (nowS - Date.parse(day + 'T22:00:00Z') / 1000) > 4 * 86400 : false;
    // real fill cost per bot (tools/fill_cost.py via learned.json bots[].fills.line, night-atlasfills 2026-11-20)
    var fills = (c && Array.isArray(c.bots) ? c.bots : []).map(function (b) {
      return isObj(b) && isObj(b.fills) && typeof b.fills.line === 'string' && b.fills.line
        ? { name: String(b.name || b.id || ''), text: b.fills.line } : null;
    }).filter(Boolean).slice(0, 4);
    return { day: day, when: when, rows: rows, ideas: ideas, old: !!old, t: okN(t) ? t : null, fills: fills,
             src: useZ ? 'From your PC\'s nightly learning (live feed)' : 'Cloud copy (Claude\'s nightly run' + (c.built ? ', ' + c.built : '') + ')' };
  }

  // no nightly line yet (no feed "zl", no learned.json): a calm placeholder, never a hidden card (polish2 2026-11-19); zeus.html has the same words
  var LEARN_WAIT = ['First nightly report after today\'s close', 'ZEUS looks back over each day\'s trades every night on your PC. Advice only: ZEUS changes nothing.'];
  var API = { BOTS: BOTS, et: et, calendar: calendar, nextWindow: nextWindow, pcWindow: pcWindow, windowLine: windowLine, notes: notes,
              pcLine: pcLine, plannedPc: plannedPc, acctRow: acctRow, usd: usd, ago: ago, inWords: inWords, learned: learned, LEARN_WAIT: LEARN_WAIT };
  root.ZEUS_HUB = API;
  if (typeof module === 'object' && module && module.exports) module.exports = API;
  if (typeof document === 'undefined') return;

  // ------------------------------------------------------------------------------------------------ the page
  var d = document, $ = function (id) { return d.getElementById(id); };
  function el(tag, cls, text) { var e = d.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = String(text); return e; }
  function nowS() { return Math.floor(Date.now() / 1000); }
  function getJSON(u, ms) {
    var ac = typeof AbortController === 'function' ? new AbortController() : null, tm = ac ? setTimeout(function () { ac.abort(); }, ms || 6000) : 0;
    return fetch(u, ac ? { cache: 'no-cache', signal: ac.signal } : { cache: 'no-cache' }).then(function (r) { return r.ok ? r.json() : null; })
      .catch(function () { return null; }).then(function (j) { clearTimeout(tm); return j; });
  }

  // ---- the Accounts view (owner 2026-11-20: "everything: accounts, info ... trades taken and closed, results of it. In a clean manner"):
  // the PC strip, the Live feed (newest entries + exits of every account), one card per account: stage, balance, today's $, $ to pass /
  // payout, the open trade with its live $ at the PC's price, its last 5 trades (../olympus/acct_live.js, from the PC's ext "at")
  var drawn = false, feedSeen = null, liveWas = {};
  function drawFeed(trs, now, lite) {
    var box = $('feed'), ol = $('feedList'), AL = root.ACCT_LIVE;
    if (!box || !ol) return [];
    var ev = AL ? AL.feed(trs, now, 5) : [], seen = {};
    ol.replaceChildren();
    ev.forEach(function (e) {
      var k = e.kind + ':' + e.key + ':' + e.t; seen[k] = 1;
      var li = el('li', 'zs-ev ' + e.kind + (feedSeen && !feedSeen[k] ? ' new' : ''));
      var mid = el('span', 'zs-ev-m'); mid.appendChild(el('b', '', e.name));
      mid.appendChild(el('small', '', e.when + ' · ' + (e.kind === 'exit' ? e.text.replace(/ [+-]?\$[\d,]+/, '').replace(/ \((.*)\)$/, ' · $1') : 'in ' + e.text)));
      li.appendChild(mid);
      li.appendChild(el('span', 'zs-ev-v ' + (e.kind === 'exit' ? (e.cls || '') : 'in'), e.kind === 'exit' ? usd(e.usd, true) : 'IN'));
      ol.appendChild(li);
    });
    feedSeen = seen;
    var t = lite && lite.at && +lite.at.t ? +lite.at.t : lite && +lite.t ? +lite.t : null;
    box.classList.toggle('quiet', !ev.length || !t || now - t > 1800);
    if (!ev.length) ol.appendChild(el('li', 'zs-feed-none', 'No trades in the PC\'s feed yet. Every entry and exit shows here the moment the PC reports it, newest first.'));
    return ev;
  }

  function drawOpen(a, o) {
    var box;
    if (!o) { box = el('div', 'zs-open flat'); box.appendChild(el('b', '', 'No open trade')); a.appendChild(box); return; }
    box = el('div', 'zs-open');
    box.appendChild(el('b', '', 'Open: ' + o.text));
    var lv = el('span', 'zs-live' + (o.live > 0 ? ' pos' : o.live < 0 ? ' neg' : ''), o.live == null ? 'live $ -' : usd(o.live, true));
    box.appendChild(lv);
    var AL = root.ACCT_LIVE;
    var bits = [];
    if (o.s != null) bits.push('stop ' + AL.px(o.s) + (o.risk != null ? ' (' + usd(o.risk) + ')' : ''));
    if (o.tg != null) bits.push('target ' + AL.px(o.tg) + (o.gain != null ? ' (' + usd(o.gain, true) + ')' : ''));
    bits.push('since ' + o.when + (o.price != null ? ' · price ' + AL.px(o.price) : ''));
    box.appendChild(el('small', '', bits.join(' · ')));
    a.appendChild(box);
    return lv;
  }

  // the owner's names (owner 2026-11-18: "Zlarior 50K", "Zlarior 25K #2", "ATLAS 25K"): the plan's short "Zlarior" / "ATLAS" gets its size
  var SIZED = { zlarior: 'Zlarior 50K', atlas: 'ATLAS 25K' };
  function fullName(r) { return /\d\s*K\b/i.test(String(r.name)) ? r.name : SIZED[r.key] || r.name; }

  function drawStrip(pl, rows, data, now) {
    var s = $('pc');
    s.className = 'zs-pc ' + (pl.silent ? 'bad' : 'good');
    s.setAttribute('role', pl.silent ? 'alert' : 'status');
    s.replaceChildren();
    s.appendChild(el('span', 'zs-dot'));
    s.appendChild(el('b', '', pl.text));
    var AL = root.ACCT_LIVE, lite = data && data.lite, trs = [];
    try { trs = AL ? AL.trades(lite, data && data.plan) : []; } catch (e) { trs = []; }
    var ev = drawFeed(trs, now, lite);
    var box = $('accts'); box.replaceChildren();
    rows.forEach(function (r, i) {
      var a = el('article', 'zs-acct' + (drawn ? '' : ' in')); a.setAttribute('data-key', r.key); a.style.setProperty('--i', String(i));
      var top = el('div', 'zs-top');
      top.appendChild(el('h3', '', fullName(r)));
      top.appendChild(el('span', 'zs-chip ' + r.cls, (r.planOnly ? 'PLAN · ' : '') + r.chip));
      a.appendChild(top);
      var mid = el('div', 'zs-mid');
      mid.appendChild(el('span', 'zs-bal', usd(r.balance)));
      mid.appendChild(el('span', 'zs-today' + (r.today > 0 ? ' pos' : r.today < 0 ? ' neg' : ''), r.todayText));
      a.appendChild(mid);
      a.appendChild(el('p', 'zs-goal', r.goal));
      // room = $ before the max-loss floor (the owner's #1 check; day-manual NAV 2026-11-20). r.room comes from zeus_core acctRow (ASKS.md)
      var rm = typeof r.room === 'number' && isFinite(r.room) ? r.room : null;
      if (rm != null && r.cls !== 'failed') a.appendChild(el('p', 'zs-room' + (rm < 500 ? ' low' : ''), usd(rm) + ' room before the floor'));
      var mine = trs.filter(function (x) { return x.key === r.key || x.name === r.name; }), k = mine.length ? mine[0].key : r.key;
      if (AL && !r.planOnly) {
        var o = AL.open(mine, k, lite && lite.price, lite && +lite.t, now), lv = drawOpen(a, o);
        if (lv && o && o.live != null) {
          if (liveWas[r.key] != null && Math.round(liveWas[r.key]) !== Math.round(o.live)) {
            lv.classList.add('flash'); setTimeout(function () { lv.classList.remove('flash'); }, 320);
          }
          liveWas[r.key] = o.live;
        }
        var ls = AL.last(mine, k, 5, now);
        if (ls.length) {
          a.appendChild(el('p', 'zs-trs-h', 'Last ' + (ls.length === 1 ? 'trade' : ls.length + ' trades')));
          var ul = el('ul', 'zs-trs');
          ls.forEach(function (t) {
            var li = el('li', 'zs-tr');
            li.appendChild(el('time', '', t.when));
            li.appendChild(el('span', '', t.text + (t.why ? ' · ' + t.why : '') + (t.r != null ? ' · ' + (t.r > 0 ? '+' : '') + t.r.toFixed(1) + 'R' : '')));
            li.appendChild(el('b', t.cls, usd(t.usd, true)));
            ul.appendChild(li);
          });
          a.appendChild(ul);
        }
      }
      a.appendChild(el('p', 'zs-src', 'Source: ' + r.src));
      box.appendChild(a);
    });
    if (!rows.length) box.appendChild(el('p', 'zs-empty', 'No accounts to show yet: the PC has not reported and the plan file did not load.'));
    drawn = drawn || rows.length > 0;
    return ev;
  }

  function drawToday(lines, nt) {
    var w = $('wins'); w.replaceChildren();
    lines.forEach(function (x) {
      var r = el('div', 'zs-win' + (x.open ? ' open' : '')); r.setAttribute('data-bot', x.key);
      r.appendChild(el('b', '', x.name));
      r.appendChild(el('span', '', x.text));
      r.appendChild(el('small', '', x.sub));
      w.appendChild(r);
    });
    var box = $('notes'), ul = $('noteList'); ul.replaceChildren();
    if (!nt) { box.hidden = true; return; }                     // no calendar published: skip
    box.hidden = false;
    nt.items.forEach(function (n) {
      var li = el('li', 'zs-note ' + n.kind + (n.today ? ' today' : ''));
      li.appendChild(el('b', '', n.when));
      li.appendChild(el('span', '', n.title + (n.check ? ' (check)' : '')));
      ul.appendChild(li);
    });
    if (!nt.items.length) ul.appendChild(el('li', 'zs-note none', 'No big news, holiday or early close in the next 7 days.'));
    $('noteSrc').textContent = 'From the risk calendar (data/news + CME holiday rules)' + (nt.updated ? ', updated ' + nt.updated : '') + '. ZEUS stands aside around news by itself.';
  }

  function drawLearned(L) {
    var sec = $('learned'), box = $('learnBox'); if (!sec || !box) return;
    sec.hidden = false;
    box.replaceChildren();
    if (!L) { box.className = 'zs-learn wait'; box.appendChild(el('p', 'zs-goal', LEARN_WAIT[0])); box.appendChild(el('p', 'zs-src', LEARN_WAIT[1])); return; }
    box.className = 'zs-learn' + (L.old ? ' old' : '');
    box.appendChild(el('p', 'zs-goal', 'Night of ' + L.when + (L.old ? ' (old: the PC has not learned since)' : '')));
    var ul = el('ul');
    L.rows.forEach(function (r) { var li = el('li'); li.appendChild(el('b', '', r.name + ' ')); li.appendChild(d.createTextNode(r.text)); ul.appendChild(li); });
    box.appendChild(ul);
    (L.fills || []).forEach(function (f) { box.appendChild(el('p', 'zs-src', (f.name ? f.name + ': ' : '') + f.text)); });
    if (L.ideas) box.appendChild(el('p', 'zs-idea', L.ideas + ' idea' + (L.ideas === 1 ? '' : 's') + ' for you on the Decide card: a yes only lets Claude test it.'));
    box.appendChild(el('p', 'zs-src', L.src + '. Advice only: ZEUS changed nothing.'));
  }

  var busy = false;
  function load() {
    if (busy) return Promise.resolve();
    busy = true;
    return Promise.all([ZC.fetchAll({ force: true }), getJSON('../pythia/events.json'), getJSON('learned.json'), getJSON('../pc_off.json')])
      .then(function (v) {
        var data = v[0], evj = v[1], lite = data.lite, now = nowS();
        try { drawLearned(learned(lite, v[2], now)); } catch (e) { /* never the page */ }
        var s = ZC.summary(data, now);                               // the Board's pick + the MFFU cards, BLITZ left out (zeus_core.js)
        s.pc = plannedPc(s.pc, v[3] && v[3].days, now);
        var ev = drawStrip(s.pc, s.rows, data, now);
        try { if (root.EDGE_CHIP) root.EDGE_CHIP.update(lite); } catch (e) { /* never the page */ }
        var cal = calendar(evj);
        drawToday([windowLine('lit', now, cal, lite), windowLine('atlas', now, cal, lite)], notes(evj, now, 7));
        $('stamp').textContent = 'Checked ' + new Date(now * 1000).toLocaleTimeString('en-US', { timeZone: 'America/New_York', hour: 'numeric', minute: '2-digit' }) + ' ET'
          + (s.label ? ' · ' + s.label : '');
        root.ZEUS_PAGE.last = { pc: s.pc, rows: s.rows, mode: s.mode, feed: ev };
        root.ZEUS_PAGE.ready = true;
      })
      .then(function () { busy = false; }, function () { busy = false; root.ZEUS_PAGE.ready = true; });
  }

  // Weekly review: shown only when business/week.html exists on this site
  function weekly() {
    var a = $('btnWeek'); if (!a) return;
    fetch(a.getAttribute('href'), { method: 'HEAD', cache: 'no-cache' }).then(function (r) { a.hidden = !r.ok; }, function () { a.hidden = true; });
  }

  root.ZEUS_PAGE = { load: load, last: null, ready: false };
  function start() {
    var rb = $('refresh');
    if (rb) {
      rb.addEventListener('click', function () { rb.classList.remove('spin'); void rb.offsetWidth; rb.classList.add('spin'); load(); });
      rb.addEventListener('animationend', function () { rb.classList.remove('spin'); });
    }
    weekly();
    load();
    setInterval(function () { if (!d.hidden) load(); }, 60000);
    window.addEventListener('pageshow', function (e) { if (e.persisted) load(); });
  }
  if (d.readyState === 'loading') d.addEventListener('DOMContentLoaded', start); else start();
}(typeof window !== 'undefined' ? window : globalThis));
