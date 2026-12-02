/* MARKET BRAIN core (brain-page 2026-12-02, team "Market Brain"): what to expect today, from the 7 hub files
   nq/hubs/<id>.json (dayplan, news, liquidity, twins, intermarket, orderflow, edge) listed in nq/hubs/index.json.
   Pure: view(index, hubs, {now}) -> everything the page draws; say(view) -> 2-3 plain sentences (Jarvis, premarket).
   Never throws on junk; a missing hub = "coming soon"; a hub older than 30 h = stale. Read only: nothing here trades.
   Node: require('./marketcore.js'); browser: window.MarketCore. */
(function (root) {
  'use strict';
  var IDS = ['dayplan', 'news', 'liquidity', 'twins', 'intermarket', 'orderflow', 'edge'];
  var NAMES = { dayplan: 'Day plan', news: 'News', liquidity: 'Liquidity', twins: 'Twin days', intermarket: 'Other markets', orderflow: 'Order flow', edge: 'Edge' };
  var STALE_S = 30 * 3600, MIN_TRIES = 20, BASE = 0.5;

  function isObj(v) { return v != null && typeof v === 'object' && !Array.isArray(v); }
  function num(v) { if (typeof v === 'number') return isFinite(v) ? v : null; if (typeof v === 'string' && /^\s*-?[\d,]*\.?\d+\s*$/.test(v)) { var n = +v.replace(/,/g, ''); return isFinite(n) ? n : null; } return null; }
  function str(v, n) { if (v == null) return ''; if (typeof v !== 'string' && typeof v !== 'number' && typeof v !== 'boolean') return ''; var s = String(v).replace(/\s+/g, ' ').trim(); return s.length > (n || 200) ? s.slice(0, (n || 200) - 1) + '…' : s; }
  function arr(v) { return Array.isArray(v) ? v : []; }

  /** ISO (with or without zone; no zone = ET) / epoch s / epoch ms -> epoch seconds, else null */
  function when(v) {
    var n = num(v); if (n != null) return n > 1e11 ? Math.floor(n / 1000) : n;
    if (typeof v !== 'string' || !/^\d{4}-\d\d-\d\d/.test(v)) return null;
    var s = v.trim();
    if (/^\d{4}-\d\d-\d\d$/.test(s)) s += 'T00:00:00';
    if (!/(Z|[+-]\d\d:?\d\d)$/i.test(s)) { var mo = +s.slice(5, 7); s += (mo >= 4 && mo <= 10) ? '-04:00' : '-05:00'; }   // ET, close enough at the DST edges
    var t = Date.parse(s); return isFinite(t) ? Math.floor(t / 1000) : null;
  }
  function ageText(s) {
    if (s == null) return 'unknown age';
    if (s < 60) return 'just now';
    if (s < 3600) return Math.floor(s / 60) + ' min ago';
    if (s < 86400) return Math.floor(s / 3600) + ' h ago';
    var d = Math.floor(s / 86400); return d + ' day' + (d === 1 ? '' : 's') + ' ago';
  }
  function asofText(v) {
    var t = when(v); if (t == null) return '';
    try { return new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit' }).format(new Date(t * 1000)) + ' ET'; }
    catch (e) { return new Date(t * 1000).toISOString().slice(0, 16).replace('T', ' ') + ' UTC'; }
  }
  function px(v) {
    var n = num(v); if (n == null) return '-';
    var q = Math.round(n * 4) / 4, s = q.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
    return s.replace(/\.00$/, '');
  }
  function prob(v) { var n = num(v); if (n == null) return null; if (n > 1 && n <= 100) n = n / 100; return n < 0 || n > 1 ? null : n; }
  function pct(p) { return Math.round(p * 100) + '%'; }

  // ------------------------------------------------------------------------------------------------ the score: honest, out-of-sample
  function score(s) {
    var o = { ok: false, hits: null, tries: null, rate: null, base: BASE, text: 'no track record yet', what: '', tone: 'none', verdict: 'No past calls scored yet.' };
    if (!isObj(s)) return o;
    var h = num(s.hits), t = num(s.tries);
    o.what = str(s.what, 160);
    var b = prob(s.base != null ? s.base : s.baseline); if (b != null && b > 0 && b < 1) o.base = b;
    if (h == null || t == null || t <= 0 || h < 0 || h > t) return o;
    h = Math.round(h); t = Math.round(t);
    o.ok = true; o.hits = h; o.tries = t; o.rate = h / t;
    o.text = 'right ' + pct(o.rate) + ' of ' + t + ' past call' + (t === 1 ? '' : 's');
    var se = Math.sqrt(o.base * (1 - o.base) / t), edge = o.rate - o.base;
    if (t < MIN_TRIES) { o.tone = 'few'; o.verdict = 'Only ' + t + ' scored call' + (t === 1 ? '' : 's') + ': too few to tell.'; }
    else if (edge > 1.645 * se) { o.tone = 'good'; o.verdict = 'Beats the ' + pct(o.base) + ' baseline (' + pct(o.rate) + ' vs ' + pct(o.base) + ').'; }
    else if (edge > 0) { o.tone = 'meh'; o.verdict = 'A little over the ' + pct(o.base) + ' baseline, but not by enough to trust yet.'; }
    else { o.tone = 'bad'; o.verdict = 'No better than the ' + pct(o.base) + ' baseline: context only.'; }
    return o;
  }

  // ------------------------------------------------------------------------------------------------ bias + range + price, read from the hubs' "today" lists
  function findToday(h, rx) { var r = null; arr(h && h.today).some(function (x) { if (isObj(x) && rx.test(str(x.k, 60))) { r = x; return true; } return false; }); return r; }
  function biasWord(v) {
    var s = str(v, 80).toLowerCase();
    if (/\b(up|long|bull\w*|higher|buy\w*)\b/.test(s)) return 'up';
    if (/\b(down|short|bear\w*|lower|sell\w*)\b/.test(s)) return 'down';
    if (s) return 'flat';
    return null;
  }
  var BIAS_TEXT = { up: 'Bias: up', down: 'Bias: down', flat: 'Bias: no clear side' };
  function bias(hubs, order) {
    var votes = { up: 0, down: 0, flat: 0 }, from = [], lead = null;
    order.forEach(function (id) {
      var h = hubs[id]; if (!h) return;
      var x = findToday(h.raw, /^(day )?bias\b|^lean\b|^direction\b/i); if (!x) return;
      var w = biasWord(x.v); if (!w) return;
      if (id === 'dayplan') lead = { word: w, why: str(x.why, 160), v: str(x.v, 40) };
      var wt = h.score.tone === 'good' ? 2 : 1; votes[w] += wt; from.push(NAMES[id] || id);
    });
    var word = null;
    if (lead) word = lead.word;
    else if (from.length) word = votes.up > votes.down && votes.up > votes.flat ? 'up' : votes.down > votes.up && votes.down > votes.flat ? 'down' : 'flat';
    return { word: word, text: word ? BIAS_TEXT[word] : 'Bias: not in yet', why: lead ? lead.why : (from.length ? 'from ' + from.join(', ') : ''), votes: votes, n: from.length };
  }
  function range(hubs, order) {
    var out = null;
    order.some(function (id) {
      var h = hubs[id]; if (!h) return false;
      var x = findToday(h.raw, /\b(expected )?range\b/i); if (!x) return false;
      out = { text: str(x.v, 60), why: str(x.why, 160), from: NAMES[id] || id }; return true;
    });
    return out;
  }
  function lastPrice(hubs, order) {
    var p = null;
    order.some(function (id) {
      var h = hubs[id]; if (!h) return false;
      var n = num(h.raw.price); if (n == null) n = num(h.raw.last);
      if (n == null) { var x = findToday(h.raw, /^(nq )?(last )?price$|^last$|^nq$|^nq now$/i); if (x) n = num(String(x.v).replace(/[^\d.,-]/g, '')); }
      if (n != null && n > 1000) { p = n; return true; }
      return false;
    });
    return p;
  }

  // ------------------------------------------------------------------------------------------------ the merged levels ladder
  function kindClass(k) {
    var s = str(k, 40).toLowerCase();
    if (/news|event|risk|stop|invalid/.test(s)) return 'risk';
    if (/vwap|poc|value|open|mid|magnet|balance|fair/.test(s)) return 'magnet';
    if (/twin|stat|range|band|move|atr/.test(s)) return 'stat';
    if (/liq|pool|eq[hl]|high|low|sweep|pd[hlc]|pw[hl]|on[hl]|asia|london/.test(s)) return 'liq';
    return 'other';
  }
  function levels(hubs, order, price, maxSide) {
    var all = [];
    order.forEach(function (id) {
      var h = hubs[id]; if (!h) return;
      arr(h.raw.levels).forEach(function (l) {
        if (!isObj(l)) return;
        var p = num(l.price); if (p == null || p <= 0) return;
        var pt = prob(l.p_touch);
        all.push({ price: p, priceText: px(p), name: str(l.name, 40) || 'level', kind: str(l.kind, 24), cls: kindClass(l.kind || l.name),
          p: pt, pText: pt == null ? '' : pct(pt), hub: id, hubName: NAMES[id] || id, stale: h.stale });
      });
    });
    // same price (within a quarter point) and same name from two hubs: keep one, note both
    all.sort(function (a, b) { return b.price - a.price || (b.p || 0) - (a.p || 0); });
    var merged = [];
    all.forEach(function (l) {
      var m = merged.filter(function (x) { return Math.abs(x.price - l.price) < 0.26 && x.name.toLowerCase() === l.name.toLowerCase(); })[0];
      if (m) { if (m.hubName.indexOf(l.hubName) < 0) m.hubName += ' + ' + l.hubName; if (l.p != null && (m.p == null || l.p > m.p)) { m.p = l.p; m.pText = l.pText; } return; }
      merged.push(l);
    });
    var ref = price;
    if (ref == null && merged.length) { var ps = merged.map(function (x) { return x.price; }); ref = (Math.max.apply(null, ps) + Math.min.apply(null, ps)) / 2; }
    var above = merged.filter(function (x) { return x.price >= ref; }), below = merged.filter(function (x) { return x.price < ref; });
    above = above.slice(Math.max(0, above.length - maxSide));   // the nearest ones above (list is high -> low)
    below = below.slice(0, maxSide);
    above.concat(below).forEach(function (x) { x.dist = ref == null ? null : x.price - ref; x.distText = x.dist == null ? '' : (x.dist >= 0 ? '+' : '') + px(x.dist) + ' pts'; x.side = x.price >= ref ? 'above' : 'below'; });
    return { ok: merged.length > 0, price: price, priceText: price == null ? '' : px(price), ref: ref, above: above, below: below, total: merged.length, shown: above.length + below.length };
  }

  // ------------------------------------------------------------------------------------------------ one hub -> one card
  function card(id, raw, now) {
    var c = { id: id, title: NAMES[id] || str(id, 30), state: 'missing', headline: 'Coming soon: this part of the brain is still being built.', today: [], stats: [],
      score: score(null), age: null, ageText: '', asofText: '', stale: false, method: '', src: '', raw: null };
    if (!isObj(raw)) return c;
    c.raw = raw;
    c.title = str(raw.title, 40) || c.title;
    var t = when(raw.asof); c.age = t == null ? null : Math.max(0, now - t);
    c.ageText = ageText(c.age); c.asofText = asofText(raw.asof);
    c.stale = c.age == null || c.age > STALE_S;
    c.state = c.stale ? 'stale' : 'ok';
    c.headline = str(raw.headline, 220) || 'No headline in the file.';
    c.today = arr(raw.today).filter(isObj).slice(0, 8).map(function (x) { return { k: str(x.k, 40), v: str(x.v, 60), why: str(x.why, 160) }; }).filter(function (x) { return x.k || x.v; });
    c.stats = arr(raw.stats).filter(isObj).slice(0, 6).map(function (x) { var n = num(x.n); return { k: str(x.k, 50), v: str(x.v, 40), n: n, nText: n == null ? '' : 'n = ' + Math.round(n) }; }).filter(function (x) { return x.k || x.v; });
    c.score = score(raw.score);
    c.method = str(raw.method, 200); c.src = str(raw.src, 80);
    return c;
  }

  // ------------------------------------------------------------------------------------------------ the whole page
  function view(index, hubs, opts) {
    opts = opts || {};
    var now = num(opts.now) || Math.floor(Date.now() / 1000);
    var order = isObj(index) ? arr(index.hubs).map(function (x) { return str(x, 24); }).filter(function (x) { return /^[a-z0-9_]+$/.test(x); }) : [];
    IDS.forEach(function (id) { if (order.indexOf(id) < 0) order.push(id); });
    order = order.slice(0, 12);
    hubs = isObj(hubs) ? hubs : {};
    var cards = order.map(function (id) { return card(id, hubs[id], now); });
    var live = {};
    cards.forEach(function (c) { if (c.raw) live[c.id] = c; });
    var fresh = {};                                                      // the headline / bias / range lean on fresh hubs first, stale ones only if nothing fresh says it
    cards.forEach(function (c) { if (c.raw && !c.stale) fresh[c.id] = c; });
    var pick = Object.keys(fresh).length ? fresh : live;
    var b = bias(pick, order), r = range(pick, order) || range(live, order), price = lastPrice(live, order);
    var ready = cards.filter(function (c) { return c.state === 'ok'; }).length, have = Object.keys(live).length;
    var lead = order.map(function (id) { return pick[id]; }).filter(Boolean)[0];
    var headline = !have ? 'The Market Brain has no hub reports yet.' : lead.headline;
    var trusted = cards.filter(function (c) { return c.score.tone === 'good'; }).sort(function (a, b2) { return (b2.score.rate - b2.score.base) - (a.score.rate - a.score.base); });
    var scored = cards.filter(function (c) { return c.score.ok; });
    return {
      now: now, ids: order, cards: cards, have: have, ready: ready, total: order.length,
      headline: headline, headFrom: lead ? lead.title : '', bias: b, range: r,
      levels: levels(live, order, price, opts.maxSide || 7),
      honest: { rows: cards.map(function (c) { return { id: c.id, title: c.title, state: c.state, score: c.score }; }),
        trusted: trusted.map(function (c) { return c.title; }), scored: scored.length,
        say: !scored.length ? 'No hub has a scored track record yet, so treat everything here as context.'
          : trusted.length ? trusted.length + ' of ' + scored.length + ' scored hub' + (scored.length === 1 ? '' : 's') + (trusted.length === 1 ? ' beats its' : ' beat their') + ' baseline out of sample: ' + trusted.map(function (c) { return c.title; }).join(', ') + '.'
          : 'None of the ' + scored.length + ' scored hub' + (scored.length === 1 ? '' : 's') + ' beats its baseline yet: context only, never a reason to trade.' },
      stateText: have ? ready + ' of ' + order.length + ' hubs fresh' + (have > ready ? ', ' + (have - ready) + ' old' : '') + (order.length > have ? ', ' + (order.length - have) + ' coming soon' : '') : 'all ' + order.length + ' hubs coming soon'
    };
  }

  /** 2-3 plain sentences for Jarvis / the premarket brief */
  function say(v) {
    if (!v || !v.have) return 'The Market Brain has nothing yet: its hubs are still being built.';
    var s = [v.headline.replace(/\s*$/, '').replace(/([^.!?])$/, '$1.')];
    var b = v.bias.word ? (v.bias.word === 'flat' ? 'No clear side today' : 'Bias ' + v.bias.word) : '';
    var r = v.range ? 'expected range ' + v.range.text : '';
    if (b || r) s.push((b ? b + (r ? ', ' + r : '') : r.charAt(0).toUpperCase() + r.slice(1)) + '.');
    s.push(v.honest.trusted.length ? 'Most trusted: ' + v.honest.trusted[0] + ' (' + v.cards.filter(function (c) { return c.title === v.honest.trusted[0]; })[0].score.text + ').'
      : v.honest.scored ? 'No hub beats its baseline yet, so it is context, not a signal.' : 'No track record yet, so it is context, not a signal.');
    return s.join(' ');
  }

  var api = { IDS: IDS, NAMES: NAMES, STALE_S: STALE_S, when: when, ageText: ageText, asofText: asofText, px: px, prob: prob, score: score, biasWord: biasWord, kindClass: kindClass, card: card, view: view, say: say };
  if (typeof module === 'object' && module.exports) module.exports = api;
  if (root) root.MarketCore = api;
})(typeof window !== 'undefined' ? window : typeof globalThis !== 'undefined' ? globalThis : this);
