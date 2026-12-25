/* TODAY command card (f2-command 2026-12-03): the top of the NQ home, "what matters right now" in one card.
   Rules: todaycore.js (node-tested, tests/test_nq_today.py). Inputs, all GET, nothing sent:
     - the PC status post via window.NQ_FEED (the one shared read every NQ widget uses)
     - nq/hubs/index.json + dayplan / news / liquidity / intermarket .json (re-read every 10 min)
   Every value set with textContent. Effects: a glow pulse on the LIVE dot, the room bars fill smoothly; prefers-reduced-motion = still.
   Loaded after the page's load event (off the eager-JS budget), next to marketcore.js. Tests: window.TODAY_CARD_FIXTURE = {lite, now, ix, hubs}. */
(function () {
  'use strict';
  var box = document.getElementById('todayCard'), C = window.TodayCore;
  if (!box || !C) return;
  var FX = window.TODAY_CARD_FIXTURE || null, HUB_MS = 10 * 60000, TICK_MS = 30000, T0 = Date.now();
  var S = { lite: null, ix: null, hubs: null, hubsAt: 0, drawn: false };
  var HUBS = new URL('hubs/', document.currentScript ? document.currentScript.src : location.href).href;
  function nowS() { return FX && FX.now ? FX.now + Math.floor((Date.now() - T0) / 1000) : Math.floor(Date.now() / 1000); }
  function el(tag, cls, txt) { var e = document.createElement(tag); if (cls) e.className = cls; if (txt != null) e.textContent = txt; return e; }
  function getJson(url) { return fetch(url, { cache: 'no-cache' }).then(function (r) { return r.ok ? r.json() : null; }).catch(function () { return null; }); }
  var still = !!(window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches);

  function loadHubs() {
    S.hubsAt = Date.now();
    return getJson(HUBS + 'index.json').then(function (ix) {
      var ids = ['dayplan', 'news', 'liquidity', 'intermarket'];
      return Promise.all(ids.map(function (id) { return getJson(HUBS + id + '.json'); })).then(function (list) {
        var h = {}, any = false; ids.forEach(function (id, i) { if (list[i]) { h[id] = list[i]; any = true; } });
        S.ix = ix; S.hubs = any ? h : null; draw();
      });
    });
  }

  function row(a, off) {
    var li = el('li', 'tdc-a ' + a.state + ' ' + a.level); li.setAttribute('data-acct', a.id); li.setAttribute('data-level', a.level); li.setAttribute('data-state', a.state);
    var top = el('div', 'tdc-at');
    var dot = el('i', 'tdc-dot ' + a.state); dot.setAttribute('aria-hidden', 'true'); top.appendChild(dot);
    top.appendChild(el('b', 'tdc-an', a.name));
    top.appendChild(el('span', 'tdc-st ' + a.state, a.stateText));
    if (a.goal) { var gs = el('span', 'tdc-goal' + (a.payNow ? ' pay' : ''), a.goal); gs.setAttribute('data-m3-key', 'goal:' + a.id); top.appendChild(gs); }
    li.appendChild(top);
    var bar = el('div', 'tdc-bar ' + a.level); bar.setAttribute('role', 'img');
    bar.setAttribute('aria-label', a.name + ': ' + a.roomText + (a.level === 'red' ? ', under one stop' : a.level === 'amber' ? ', under half' : ''));
    var fill = el('i', 'tdc-fill'); var v = a.frac == null ? 0 : a.frac;
    var head = el('i', 'm3-head'); head.setAttribute('aria-hidden', 'true');   // day-olymp3d: the glowing head rides the fill (motion3d.css)
    fill.style.setProperty('--v', still || S.drawn ? String(v) : '0'); head.style.setProperty('--v', still || S.drawn ? String(v) : '0');
    bar.appendChild(fill); bar.appendChild(head); li.appendChild(bar);
    if (!still && !S.drawn) requestAnimationFrame(function () { requestAnimationFrame(function () { fill.style.setProperty('--v', String(v)); head.style.setProperty('--v', String(v)); }); });
    if (!(off && a.room == null)) li.appendChild(el('p', 'tdc-room' + (a.room == null ? ' wait' : ''), a.roomText + (a.nt ? ' · NinjaTrader' : '') + (a.state === 'unarmed' && a.nar ? ' · ' + a.nar : '')));
    return li;
  }
  function mline(label, text, cls) { var p = el('p', 'tdc-m ' + (cls || '')); p.appendChild(el('b', null, label)); p.appendChild(el('span', null, ' ' + text)); return p; }

  // day-olymp3d: the last numbers each account's row had (room, max loss, goal) with the post's time, so a later post that lacks them
  // (the ext post trimmed, the glance late) shows "last known <age>" instead of "room unknown". This phone only; no account ids.
  var MEMO_KEY = 'nq.todayMemo';
  function memoGet() { if (FX) return FX.memo || {}; try { var m = JSON.parse(localStorage.getItem(MEMO_KEY) || '{}'); return m && typeof m === 'object' ? m : {}; } catch (e) { return {}; } }
  function memoKeep(v) {
    if (FX || !S.lite || !S.lite.t) return;
    var m = memoGet(), ch = false;
    v.accounts.forEach(function (a) {
      if (a.asOf) return;   // the core already left out every hidden bot
      var o = m[a.id] || {}, n = { room: a.room != null ? a.room : o.room, mll: a.mll != null ? a.mll : o.mll, goal: a.goal || o.goal, goalN: a.goal ? a.goalN : o.goalN, t: +S.lite.t };
      if (a.room != null || a.goal) { m[a.id] = n; ch = true; }
    });
    if (ch) { try { localStorage.setItem(MEMO_KEY, JSON.stringify(m)); } catch (e) { /* private mode */ } }
  }
  function draw() {
    var L = !FX && window.NQ_REAL ? window.NQ_REAL.of(S.lite) : S.lite;   // nqreal.js: never a stopped bot's paper money
    var v = C.build({ lite: L, ix: S.ix, hubs: S.hubs, M: window.MarketCore || null, now: nowS(), memo: memoGet() });
    memoKeep(v);
    box.textContent = '';
    box.hidden = false;
    box.setAttribute('data-todo', v.todo.lvl);
    var h = el('div', 'tdc-h'); var h2 = el('h2', null, 'Today'); h2.id = 'tdcH'; h.appendChild(h2);
    var age = el('span', 'tdc-age ' + (!v.report.t || v.report.stale ? 'bad' : 'ok'), !FX && window.NQ_REAL && window.NQ_REAL.last ? 'last report ' + window.NQ_REAL.date(window.NQ_REAL.last) : v.report.t ? 'PC ' + (v.report.ageText === 'just now' ? 'just now' : v.report.ageText + ' ago') : 'no PC report');
    age.id = 'tdcAge'; h.appendChild(age); box.appendChild(h);

    // (4) what to do: first, so it is the first thing read
    var td = v.todo, off = !FX && window.NQ_REST && (!v.report.t || v.report.stale) && window.NQ_REST.now().back;   // the PC is off on purpose: nothing on this card "waits" for it
    if (!FX && window.NQ_REST) { td = window.NQ_REST.todo(td, !!v.report.t && !v.report.stale, S.lite); box.setAttribute('data-todo', td.lvl); }   // nqrest.js: PC off on purpose / bots paused = nothing to fix
    // polish 2026-12-10: the red order-problem banner (prcore.js) already says it: do not repeat it here
    try {
      if (window.NQ_PR && S.lite && window.NQ_PR.opBanner(S.lite, nowS()) && td.all && td.all.some(function (x) { return /^Order problem on /.test(x.text); })) {
        var rest = td.all.filter(function (x) { return !/^Order problem on /.test(x.text); });
        td = rest.length ? { lvl: rest[0].lvl, text: rest[0].text, href: rest[0].href, more: rest.length - 1, all: rest }
          : { lvl: 'ok', text: 'The order problem is in the red box above.', more: 0, all: [] };
        box.setAttribute('data-todo', td.lvl);
      }
    } catch (e) { /* never the card */ }
    var tl = el(td.href ? 'a' : 'p', 'tdc-do ' + td.lvl); tl.id = 'tdcDo';
    if (td.href) tl.href = td.href;
    tl.appendChild(el('span', 'tdc-doi', td.lvl === 'ok' ? '✓' : td.lvl === 'gold' ? '$' : '!'));
    tl.appendChild(el('span', 'tdc-dot2', td.text + (td.more ? '  (+' + td.more + ' more)' : '')));
    box.appendChild(tl);
    if (td.more) {
      var dd = el('details', 'tdc-more'); dd.appendChild(el('summary', null, 'All ' + td.all.length + ' things to check'));
      var ol = el('ol'); td.all.forEach(function (x) { ol.appendChild(el('li', 'tdc-mi ' + x.lvl, x.text)); }); dd.appendChild(ol); box.appendChild(dd);
    }

    // (1) the accounts
    if (v.accounts.length) {
      var ul = el('ul', 'tdc-accts'); ul.id = 'tdcAccts'; ul.setAttribute('aria-label', 'Each account: armed, $ to pass or payout, room left');
      v.accounts.forEach(function (a) { ul.appendChild(row(a, off)); }); box.appendChild(ul);
    } else if (!off) box.appendChild(el('p', 'tdc-m', S.lite ? 'The PC report has no account lines yet.' : 'Waiting for the PC report...'));

    // (2) the next entry windows
    if (v.windowText) { var w = mline('Entries', v.windowText, 'tdc-win' + (v.windows.some(function (x) { return x.open; }) ? ' open' : '')); w.id = 'tdcWin'; box.appendChild(w); }

    // (3) the market
    var mk = v.market, mb = el('div', 'tdc-mk'); mb.id = 'tdcMk';
    if (!mk.ok) mb.appendChild(el('p', 'tdc-m dim', mk.text));
    else {
      if (mk.range) mb.appendChild(mline('Range', mk.range.text + ' = ' + mk.range.usd + ' · ' + mk.range.what));
      if (mk.levels.length) mb.appendChild(mline('Likely taken', mk.levels.map(function (x) { return x.name + (x.price ? ' ' + x.price : '') + ' ' + x.pText; }).join(' · ')));
      if (mk.news) mb.appendChild(mline('News', mk.news.name + ', ' + new Date(mk.news.t * 1000).toLocaleDateString('en-US', { timeZone: 'America/New_York', weekday: 'short', month: 'short', day: 'numeric' }).replace(',', '') + ', ' + mk.news.time + (mk.news.just || mk.news.t - nowS() < 86400 ? ' (' + mk.news.inText + ')' : '') + (mk.news.band ? ': moves ' + mk.news.band + ' (' + mk.news.bandUsd + ')' : '')));
      mb.appendChild(el('p', 'tdc-honest', mk.honest));
    }
    box.appendChild(mb);
    var go = el('a', 'tdc-go', 'Market Brain ›'); go.href = 'market.html'; box.appendChild(go);
    S.drawn = true; if (v.market.ok || Date.now() - T0 > 4000) box.style.minHeight = '0';   // the held space goes once the card is in
    if (window.Motion3D) { try { window.Motion3D.today(box); } catch (e) { /* the card stays as drawn */ } }   // day-olymp3d: 3D numbers, glass, tilt
  }

  if (FX) { S.lite = FX.lite || null; S.ix = FX.ix || null; S.hubs = FX.hubs || null; draw(); if (!FX.ix && !FX.hubs && FX.fetchHubs) loadHubs(); return; }
  var F = window.NQ_FEED;
  if (F) { try { S.lite = F.cached() || null; F.on(function (lite) { S.lite = lite; draw(); }); } catch (e) { /* no feed */ } }
  addEventListener('nq:rest', function () { if (S.drawn) draw(); });
  addEventListener('nq:real', draw);
  addEventListener('nq-feed', function () { if (window.NQ_FEED) { try { S.lite = window.NQ_FEED.cached() || S.lite; draw(); } catch (e) { /* keep */ } } });
  draw();
  loadHubs();
  setTimeout(function () { if (S.drawn) box.style.minHeight = '0'; }, 4500);
  setInterval(function () { if (document.hidden) return; if (Date.now() - S.hubsAt > HUB_MS) loadHubs(); draw(); }, TICK_MS);
})();
