// DRAWS HUB core (day-dolhub 2026-12-01; owner: "a massive engine/hub for draw on liquidity"): where NQ wants to go (the pools above and
// below price with their learned chance), do draw-based exits beat what the bots run live, and which pools get hit. Reads ONE published
// file, nq/dol_hub.json (copied in by the lead from the research; a "sample": true file ships so the page works before that). Pure
// functions; classic script (window.DOL) + CommonJS for node tests (tests/test_nq_dol.py). Paper research only: nothing here trades.
//
// dol_hub.json (v 1; every part optional, a missing part renders "not in the file yet", never a made-up number):
//   {v, asof (ISO), sample (bool),
//    variants: [{id, name, bot (LIT|ATLAS|BLITZ), plain, h1_pm ($/month Jan-Jun 2026), h2_pm (Jul-Nov 2026), y5_pm (2021-25), pf, dd ($),
//                tpw (trades/week), pass_25k (true/false, or {h1,h2,y5}), verdict}],   the bot's live exit is id <bot>_live (or live_id below)
//    live_vs_best: {LIT: {live_pm, best_id, best_pm, live_id?}, ...},
//    draw_stats: {risk_usd?, by_pool_type: [{type, hit_rate (0-1 or %), avg_R, n}], by_clear: [{clear, ...}], by_tier: [{tier, ...}]},
//    latest_map: {asof, price, pools: [{type, side (buy|sell), price, dist_pts, prob (0-1 or %), tier, clear, swept?}]}}
(function (root) {
  'use strict';
  var PERIODS = [['h1', 'Jan-Jun 2026'], ['h2', 'Jul-Nov 2026'], ['y5', '2021-25']];
  var BOTS = { LIT: 'LIT · Zlarior', ATLAS: 'ATLAS', BLITZ: 'BLITZ' };
  var TYPES = { rnd: 'Round number', fvg1h: '1h fair value gap', fvg4h: '4h fair value gap', nyl: 'New York low', nyh: 'New York high', swl: 'Old swing low', swh: 'Old swing high', eq: 'Equal highs/lows', eqh_: 'Equal highs', or: 'Opening range', pd: 'Prior day high/low', pw: 'Prior week high/low', sess: 'Session high/low', sw: 'Old swing', asl: 'Asia low', ash: 'Asia high', lnl: 'London low', lnh: 'London high', orh: 'Opening range high', orl: 'Opening range low', pwh_: 'Prior week high', 
    pdh: 'Previous day high', pdl: 'Previous day low', pwh: 'Previous week high', pwl: 'Previous week low', pmh: 'Previous month high', pml: 'Previous month low',
    onh: 'Overnight high', onl: 'Overnight low', asia_high: 'Asia high', asia_low: 'Asia low', london_high: 'London high', london_low: 'London low',
    eqh: 'Equal highs', eql: 'Equal lows', swing_high: 'Swing high', swing_low: 'Swing low', fvg: 'Price gap (FVG)', ny_open: 'NY open'
  };
  var MAX_POOLS = 40, OLD_S = 3 * 86400;

  var isObj = function (x) { return !!x && typeof x === 'object' && !Array.isArray(x); };
  var arr = function (x) { return Array.isArray(x) ? x : []; };
  var num = function (v) { return typeof v === 'number' && isFinite(v) ? v : (typeof v === 'string' && v.trim() !== '' && isFinite(+v) ? +v : null); };
  var str = function (v, max) { return v == null ? '' : String(v).slice(0, max || 160); };
  function usd(v, sign) {
    var n = num(v); if (n == null) return '-';
    var a = Math.round(Math.abs(n)).toLocaleString('en-US');
    return (n < 0 ? '-$' : (sign && n > 0 ? '+$' : '$')) + a;
  }
  /** a chance / hit rate as 0..1: 0.62 and 62 both mean 62 %; junk -> null */
  function prob(v) { var n = num(v); if (n == null || n < 0) return null; if (n > 1) n = n / 100; return n > 1 ? 1 : n; }
  function pctText(p) { return p == null ? '-' : Math.round(p * 100) + '%'; }
  function rText(v) { var n = num(v); if (n == null) return '-'; var r = Math.round(n * 100) / 100; return (r > 0 ? '+' : r < 0 ? '-' : '') + Math.abs(r).toFixed(2) + 'R'; }
  /** an NQ price: thousands commas, quarter ticks kept (21642.25), whole numbers without decimals */
  function px(v) {
    var n = num(v); if (n == null) return '-';
    var r = Math.round(n * 4) / 4, whole = Math.floor(Math.abs(r)), frac = Math.abs(r) - whole;
    return (r < 0 ? '-' : '') + whole.toLocaleString('en-US') + (frac ? '.' + String(Math.round(frac * 100)).padStart(2, '0') : '');
  }
  function pts(v) { var n = num(v); if (n == null) return '-'; var r = Math.round(Math.abs(n) * 4) / 4; return (r % 1 ? r.toFixed(2) : String(r)) + ' pts'; }
  function typeName(t) {
    var k = str(t, 40).toLowerCase().trim(); if (!k) return 'Pool';
    if (TYPES[k]) return TYPES[k];
    var s = k.replace(/[_-]+/g, ' '); return s.charAt(0).toUpperCase() + s.slice(1);
  }
  function tierName(t) {
    if (t == null || t === '') return '';
    if (num(t) != null) return 'tier ' + num(t);
    var s = str(t, 20).toLowerCase(); return s + ' draw';
  }
  function isClear(v) { return v === true || v === 1 || /^(1|y|yes|true|clear)$/i.test(str(v, 10)); }
  function ageText(s) {
    if (s == null) return 'unknown age';
    if (s < 60) return 'just now';
    if (s < 3600) return Math.floor(s / 60) + ' min ago';
    if (s < 86400) return Math.floor(s / 3600) + ' h ago';
    var d = Math.floor(s / 86400); return d + ' day' + (d === 1 ? '' : 's') + ' ago';
  }
  /** ISO / epoch seconds / epoch ms -> epoch seconds, else null */
  function when(v) {
    var n = num(v); if (n != null) return n > 1e11 ? Math.floor(n / 1000) : n;
    if (typeof v !== 'string' || !v) return null;
    var t = Date.parse(v); return isFinite(t) ? Math.floor(t / 1000) : null;
  }
  function asofText(v) {
    var t = when(v); if (t == null) return '';
    try {
      return new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit' }).format(new Date(t * 1000)) + ' ET';
    } catch (e) { return new Date(t * 1000).toISOString().slice(0, 16).replace('T', ' ') + ' UTC'; }
  }

  // ------------------------------------------------------------------------------------------------ 1. the ladder
  function side(p, price) {
    var s = str(p.side, 12).toLowerCase();
    if (/^(buy|bsl|above|high|up)/.test(s)) return 'buy';
    if (/^(sell|ssl|below|low|down)/.test(s)) return 'sell';
    return price != null && num(p.price) < price ? 'sell' : 'buy';
  }
  /** lay the pools on a vertical ladder `opts.height` tall (grown so every row keeps a 44+ px tap), current price in the middle */
  function ladder(map, opts) {
    opts = opts || {};
    var gap = Math.max(44, num(opts.gap) || 48), m = isObj(map) ? map : null, P = m ? num(m.price) : null;
    var out = { ok: false, price: P, priceText: px(P), pools: [], height: 0, mid: 0, star: null, lean: null, say: '' };
    if (!m) { out.say = 'No pool map in the file yet.'; return out; }
    var pools = arr(m.pools).filter(function (p) { return isObj(p) && num(p.price) != null; }).slice(0, MAX_POOLS).map(function (p, i) {
      var pr = num(p.price), sd = side(p, P), d = num(p.dist_pts), ch = prob(p.prob);
      if (d == null && P != null) d = Math.abs(pr - P);
      var swept = p.swept === true || /^swept$/i.test(str(p.status, 10));
      return { i: i, type: str(p.type, 40), typeText: typeName(p.type), side: sd, sideText: sd === 'buy' ? 'buy-side (above)' : 'sell-side (below)',
        price: pr, priceText: px(pr), dist: d == null ? null : Math.abs(d), distText: d == null ? '-' : pts(d) + (sd === 'buy' ? ' above' : ' below'),
        prob: ch, probText: ch == null ? 'not scored' : pctText(ch), tier: p.tier == null ? '' : str(p.tier, 20), tierText: tierName(p.tier),
        clear: isClear(p.clear), swept: swept, weak: ch == null || ch < 0.15, dim: swept || ch == null || ch < 0.15, star: false, fill: ch == null ? 0.04 : Math.max(0.04, ch), y: 0 };
    });
    if (!pools.length) { out.say = P == null ? 'No pool map in the file yet.' : 'No pools on the map right now.'; out.ok = P != null; out.height = P == null ? 0 : 2 * gap; out.mid = gap; return out; }
    if (P == null) {   // no price: the side the file names, the middle of the pools as "price"
      var ps = pools.map(function (p) { return p.price; }).sort(function (a, b) { return a - b; });
      P = ps[Math.floor(ps.length / 2)]; out.price = null; out.priceText = 'price not in the file';
    }
    var live = pools.filter(function (p) { return !p.swept && p.prob != null; });
    var mw = isObj(m && m.market_wants) ? m.market_wants : null, mwp = mw ? num(mw.price) : null;   // research: the pool with the highest chance x distance
    var want = mwp == null ? null : live.filter(function (p) { return p.price != null && Math.abs(p.price - mwp) < 0.13; })[0] || null;
    if (want) { want.star = true; out.star = want; out.wants = true; }
    else if (live.length) {
      var best = live.slice().sort(function (a, b) { return b.prob - a.prob || (a.dist == null ? 1e9 : a.dist) - (b.dist == null ? 1e9 : b.dist); })[0];
      best.star = true; out.star = best;
    }
    var up = 0, dn = 0; live.forEach(function (p) { if (p.side === 'buy') up += p.prob; else dn += p.prob; });
    out.lean = { up: up, down: dn, word: up > dn * 1.15 ? 'up' : dn > up * 1.15 ? 'down' : 'two-sided' };
    // positions: buy-side above the middle line, sell-side below, by price; rows pushed apart to keep 44+ px taps
    var above = pools.filter(function (p) { return p.side === 'buy'; }), below = pools.filter(function (p) { return p.side === 'sell'; });
    var nMax = Math.max(above.length, below.length, 1);
    var H = Math.max(num(opts.height) || 640, 2 * (nMax * gap + gap)), mid = H / 2, half = mid - gap;
    var span = 0; pools.forEach(function (p) { span = Math.max(span, Math.abs(p.price - P)); }); span = span * 1.05 || 1;
    function place(group, lo, hi, dir) {   // square-root distance: the near pools (the ones that matter) get the room
      group.forEach(function (p) { var f = Math.sqrt(Math.min(1, Math.abs(p.price - P) / span)); p.y = mid + dir * (gap + f * (half - gap / 2)); });
      group.sort(function (a, b) { return a.y - b.y; });
      for (var i = 0; i < group.length; i++) group[i].y = Math.max(group[i].y, i ? group[i - 1].y + gap : lo);
      for (var j = group.length - 1; j >= 0; j--) group[j].y = Math.min(group[j].y, j < group.length - 1 ? group[j + 1].y - gap : hi);
      group.forEach(function (p) { p.y = Math.round(p.y); });
    }
    place(above, gap / 2, mid - gap, -1);
    place(below, mid + gap, H - gap / 2, 1);
    out.pools = above.concat(below);   // top to bottom
    out.height = Math.round(H); out.mid = Math.round(mid); out.ok = true;
    var s = out.star;
    out.say = s && out.wants ? 'Where NQ wants to go: ' + s.typeText + ' at ' + s.priceText + ' (' + s.probText + ' chance), ' + s.distText + '.'
      : s ? 'Most likely draw: ' + s.typeText + ' at ' + s.priceText + ' (' + s.probText + '), ' + s.distText + '.' : 'No pool has a learned chance yet.';
    out.leanSay = out.lean.word === 'up' ? 'Leaning up: more chance sits above price.' : out.lean.word === 'down' ? 'Leaning down: more chance sits below price.' : 'Two-sided: about as much chance above as below.';
    return out;
  }
  /** the words for one tapped pool */
  function poolText(p) {
    if (!p) return '';
    var bits = [p.typeText + ' · ' + p.sideText, 'Price ' + p.priceText + ' · ' + p.distText, 'Chance it gets hit: ' + p.probText];
    var tags = [];
    if (p.tierText) tags.push(p.tierText);
    if (p.clear) tags.push('clear path (nothing in the way)');
    if (p.swept) tags.push('already swept');
    else if (p.weak) tags.push('weak');
    if (p.star) tags.push('the most likely draw');
    if (tags.length) bits.push(tags.join(' · '));
    return bits;
  }

  // ------------------------------------------------------------------------------------------------ 2. do draws work?
  function variant(v) {
    var o = { id: str(v.id, 60), name: str(v.name, 80) || str(v.id, 60), bot: str(v.bot, 12).toUpperCase(), plain: str(v.plain, 220), verdict: str(v.verdict, 220),
      pf: num(v.pf), dd: num(v.dd), tpw: num(v.tpw), pm: {} };
    PERIODS.forEach(function (k) { o.pm[k[0]] = num(v[k[0] + '_pm']); });
    var ps = v.pass_25k;
    o.pass = {};
    PERIODS.forEach(function (k) { o.pass[k[0]] = isObj(ps) ? (ps[k[0]] == null ? null : !!ps[k[0]] && ps[k[0]] !== 'no') : null; });
    o.passAll = isObj(ps) ? null : (ps == null ? null : (ps === true || /^(1|y|yes|pass|true)$/i.test(str(ps, 8))));
    o.badge = o.passAll == null ? (isObj(ps) ? (PERIODS.every(function (k) { return o.pass[k[0]] === true; }) ? 'PASS' : 'NO') : '') : (o.passAll ? 'PASS' : 'NO');
    o.pfText = o.pf == null ? '-' : (o.pf >= 50 ? 'no loss' : o.pf.toFixed(2));
    o.ddText = o.dd == null ? '-' : usd(-Math.abs(o.dd));
    o.tpwText = o.tpw == null ? '-' : (Math.round(o.tpw * 10) / 10) + '/wk';
    o.pmText = {}; PERIODS.forEach(function (k) { o.pmText[k[0]] = o.pm[k[0]] == null ? '-' : usd(o.pm[k[0]], true) + '/mo'; });
    return o;
  }
  function results(hub) {
    var vs = arr(hub && hub.variants).filter(isObj).map(variant), lvb = isObj(hub && hub.live_vs_best) ? hub.live_vs_best : {};
    var names = []; Object.keys(lvb).forEach(function (b) { names.push(b.toUpperCase()); });
    vs.forEach(function (v) { if (v.bot && names.indexOf(v.bot) < 0) names.push(v.bot); });
    return names.map(function (bot) {
      var L = isObj(lvb[bot]) ? lvb[bot] : (isObj(lvb[bot.toLowerCase()]) ? lvb[bot.toLowerCase()] : {});
      var mine = vs.filter(function (v) { return v.bot === bot; });
      var liveId = str(L.live_id, 60);
      var live = mine.filter(function (v) { return liveId ? v.id === liveId : /(^|_)live$/i.test(v.id); })[0] || null;
      var best = mine.filter(function (v) { return v.id && v.id === str(L.best_id, 60); })[0] || null;
      var draws = mine.filter(function (v) { return v !== live; });
      if (!best && draws.length) best = draws.slice().sort(function (a, b) { return (b.pm.h1 == null ? -1e12 : b.pm.h1) - (a.pm.h1 == null ? -1e12 : a.pm.h1); })[0];
      var livePm = num(L.live_pm), bestPm = num(L.best_pm);
      if (livePm == null && live) livePm = live.pm.h1;
      if (bestPm == null && best) bestPm = best.pm.h1;
      var known = 0, wins = 0;
      var periods = PERIODS.map(function (k) {
        var a = live ? live.pm[k[0]] : (k[0] === 'h1' ? livePm : null), b = best ? best.pm[k[0]] : (k[0] === 'h1' ? bestPm : null);
        var better = a == null || b == null ? null : (b > a ? 'draw' : 'live');
        if (better) { known++; if (better === 'draw') wins++; }
        return { key: k[0], label: k[1], live: a, liveText: a == null ? '-' : usd(a, true), best: b, bestText: b == null ? '-' : usd(b, true), better: better,
          pass: best ? (best.pass[k[0]] == null ? best.passAll : best.pass[k[0]]) : null };
      });
      var say;
      if (!best) say = 'No draw-based exit tested for ' + bot + ' yet.';
      else if (!known) say = 'Not enough numbers to compare yet.';
      else if (wins === known && known >= 2) say = 'Draw exit beat live in all ' + known + ' periods: worth a full proof test before any change.';
      else if (wins === known) say = 'Draw exit beat live in the one period we have: not proof yet.';
      else if (!wins) say = 'No: the live exit beat the best draw exit in every period. Live stays.';
      else say = 'Mixed: the draw exit won ' + wins + ' of ' + known + ' periods. Not proof; live stays.';
      var delta = livePm != null && bestPm != null ? bestPm - livePm : null;
      return { bot: bot, name: BOTS[bot] || bot, livePm: livePm, livePmText: livePm == null ? '-' : usd(livePm, true) + '/mo', bestPm: bestPm,
        bestPmText: bestPm == null ? '-' : usd(bestPm, true) + '/mo', delta: delta, deltaText: delta == null ? '' : (delta >= 0 ? usd(delta, true) : usd(delta)) + '/mo',
        best: best, live: live, periods: periods, wins: wins, known: known, say: say, verdict: best && best.verdict ? best.verdict : '',
        variants: draws, liveName: live ? live.name : 'Live exit' };
    });
  }

  // ------------------------------------------------------------------------------------------------ 3. what gets hit
  function statRows(list, key, label) {
    return arr(list).filter(isObj).slice(0, 30).map(function (r) {
      var h = prob(r.hit_rate), R = num(r.avg_R), n = num(r.n);
      return { label: label(r[key]), hit: h, hitText: pctText(h), fill: h == null ? 0 : h, avgR: R, avgRText: rText(R), n: n == null ? null : Math.round(n),
        nText: n == null ? '' : Math.round(n).toLocaleString('en-US') + ' pools', tone: R == null ? 'grey' : R > 0 ? 'mint' : R < 0 ? 'red' : 'grey' };
    }).sort(function (a, b) { return (b.hit == null ? -1 : b.hit) - (a.hit == null ? -1 : a.hit); });
  }
  function stats(hub) {
    var d = isObj(hub && hub.draw_stats) ? hub.draw_stats : {}, risk = num(d.risk_usd);
    var groups = [
      { id: 'type', title: 'By pool type', rows: statRows(d.by_pool_type, 'type', typeName) },
      { id: 'clear', title: 'Clear path or not', rows: statRows(d.by_clear, 'clear', function (c) { return isClear(c) ? 'Clear path' : 'Something in the way'; }) },
      { id: 'tier', title: 'By draw tier', rows: statRows(d.by_tier, 'tier', function (t) { var s = tierName(t); return s ? s.charAt(0).toUpperCase() + s.slice(1) : 'No tier'; }) }
    ];
    groups.forEach(function (g) {
      g.rows.forEach(function (r) { r.usdText = risk != null && r.avgR != null ? usd(r.avgR * risk, true) + ' a trade at ' + usd(risk) + ' risk' : ''; });
      g.say = g.rows.length ? '' : 'Not in the file yet.';
    });
    return { risk: risk, groups: groups };
  }

  // ------------------------------------------------------------------------------------------------ the whole page
  function view(hub, opts) {
    opts = opts || {};
    var now = num(opts.now) || Math.floor(Date.now() / 1000), ok = isObj(hub);
    var t = ok ? when(hub.asof) : null, age = t == null ? null : Math.max(0, now - t);
    var map = ok && isObj(hub.latest_map) ? hub.latest_map : null, mt = map ? when(map.asof) : null;
    var lad = ladder(map, opts);
    return {
      ok: ok, sample: ok && hub.sample === true, asof: ok ? str(hub.asof, 40) : '', asofText: ok ? asofText(hub.asof) : '', age: age, ageText: ageText(age),
      old: age == null || age > OLD_S, mapAge: mt == null ? null : Math.max(0, now - mt), mapAsofText: map ? asofText(map.asof) : '',
      ladder: lad, results: ok ? results(hub) : [], stats: stats(ok ? hub : null),
      say: !ok ? 'No draw research on the site yet.' : lad.say
    };
  }

  var api = { PERIODS: PERIODS, num: num, usd: usd, prob: prob, pctText: pctText, rText: rText, px: px, pts: pts, typeName: typeName, tierName: tierName,
    isClear: isClear, ageText: ageText, when: when, asofText: asofText, ladder: ladder, poolText: poolText, results: results, stats: stats, view: view };
  if (typeof module === 'object' && module.exports) module.exports = api;
  else root.DOL = api;
})(typeof window !== 'undefined' ? window : this);
