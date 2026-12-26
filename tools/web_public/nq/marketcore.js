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
  var MO3 = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  function dayShort(iso) { var m = /^(\d{4})-(\d\d)-(\d\d)$/.exec(String(iso || '')); return m && MO3[+m[2] - 1] ? MO3[+m[2] - 1] + ' ' + +m[3] : String(iso || ''); }
  /** the hub files' shorthand in plain words (q-charts 12-26): dates a person reads, points and one MNQ spelled out, no test jargon */
  function plain(t) {
    return String(t || '').replace(/^Latest data is \d{4}-\d\d-\d\d \(no newer bars here\)\.\s*/, '')
      .replace(/\b(\d{4})-(\d\d)-(\d\d)(?![\d-])/g, function (d) { return dayShort(d); })
      .replace(/\b(Mon|Tue|Wed|Thu|Fri) (\d{1,2}) (Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec) NY:/g, '$1 $3 $2, New York hours:')
      .replace(/a ~(\d+)-pt day \(\$([\d,]+)\/MNQ\)/g, 'about $1 points from high to low ($$$2 for one MNQ)').replace(/\/MNQ/g, ' for one MNQ')
      .replace(/(\d+)% the overnight high gets taken, (\d+)% the low, gap fill (\d+)%/, 'overnight high reached $1% of the time, overnight low $2%, gap filled $3%')
      .replace(/which side goes first and trend-vs-rotation have no edge \(coin flip\)/, 'which side goes first is a coin flip')
      .replace(/~(?=\d)/g, 'about ').replace(/\bpts\b/g, 'points').replace(/(\d)-pt\b/g, '$1-point')
      .replace(/ \(pinball, out-of-sample\)/g, ' on days it had not seen').replace(/model Brier \+(\d+)% better \(out-of-sample\)/g, 'this guess is $1% sharper, on days it had not seen')
      .replace(/model did not beat the base rate in every span/g, 'no better than the usual rate').replace(/\bRTH\b/g, 'day session')
      .replace(/\bNY day session\b/g, 'New York session').replace(/\bday session days\b/g, 'day sessions').replace(/\bPDH\b/g, 'Prior-day high').replace(/\bPDL\b/g, 'Prior-day low')
      .replace(/ for it in the repo\b| in the repo calendar\b| in the repo\b/g, ' on file').replace(/^Next up: FOMC minutes/, 'Next up: Fed minutes, ').replace(/minutes,  /, 'minutes, ').replace(/middle half (\d+)-(\d+)/g, 'half of all days land between $1 and $2');
  }
  function noLean(s) {   // "Dealers lean lower ... 49%, ... the other way at 48%" is no lean at all: under 5 points apart, say so
    var m = /^Dealers lean \w+: ([\d,.]+) \(([^)]*)\) is the most likely visit at (\d+)%, ([\d,.]+) the other way at (\d+)%\. /.exec(s);
    return m && Math.abs(m[3] - m[5]) < 5 ? 'No side stands out: ' + m[3] + '% to reach ' + m[1] + ' (' + m[2] + '), ' + m[5] + '% to reach ' + m[4] + '. ' + s.slice(m[0].length) : s;
  }
  function plainStr(v, n) { var s = noLean(plain(str(v, 2000))); if (s.length <= n) return s; var c = s.slice(0, n), e = Math.max(c.lastIndexOf('. '), c.lastIndexOf('; ')); return e > n * 0.45 ? c.slice(0, e) + '.' : c.slice(0, c.lastIndexOf(' ')) + '…'; }

  /** ISO (with or without zone; no zone = ET) / epoch s / epoch ms -> epoch seconds, else null */
  function when(v) {
    var n = num(v); if (n != null) return n > 1e11 ? Math.floor(n / 1000) : n;
    if (typeof v !== 'string' || !/^\d{4}-\d\d-\d\d/.test(v)) return null;
    var s = v.trim().replace(/\s*ET$/, '');                                          // two hubs write "2026-12-23T21:41 ET"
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
      out = { text: plainStr(x.v, 80), why: plainStr(x.why, 160), from: NAMES[id] || id }; return true;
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
        all.push({ price: p, priceText: px(p), name: plain(str(l.name, 40)).replace(/^day session close \(gap-fill level\)$/, 'day close, the gap to fill') || 'level', kind: str(l.kind, 24), cls: kindClass(l.kind || l.name),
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
    above.concat(below).forEach(function (x) { x.dist = ref == null ? null : x.price - ref; x.distText = x.dist == null ? '' : (x.dist >= 0 ? '+' : '') + px(x.dist) + ' points'; x.side = x.price >= ref ? 'above' : 'below'; });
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
    c.headline = plainStr(raw.headline, 260) || 'No headline in the file.';
    c.today = arr(raw.today).filter(isObj).slice(0, 8).map(function (x) { return { k: plainStr(x.k, 60), v: plainStr(x.v, 80), why: plainStr(x.why, 180) }; }).filter(function (x) { return x.k || x.v; });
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

  // ================================================================================================ LIVE (brain-live 2026-12-02)
  // The brain during the session, from what the phone already gets: the PC status post (price + its time t, via NQ_FEED) and, when
  // the page has it, the PC's 5-minute bars post (nqbars.js unpack: [[t, o, h, l, c], ...]). The status post has NO day high / low,
  // so the high / low come from the bars, else from the prices this phone has seen (track(); labelled "seen": it can miss spikes).
  // Pure like the rest: live(view, tick, trk, {now}) -> everything the "Brain now" strip and the market page draw.
  var MNQ_USD = 2, FEED_OK_S = 20 * 60, RTH_A = 570, RTH_B = 960, LON_A = 120, LON_B = 480, DAY_A = 120, DAY_B = 960, SES_START = 1080;
  var DOW = { Sun: 0, Mon: 1, Tue: 2, Wed: 3, Thu: 4, Fri: 5, Sat: 6 };

  function pad2(n) { return (n < 10 ? '0' : '') + n; }
  function addDays(iso, k) { var d = new Date(Date.UTC(+iso.slice(0, 4), +iso.slice(5, 7) - 1, +iso.slice(8, 10) + k)); return d.getUTCFullYear() + '-' + pad2(d.getUTCMonth() + 1) + '-' + pad2(d.getUTCDate()); }
  /** epoch s -> {date 'YYYY-MM-DD', min (minutes since ET midnight), dow 0-6} in New York time */
  var ET_FMT = null;   // one formatter for the page: building it is the slow part
  function etParts(t) {
    if (num(t) == null) return null;
    var d = new Date(t * 1000);
    try {
      var p = {}; (ET_FMT = ET_FMT || new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', weekday: 'short', hourCycle: 'h23' }))
        .formatToParts(d).forEach(function (x) { p[x.type] = x.value; });
      var h = +p.hour % 24;
      return { date: p.year + '-' + p.month + '-' + p.day, min: h * 60 + +p.minute, dow: DOW[p.weekday] != null ? DOW[p.weekday] : new Date(p.year + '-' + p.month + '-' + p.day + 'T12:00:00Z').getUTCDay() };
    } catch (e) {
      var mo = d.getUTCMonth() + 1, off = (mo >= 4 && mo <= 10) ? 4 : 5, e2 = new Date(d.getTime() - off * 3600000);
      return { date: e2.toISOString().slice(0, 10), min: e2.getUTCHours() * 60 + e2.getUTCMinutes(), dow: e2.getUTCDay() };
    }
  }
  /** the trading day a time belongs to (the CME session 18:00 ET -> 17:00 ET next day; Fri evening / Sat roll to Monday) */
  function sessionDay(t) {
    var p = etParts(t); if (!p) return null;
    var d = p.date, w = p.dow;
    if (p.min >= SES_START) { d = addDays(d, 1); w = (w + 1) % 7; }
    if (w === 6) d = addDays(d, 2); else if (w === 0) d = addDays(d, 1);
    return d;
  }
  /** where the session is now: pre (overnight, before 09:30) / rth (09:30-16:00) / post (16:00-17:00) / closed (17:00-18:00, weekend) */
  function phase(t) {
    var p = etParts(t); if (!p) return 'pre';
    if (p.dow === 6 || (p.dow === 0 && p.min < SES_START) || (p.dow === 5 && p.min >= 1020)) return 'closed';
    if (p.min >= SES_START) return 'pre';
    if (p.min >= 1020) return 'closed';
    if (p.min >= RTH_B) return 'post';
    if (p.min >= RTH_A) return 'rth';
    return 'pre';
  }
  function bump(b, hi, lo) { return b ? { hi: Math.max(b.hi, hi), lo: Math.min(b.lo, lo) } : { hi: hi, lo: lo }; }
  function inWin(min, a, b) { return min >= a && min < b; }
  function addTo(st, t, hi, lo) {
    var p = etParts(t); if (!p) return;
    var m = p.min >= SES_START ? -1 : p.min;           // the evening part of the session is before every window
    st.glx = bump(st.glx, hi, lo);
    if (inWin(m, LON_A, LON_B)) st.lon = bump(st.lon, hi, lo);
    if (inWin(m, DAY_A, DAY_B)) st.day2 = bump(st.day2, hi, lo);
    if (inWin(m, RTH_A, RTH_B)) st.rth = bump(st.rth, hi, lo);
  }
  function blank(day, src) { return { day: day, src: src, glx: null, lon: null, day2: null, rth: null, n: 0, first: null, last: null }; }
  /** fold one price the phone saw (the status post's price at its time t) into the session's high / low; a new session starts fresh */
  function track(st, price, t) {
    var p = num(price), tt = num(t); if (p == null || p < 1000 || tt == null) return isObj(st) ? st : null;
    var day = sessionDay(tt);
    var o = isObj(st) && st.day === day && st.src === 'seen' ? JSON.parse(JSON.stringify(st)) : blank(day, 'seen');
    if (o.last != null && tt < o.last) return o;       // an older post (another tab's cache): never moves the clock back
    addTo(o, tt, p, p); o.n += 1; if (o.first == null) o.first = tt; o.last = tt;
    return o;
  }
  /** the session's high / low from the PC's 5-minute bars ([[t_open, o, h, l, c], ...]); null without a bar in the session of `now` */
  function fromBars(bars, now) {
    var day = sessionDay(now), o = blank(day, 'bars');
    arr(bars).forEach(function (b) {
      if (!Array.isArray(b) || b.length < 5) return;
      var t = num(b[0]), h = num(b[2]), l = num(b[3]); if (t == null || h == null || l == null || h < l || l < 1000) return;
      if (sessionDay(t) !== day || t > now + 600) return;
      addTo(o, t, h, l); o.n += 1; if (o.first == null || t < o.first) o.first = t; if (o.last == null || t + 300 > o.last) o.last = t + 300;
    });
    return o.n ? o : null;
  }
  /** bars + seen prices together (the widest of both); src says where it came from */
  function mergeTrk(a, b) {
    if (!isObj(a)) return isObj(b) ? b : null; if (!isObj(b)) return a;
    if (a.day !== b.day) return (a.last || 0) >= (b.last || 0) ? a : b;
    var o = blank(a.day, a.src === b.src ? a.src : 'bars+seen');
    ['glx', 'lon', 'day2', 'rth'].forEach(function (k) { var x = a[k], y = b[k]; o[k] = x && y ? { hi: Math.max(x.hi, y.hi), lo: Math.min(x.lo, y.lo) } : (x || y || null); });
    o.n = a.n + b.n; o.first = Math.min(a.first || Infinity, b.first || Infinity); o.last = Math.max(a.last || 0, b.last || 0);
    return o;
  }
  /** the price to use: the status post (price, t), the bot's glance price, or the last bar's close, the newest wins */
  function tick(lite, bars) {
    var c = [], L = isObj(lite) ? lite : {};
    if (num(L.price) != null && num(L.t) != null) c.push({ price: num(L.price), t: num(L.t), src: 'PC report' });
    var g = isObj(L.pc) && isObj(L.pc.glance) ? L.pc.glance : null;
    if (g && num(g.t) != null) arr(g.bots).some(function (b) { if (isObj(b) && num(b.px) != null) { c.push({ price: num(b.px), t: num(g.t), src: 'the bot' }); return true; } return false; });
    var lb = arr(bars).length ? arr(bars)[arr(bars).length - 1] : null;
    if (Array.isArray(lb) && num(lb[4]) != null && num(lb[0]) != null) c.push({ price: num(lb[4]), t: num(lb[0]) + 300, src: 'PC bars' });
    c = c.filter(function (x) { return x.price > 1000; }).sort(function (a, b) { return b.t - a.t; });
    return c[0] || null;
  }

  function usd(pts) { return '$' + Math.round(pts * MNQ_USD).toLocaleString('en-US'); }
  function pts(n) { return Math.round(n).toLocaleString('en-US'); }
  function durText(s) {
    s = Math.max(0, Math.round(s));
    if (s < 60) return 'under a minute';
    var d = Math.floor(s / 86400), h = Math.floor((s % 86400) / 3600), m = Math.floor((s % 3600) / 60);
    if (d) return d + ' day' + (d === 1 ? '' : 's') + (h ? ' ' + h + ' h' : '');
    if (h) return h + ' h' + (m ? ' ' + pad2(m) + ' min' : '');
    return m + ' min';
  }
  function raw(v, id) { var c = v && arr(v.cards).filter(function (x) { return x.id === id; })[0]; return c && isObj(c.raw) ? c.raw : null; }
  function forDay(r, id) {
    if (!r) return null;
    if (id === 'dayplan') return isObj(r.plan) ? str(r.plan.day, 10) : null;
    if (id === 'intermarket') return isObj(r.forecast) ? str(r.forecast['for'], 10) : null;
    if (id === 'liquidity') return str(r.for_session, 10) || null;
    return null;
  }
  function parseRange(txt) {
    var s = str(txt, 120), m = /([\d,]+)\s*pts/.exec(s); if (!m) return null;
    var o = { mid: +m[1].replace(/,/g, ''), lo: null, hi: null, band: '' };
    var b = /middle half\s*([\d,]+)\s*-\s*([\d,]+)/i.exec(s); if (b) { o.lo = +b[1].replace(/,/g, ''); o.hi = +b[2].replace(/,/g, ''); o.band = 'middle half'; }
    return o.mid > 0 ? o : null;
  }
  function pFrom(v) {
    var s = str(v, 60).toLowerCase();
    if (/already taken/.test(s)) return { before: true };
    if (/no edge/.test(s)) return null;
    if (/under\s*5%/.test(s)) return { p: 0.04, txt: 'under 5%' };
    if (/over\s*95%/.test(s)) return { p: 0.96, txt: 'over 95%' };
    var m = /^(\d{1,3})%$/.exec(s.trim()); return m ? { p: +m[1] / 100 } : null;
  }

  // the P(taken) pieces the hubs proved (dayplan + liquidity's draw), each tied to its level and its time window
  var TAKES = [
    { re: /^Overnight high taken in RTH/i, lv: /^overnight high/i, win: 'rth', name: 'Overnight high' },
    { re: /^Overnight low taken in RTH/i, lv: /^overnight low/i, win: 'rth', name: 'Overnight low' },
    { re: /^PDH taken in RTH/i, lv: /\(PDH\)|^prior day high/i, win: 'rth', name: 'PDH' },
    { re: /^PDL taken in RTH/i, lv: /\(PDL\)|^prior day low/i, win: 'rth', name: 'PDL' },
    { re: /^Gap fill/i, lv: /gap fill|prior rth close/i, win: 'rth', name: 'Gap fill (prior close)' },
    { re: /^London plan: London takes the Asia high/i, lv: /^asia high/i, win: 'lon', name: 'Asia high (London)' },
    { re: /^London plan: London takes the Asia low/i, lv: /^asia low/i, win: 'lon', name: 'Asia low (London)' },
    { re: /^London plan: PDH taken/i, lv: /\(PDH\)|^prior day high/i, win: 'day2', name: 'PDH (02:00-16:00)' },
    { re: /^London plan: PDL taken/i, lv: /\(PDL\)|^prior day low/i, win: 'day2', name: 'PDL (02:00-16:00)' }
  ];
  var WIN = { rth: [RTH_A, RTH_B, '09:30-16:00'], lon: [LON_A, LON_B, '02:00-08:00'], day2: [DAY_A, DAY_B, '02:00-16:00'], glx: [-1, 1020, 'the session'] };
  function winState(win, p) {
    var w = WIN[win], m = !p ? -1 : (p.min >= SES_START || p.dow === 6 || (p.dow === 0 && p.min < SES_START)) ? -1 : p.min;
    return m < w[0] ? 'wait' : m >= w[1] ? 'done' : 'on';
  }
  function touched(b, price) { return !!b && b.lo <= price && b.hi >= price; }

  function takesList(v, trk, now, today) {
    var out = [], dp = raw(v, 'dayplan'), liq = raw(v, 'liquidity'), p = etParts(now);
    var dpOk = dp && forDay(dp, 'dayplan') === today, lvls = dp ? arr(dp.levels).filter(isObj) : [];
    function add(name, prob0, price, win, before, from, ptxt) {
      var o = { name: name, p: prob0, pText: ptxt || (prob0 == null ? '' : pct(prob0)), price: price, priceText: price == null ? '' : px(price), win: win, winText: WIN[win][2], from: from, status: 'open', right: null };
      var ws = winState(win, p);
      if (before) o.status = 'before';
      else if (price == null) o.status = 'nolevel';
      else if (trk && trk.day === today && touched(trk[win], price)) o.status = 'hit';
      else if (ws === 'wait') o.status = 'wait';
      else if (ws === 'done') o.status = trk && trk.day === today && /bars/.test(trk.src) ? 'miss' : 'unseen';
      if ((o.status === 'hit' || o.status === 'miss') && prob0 != null) o.right = (prob0 >= 0.5) === (o.status === 'hit');
      o.statusText = { hit: 'taken', miss: 'not taken', open: 'not yet', wait: 'window ' + o.winText, before: 'taken before the call', nolevel: 'no price for it', unseen: 'window over (not seen on bars)' }[o.status];
      out.push(o);
    }
    if (dpOk) arr(dp.today).filter(isObj).forEach(function (x) {
      var k = str(x.k, 80), sp = TAKES.filter(function (t) { return t.re.test(k); })[0]; if (!sp) return;
      var pr = pFrom(x.v); if (!pr) return;
      var lv = lvls.filter(function (l) { return sp.lv.test(str(l.name, 60)); })[0];
      add(sp.name, pr.p == null ? null : pr.p, lv ? num(lv.price) : null, sp.win, !!pr.before, 'Day plan', pr.txt);
    });
    if (liq && forDay(liq, 'liquidity') === today) {
      var dr = findToday(liq, /^draw$/i), m = dr ? /([\d,]+(?:\.\d+)?)\s*(?:\(([^)]*)\))?\s*(\d{1,3})%/.exec(str(dr.v, 120)) : null;
      if (m) add('Draw: ' + (m[2] || 'level'), +m[3] / 100, +m[1].replace(/,/g, ''), 'glx', false, 'Liquidity');
    }
    return out;
  }

  function rangeNow(v, trk, now, today) {
    var ph = phase(now), dp = raw(v, 'dayplan'), im = raw(v, 'intermarket'), o = null;
    var dpR = dp ? parseRange((findToday(dp, /^NY RTH range$/i) || {}).v) : null;
    var imF = im && isObj(im.forecast) && num(im.forecast.range) ? { mid: num(im.forecast.range), lo: num(im.forecast.range_lo), hi: num(im.forecast.range_hi), band: '80% band' } : null;
    var useRth = (ph === 'rth' || ph === 'post' || (ph === 'closed' && trk && trk.rth)) && dpR;
    if (useRth) o = { what: 'NY session (09:30-16:00)', fc: dpR, from: 'Day plan', fcDay: forDay(dp, 'dayplan'), b: trk && trk.day === today ? trk.rth : null };
    else if (imF) o = { what: 'whole session (18:00-17:00)', fc: imF, from: 'Other markets', fcDay: forDay(im, 'intermarket'), b: trk && trk.day === today ? trk.glx : null };
    else if (dpR) o = { what: 'NY session (09:30-16:00)', fc: dpR, from: 'Day plan', fcDay: forDay(dp, 'dayplan'), b: null };
    if (!o) return { ok: false, text: 'No range forecast in the hubs yet.' };
    o.ok = true; o.forToday = o.fcDay === today;
    o.fcText = '~' + pts(o.fc.mid) + ' pts (' + usd(o.fc.mid) + '/MNQ)' + (o.fc.lo != null && o.fc.hi != null ? ', ' + o.fc.band + ' ' + pts(o.fc.lo) + '-' + pts(o.fc.hi) : '');
    if (!o.b) {
      o.used = null; o.pct = null;
      o.text = o.forToday ? (ph === 'pre' && o.what.indexOf('NY') === 0 ? 'NY range forecast ' + o.fcText + ': counting starts 09:30 ET.' : 'Range forecast ' + o.fcText + '; no high / low for today yet.')
        : 'The newest range forecast is for ' + (o.fcDay ? dayShort(o.fcDay) : 'another day') + '. The one for ' + dayShort(today) + ' is made before the open.';
      return o;
    }
    o.used = o.b.hi - o.b.lo; o.pct = o.used / o.fc.mid; o.room = Math.max(0, o.fc.mid - o.used);
    o.over = o.fc.hi != null && o.used > o.fc.hi;
    o.text = 'Used ' + pts(o.used) + ' of ~' + pts(o.fc.mid) + ' pts (' + Math.round(o.pct * 100) + '%); ' +
      (o.room > 0 ? 'room left ~' + pts(o.room) + ' pts = ' + usd(o.room) + '/MNQ.' : 'past the typical day' + (o.over ? ' and the ' + o.fc.band + ' top (' + pts(o.fc.hi) + '): a big day.' : '.'));
    if (!o.forToday) o.text += ' (forecast is from ' + (o.fcDay || 'an older day') + ': treat as rough.)';
    return o;
  }

  var NEWS_NAME = { cpi: 'CPI', nfp: 'Jobs report (NFP)', ppi: 'PPI', 'fomc_min': 'Fed minutes', fomc: 'Fed decision', fomc_pc: 'Fed press conference', claims: 'Jobless claims', ism_m: 'ISM manufacturing', ism_s: 'ISM services', umich: 'UMich sentiment' };
  function newsNow(v, now) {
    var r = raw(v, 'news'); if (!r) return { ok: false, text: 'News hub not in yet.' };
    var atr = num(r.atr14), sq = atr && atr > 0 ? Math.sqrt(atr) : null, kinds = isObj(r.kinds) ? r.kinds : {};
    var evs = arr(r.next).filter(isObj).map(function (e) {
      var d = str(e.date, 10), tm = str(e.time, 5); if (!/^\d{4}-\d\d-\d\d$/.test(d) || !/^\d\d:\d\d$/.test(tm)) return null;
      var t = when(d + 'T' + tm + ':00'), k = str(e.kind, 20), kd = isObj(kinds[k]) ? kinds[k] : null;
      function band(h) { var x = kd && isObj(kd['mv' + h]) ? kd['mv' + h] : null; if (!x || !sq) return null; var a = num(x.exc_med_u), b = num(x.exc_p80_u); return a == null || b == null ? null : { p50: a * sq, p80: b * sq }; }
      return { t: t, date: d, time: tm, kind: k, name: NEWS_NAME[k] || k.toUpperCase(), b15: band(15), b60: band(60), n: kd ? num(kd.n) : null };
    }).filter(function (e) { return e && e.t != null; }).sort(function (a, b) { return a.t - b.t; });
    var just = evs.filter(function (e) { return e.t <= now && now - e.t < 3600; }).pop() || null;
    var next = evs.filter(function (e) { return e.t > now; })[0] || null;
    function bandText(e) { return e.b60 ? '60-min run: half the time ' + pts(e.b60.p50) + '+ pts, 4 in 5 under ' + pts(e.b60.p80) + ' (' + usd(e.b60.p50) + ' / ' + usd(e.b60.p80) + ' per MNQ)' : 'No past moves on file for it'; }
    var o = { ok: true, next: next, just: just };
    if (just) o.text = just.name + ' came out ' + durText(now - just.t) + ' ago. ' + bandText(just) + '. Direction is not forecast.';
    else if (next) { o.inS = next.t - now; o.text = 'Next: ' + next.name + ' in ' + durText(o.inS) + ' (' + next.time + ' ET' + (sessionDay(next.t) !== sessionDay(now) ? ', ' + dayShort(next.date) : '') + '). ' + bandText(next) + '.'; }
    else o.text = 'No release left in the news hub\'s list.';
    return o;
  }

  function gapNow(v, trk, tk, now, today) {
    var dp = raw(v, 'dayplan'); if (!dp) return { ok: false, text: '' };
    var lv = arr(dp.levels).filter(function (l) { return isObj(l) && /gap fill|prior rth close/i.test(str(l.name, 60)); })[0], g = findToday(dp, /^Gap fill/i);
    var price = lv ? num(lv.price) : null; if (price == null) return { ok: false, text: '' };
    var pr = g ? pFrom(g.v) : null, odds = pr && pr.p != null ? ' (fill odds ' + pct(pr.p) + ')' : '', ph = phase(now), fresh = forDay(dp, 'dayplan') === today;
    var o = { ok: true, price: price, priceText: px(price), p: pr ? pr.p : null, fresh: fresh, status: 'pre' };
    var away = tk ? tk.price - price : null;
    if (!fresh) { o.status = 'old'; o.text = 'The close to fill was ' + px(price) + ' for the ' + (forDay(dp, 'dayplan') ? dayShort(forDay(dp, 'dayplan')) : 'older') + ' session. The next one is not made yet.'; return o; }
    if (ph === 'pre') { o.text = 'Gap: ' + (away == null ? '' : (away >= 0 ? '+' : '') + pts(away) + ' pts vs ') + 'settle ' + px(price) + odds + '; it counts from 09:30 ET.'; return o; }
    if (trk && trk.day === today && touched(trk.rth, price)) { o.status = 'filled'; o.text = 'Gap filled: price traded back to settle ' + px(price) + odds + '.'; return o; }
    if (ph === 'rth') { o.status = 'open'; o.text = 'Gap not filled yet: ' + (away == null ? 'settle ' : pts(Math.abs(away)) + ' pts from settle ') + px(price) + odds + '.'; return o; }
    o.status = trk && /bars/.test(trk.src || '') ? 'missed' : 'unseen';
    o.text = o.status === 'missed' ? 'Gap did not fill today (settle ' + px(price) + odds + ').' : 'Gap: no RTH bars to tell if it filled (settle ' + px(price) + ').';
    return o;
  }

  /** the whole live layer. tk = tick(lite, bars) or null; trk = mergeTrk(fromBars(...), the seen tracker) or null */
  function live(v, tk, trk, opts) {
    opts = opts || {};
    var now = num(opts.now) || Math.floor(Date.now() / 1000), today = sessionDay(now), ph = phase(now);
    var age = tk && num(tk.t) != null ? Math.max(0, now - tk.t) : null;
    var feed = !tk ? 'none' : age > FEED_OK_S ? 'stale' : 'ok';
    if (trk && trk.day !== today) trk = null;
    var lv = v && v.levels ? v.levels.above.concat(v.levels.below) : [];
    var marks = lv.map(function (l) { return { name: l.name, price: l.price, priceText: l.priceText, hub: l.hubName, hit: !!trk && touched(trk.glx, l.price) }; });
    var tk2 = takesList(v, trk, now, today), rg = rangeNow(v, trk, now, today), nw = newsNow(v, now), gp = gapNow(v, trk, tk, now, today);
    var res = tk2.filter(function (x) { return x.right != null; });
    var o = {
      now: now, today: today, phase: ph, phaseText: { pre: 'before the NY open', rth: 'NY session on', post: 'NY closed, globex till 17:00', closed: 'market closed' }[ph],
      feed: feed, price: tk ? tk.price : null, priceText: tk ? px(tk.price) : '', priceSrc: tk ? tk.src : '', ageS: age, ageText: age == null ? '' : ageText(age),
      hilo: trk ? { src: trk.src, hi: trk.glx ? trk.glx.hi : null, lo: trk.glx ? trk.glx.lo : null, srcText: trk.src === 'seen' ? 'high / low from prices this phone saw (can miss spikes)' : 'high / low from the PC\'s 5-min bars' } : null,
      range: rg, levels: marks, levelsHit: marks.filter(function (m) { return m.hit; }).length, takes: tk2,
      takesRight: res.filter(function (x) { return x.right; }).length, takesDone: res.length,
      news: nw, gap: gp, direction: 'Direction: coin flip. No hub beats a naive guess on up / down, so none is shown.'
    };
    o.feedText = feed === 'none' ? 'No live price from the PC yet: forecasts only.' : feed === 'stale' ? 'PC price is ' + o.ageText.replace(' ago', '') + ' old: live marks may be behind.' : 'NQ ' + o.priceText + ' · ' + o.priceSrc + ' ' + o.ageText;
    var bits = [];
    if (rg.ok) bits.push(rg.text);
    if (tk2.length) bits.push('Levels called: ' + tk2.filter(function (x) { return x.status === 'hit'; }).length + ' of ' + tk2.length + ' taken' + (res.length ? ', ' + o.takesRight + ' of ' + res.length + ' resolved calls right' : '') + '.');
    o.line = bits.join(' ');
    return o;
  }

  // ------------------------------------------------------------------------------------------------ the end-of-day grade (nq/hubs/today_grade.json, tools/hubs/grade_all.py)
  function grade(g, opts) {
    var now = num(opts && opts.now) || Math.floor(Date.now() / 1000);
    var o = { ok: false, text: 'No grade yet: it is written after the day closes (tools/hubs/grade_all.py).', rows: [], day: '' };
    if (!isObj(g)) return o;
    var r = num(g.right), c = num(g.calls); o.day = str(g.day, 10);
    if (r == null || c == null || c <= 0 || r < 0 || r > c) { o.text = 'The grade file has no scored calls' + (o.day ? ' for ' + o.day : '') + '.'; return o; }
    o.ok = true; o.right = Math.round(r); o.calls = Math.round(c); o.rate = o.right / o.calls;
    var t = when(g.asof); o.age = t == null ? null : Math.max(0, now - t); o.stale = o.age == null || o.age > 4 * 86400;
    o.text = (o.day ? dayName(o.day) + ': ' : '') + 'the brain called ' + o.right + ' of ' + o.calls + ' right (' + pct(o.rate) + ').';
    o.tone = o.rate >= 0.7 ? 'good' : o.rate >= 0.5 ? 'meh' : 'bad';
    o.rows = arr(g.hubs).filter(isObj).slice(0, 8).map(function (h) {
      var hr = num(h.right), hc = num(h.calls);
      return { id: str(h.id, 24), title: NAMES[str(h.id, 24)] || str(h.title, 40) || str(h.id, 24), right: hr, calls: hc, text: hc ? hr + ' of ' + hc : 'no call', note: str(h.note, 140),
        items: arr(h.items).filter(isObj).slice(0, 12).map(function (x) { return { name: str(x.name, 60), call: str(x.call, 60), got: str(x.got, 60), hit: x.hit === true ? true : x.hit === false ? false : null }; }) };
    });
    o.note = str(g.note, 200);
    return o;
  }
  function dayName(iso) { var d = new Date(iso + 'T12:00:00Z'); return isNaN(d) ? iso : ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'][d.getUTCDay()] + ' ' + iso.slice(5).replace('-', '/'); }

  var api = { IDS: IDS, NAMES: NAMES, STALE_S: STALE_S, when: when, ageText: ageText, asofText: asofText, px: px, prob: prob, score: score, biasWord: biasWord, kindClass: kindClass, card: card, view: view, say: say,
    etParts: etParts, sessionDay: sessionDay, phase: phase, track: track, fromBars: fromBars, mergeTrk: mergeTrk, tick: tick, live: live, grade: grade, durText: durText };
  if (typeof module === 'object' && module.exports) module.exports = api;
  if (root) root.MarketCore = api;
})(typeof window !== 'undefined' ? window : typeof globalThis !== 'undefined' ? globalThis : this);
