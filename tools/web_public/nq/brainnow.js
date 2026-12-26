/* BRAIN NOW strip (brain-live 2026-12-02, team "Market Brain"): the Market Brain LIVE during the session, one compact block on the NQ
   home (index.html #brainNow) and on market.html. Rules: marketcore.js live() (node-tested, tests/test_brain_live.py).
   Inputs, all GET, nothing sent, nothing stored but one small local cache:
     - nq/hubs/index.json + nq/hubs/<id>.json (the hubs' forecasts; re-read every 10 min)
     - the PC status post via window.NQ_FEED (price + its time; the same one read every NQ widget shares, ~1 min cadence)
     - the PC's 5-min bars post for the day high / low: the home's chart feed (window.NQCHART, 'nq-bars' event) or, on a page without
       it, one small read of the bars topic every 2 min (nqbars.js parseVerified). No bars = the prices this phone saw (localStorage
       'olympus.brainnow.seen.v1'), labelled "seen" because it can miss spikes.
   Every value set with textContent. Direction is a coin flip and is said so; nothing here trades. */
(function () {
  'use strict';
  var box = document.getElementById('brainNow');
  var M = window.MarketCore;
  if (!box || !M || !M.live) return;
  var SEEN_KEY = 'olympus.brainnow.seen.v1', HUB_MS = 10 * 60000, BARS_MS = 120000, TICK_MS = 30000;
  var FX = window.BRAIN_NOW_FIXTURE || null;          // tests only (Playwright addInitScript): {lite, bars, now}
  var S = { ix: null, hubs: {}, hubsAt: 0, lite: null, bars: null, barsAt: 0, seen: null, feedCfg: undefined };
  function nowS() { return FX && FX.now ? FX.now + Math.floor((Date.now() - T0) / 1000) : Math.floor(Date.now() / 1000); }
  var T0 = Date.now();
  function el(tag, cls, txt) { var e = document.createElement(tag); if (cls) e.className = cls; if (txt != null) e.textContent = txt; return e; }
  function store(k, v) { try { if (v === undefined) { var s = localStorage.getItem(k); return s ? JSON.parse(s) : null; } localStorage.setItem(k, JSON.stringify(v)); } catch (e) { /* private mode */ } return null; }
  function getJson(url) { return fetch(url, { cache: 'no-cache' }).then(function (r) { if (!r.ok) throw new Error('http ' + r.status); return r.json(); }).catch(function () { return null; }); }
  var HUBS = new URL('hubs/', document.currentScript ? document.currentScript.src : location.href).href;

  function loadHubs() {
    S.hubsAt = Date.now();
    return getJson(HUBS + 'index.json').then(function (ix) {
      var ids = ix && Array.isArray(ix.hubs) ? ix.hubs.filter(function (x) { return typeof x === 'string' && /^[a-z0-9_]{1,24}$/.test(x); }) : [];
      ['dayplan', 'news', 'liquidity', 'intermarket'].forEach(function (id) { if (ids.indexOf(id) < 0) ids.push(id); });
      ids = ids.filter(function (id) { return /^(dayplan|news|liquidity|intermarket)$/.test(id); });   // the live strip needs only these four
      return Promise.all(ids.map(function (id) { return getJson(HUBS + id + '.json'); })).then(function (list) {
        S.ix = ix; S.hubs = {}; ids.forEach(function (id, i) { S.hubs[id] = list[i]; }); draw();
      });
    });
  }

  // ---------------------------------------------------------------- the price + bars
  function onLite(lite) {
    if (!lite) return;
    S.lite = lite;
    var tk = M.tick(lite, null);
    if (tk && tk.t > nowS() - 6 * 3600) { S.seen = M.track(S.seen, tk.price, tk.t); store(SEEN_KEY, S.seen); }
    draw();
  }
  function barsFromChart() {
    var C = window.NQCHART, post = C && C.S && C.S.post;
    if (!post) return false;
    import('./nqbars.js?v=b4').then(function (B) { S.bars = B.unpack(post); S.barsAt = Date.now(); draw(); }).catch(function () { /* the seen prices */ });
    return true;
  }
  function barsOwn() {
    if (document.hidden || Date.now() - S.barsAt < BARS_MS / 2) return;
    S.barsAt = Date.now();
    import('./nqbars.js?v=b4').then(function (B) {
      var cfg = S.feedCfg !== undefined ? Promise.resolve(S.feedCfg) : getJson('../status_feed.json').then(function (j) { S.feedCfg = j; return j; });
      return cfg.then(function (feed) {
        var u = B.feedUrls(feed)[0]; if (!u) return;
        return fetch(u, { cache: 'no-store' }).then(function (r) { return r.ok ? r.text() : ''; }).then(function (t) { return B.parseVerified(t, feed); })
          .then(function (post) { if (post) { var b = B.unpack(post); if (b.length) { S.bars = b; draw(); } } });
      });
    }).catch(function () { /* keep the seen prices */ });
  }

  // ---------------------------------------------------------------- draw
  /** "2026-12-24" and "2026-12-26T02:03:44Z" as he reads them: "Thu Dec 24" */
  function niceDates(s) { return String(s).replace(/\b(\d{4}-\d\d-\d\d)(?:T[\d:.]+(?:Z|[+-]\d\d:\d\d)?)?/g, function (_, d) { var t = new Date(d + 'T12:00:00Z'); return isNaN(t) ? d : t.toLocaleDateString('en-US', { weekday: 'short', month: 'short', day: 'numeric', timeZone: 'UTC' }).replace(',', ''); }); }
  // the hub's sentence often starts with its own label ("Range Range forecast ...", "Gap Gap to settle ..."): said once
  function once(label, s) { s = niceDates(String(s).replace(/not today \((\d{4}-\d\d-\d\d)\)/, function (m, d) { return d === new Date(nowS() * 1000).toLocaleDateString('en-CA', { timeZone: 'America/New_York' }) ? m : 'not the next session (' + d + ')'; })).trim(); return s.toLowerCase().indexOf(label.toLowerCase()) === 0 ? s.slice(label.length).replace(/^[:\s]+/, '') : s; }
  function line(cls, label, text) { var p = el('p', 'bn-l ' + (cls || '')); p.appendChild(el('b', null, label)); p.appendChild(el('span', null, ' ' + once(label, text))); return p; }
  function draw() {
    var now = nowS();
    var v = M.view(S.ix, S.hubs, { now: now });
    var tk = M.tick(S.lite, S.bars);
    var trk = M.mergeTrk(M.fromBars(S.bars, now), S.seen && S.seen.day === M.sessionDay(now) ? S.seen : null);
    var L = M.live(v, tk, trk, { now: now });
    box.hidden = false;
    box.textContent = '';
    box.setAttribute('data-feed', L.feed); box.setAttribute('data-phase', L.phase);
    var h = el('div', 'bn-h'); h.appendChild(el('h2', null, 'Brain now'));
    h.appendChild(el('span', 'bn-ph ' + L.phase, L.phaseText)); box.appendChild(h);
    var f = el('p', 'bn-feed ' + L.feed, L.feedText); f.id = 'bnFeed'; box.appendChild(f);
    if (!v.have) { box.appendChild(el('p', 'bn-l', 'The hub files are not on the site yet: the live strip starts when they are.')); return foot(L); }

    // range used vs the forecast
    var rg = L.range, rb = el('div', 'bn-range'); rb.id = 'bnRange';
    rb.appendChild(line('', 'Range', rg.text));
    if (rg.ok && rg.used != null) {
      var bar = el('div', 'bn-bar'); bar.setAttribute('role', 'img');
      bar.setAttribute('aria-label', 'Range used ' + Math.round(rg.pct * 100) + '% of the forecast');
      var fill = el('i', 'bn-fill' + (rg.pct >= 1 ? ' full' : '')); fill.style.width = Math.min(100, Math.round(rg.pct * 100)) + '%'; bar.appendChild(fill);
      if (rg.fc.lo != null) { var a = el('i', 'bn-q'); a.style.left = Math.min(100, Math.round(rg.fc.lo / rg.fc.mid * 100)) + '%'; bar.appendChild(a); }
      rb.appendChild(bar);
      rb.appendChild(el('p', 'bn-src', (rg.from ? 'Forecast: ' + rg.from + ', ' + rg.what + '. ' : '') + (L.hilo ? L.hilo.srcText + '.' : '')));
    }
    box.appendChild(rb);

    // the P(taken) calls: hit / not yet / miss
    if (L.takes.length) {
      var tw = el('div', 'bn-takes'); tw.id = 'bnTakes';
      tw.appendChild(el('p', 'bn-l', 'Levels the brain called (' + L.takes.filter(function (x) { return x.status === 'hit'; }).length + ' of ' + L.takes.length + ' taken'
        + (L.takesDone ? ', ' + L.takesRight + ' of ' + L.takesDone + ' resolved calls right' : '') + '):'));
      var ul = el('ul', 'bn-tl');
      L.takes.forEach(function (x) {
        var li = el('li', 'bn-t ' + x.status + (x.right === true ? ' right' : x.right === false ? ' wrong' : ''));
        li.setAttribute('data-status', x.status);
        li.appendChild(el('span', 'bn-tn', x.name + (x.priceText ? ' ' + x.priceText : '')));
        li.appendChild(el('span', 'bn-tp', x.pText || ''));
        li.appendChild(el('span', 'bn-ts', (x.status === 'hit' ? '✓ ' : x.status === 'miss' ? '✗ ' : '') + x.statusText));
        ul.appendChild(li);
      });
      tw.appendChild(ul); box.appendChild(tw);
    }
    if (L.levels.length && L.hilo) box.appendChild(line('', 'Ladder', L.levelsHit + ' of ' + L.levels.length + ' nearby levels traded through today.'));
    var n = line('bn-news', 'News', String(L.news.text || '').replace(/FOMC_MIN/g, 'FOMC minutes')); n.id = 'bnNews'; box.appendChild(n);
    if (L.gap.ok) { var g = line('bn-gap ' + L.gap.status, 'Gap', L.gap.text); g.id = 'bnGap'; box.appendChild(g); }
    box.appendChild(line('bn-dir', 'Direction', 'coin flip. No hub beats a naive guess on up / down, so none is shown.'));
    foot(L);
  }
  function foot(L) {
    if (box.getAttribute('data-link') === '1') { var a = el('a', 'bn-go', 'Open the Market Brain'); a.href = 'market.html'; box.appendChild(a); }
    box.appendChild(el('p', 'bn-paper', 'Paper research: nothing here trades.'));
  }

  // ---------------------------------------------------------------- wiring
  function chartPage() { return !!(window.NQCHART || document.querySelector('script[src*="nqchartfeed"]')); }
  S.seen = store(SEEN_KEY);
  if (FX) { S.lite = FX.lite || null; S.bars = FX.bars || null; if (S.lite) onLite(S.lite); }
  else {
    var F = window.NQ_FEED;
    if (F) { try { onLite(F.cached()); F.on(function (lite) { onLite(lite); }); } catch (e) { /* no feed */ } }
    addEventListener('nq-feed', function () { if (window.NQ_FEED) onLite(window.NQ_FEED.cached()); });
    if (!barsFromChart() && !chartPage()) barsOwn();
    addEventListener('nq-bars', barsFromChart);
  }
  draw();
  loadHubs();
  setInterval(function () {
    if (document.hidden) return;
    if (Date.now() - S.hubsAt > HUB_MS) loadHubs();
    if (!FX && !chartPage()) barsOwn();
    draw();
  }, TICK_MS);
})();
