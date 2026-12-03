// UPDATES, DASH v8 "OLYMPUS BEYOND" (lane system, 2026-12-03). Owner: "a little spot on the dashboard where I can see updates, so if
// something's wrong ... a spot that does that on its own" (Telegram keeps only entries, exits and results).
//   NQX.updates.card(el, ctx)   the compact Command card: one status dot + "All good" or the newest 3 items, with ages; tap -> #system
//   NQX.updates.feed(el, ctx)   the full feed in System: Problems / All, newest first, each with its age, its source and (when known) the fix
//   NQX.updates.push(item)      other lanes feed it ({t, lvl: ok|info|warn|bad, k, txt, fix?, src?}) instead of drawing their own alerts
//   NQX.updates.model(post, cloud, pushed, nowS)   pure + node-testable
// Sources, merged + de-duped by key (newest wins): the PC post `upd` (newest-first, <= 15 {t, lvl, k, txt}), the cloud nq/updates.json
// ({v:1, t, items:[... src:'claude']}, network-first, may 404), pushed items, and items DERIVED from the current post until those exist
// (report age, NinjaTrader, accounts armed, the 7-day clocks, the PC's own "needs you" line, pchealth's checks with a fix).
// Truth: real data only, every item with its time; no account id or BLITZ ever; plain words. textContent only; GET only. ES5-style.
(function (root) {
  'use strict';
  var NQX = root.NQX = root.NQX || {};
  var RANK = { bad: 3, warn: 2, info: 1, ok: 0 }, LVLS = ['ok', 'info', 'warn', 'bad'];
  var HIDE = /blitz|^acctc|^acctrb/i;
  var NAMES = { lit: 'Zlarior 50K', mffu50k_eval: 'Zlarior 50K', atlas: 'ATLAS 25K', rapid: 'Rapid EOD 25K', rapid2: 'Rapid EOD #2', rapid3: 'Rapid EOD #3', b25k_2: 'Zlarior 25K #2' };
  function isObj(x) { return x !== null && typeof x === 'object' && !Array.isArray(x); }
  function arr(x) { return Array.isArray(x) ? x : []; }
  function num(v) { return v == null || v === '' || !isFinite(+v) ? null : +v; }
  function ageText(s) {
    if (s == null) return '—';
    s = Math.max(0, Math.round(s));
    return s < 90 ? s + ' s' : s < 5400 ? Math.round(s / 60) + ' min' : s < 172800 ? Math.round(s / 3600) + ' h' : Math.round(s / 86400) + ' d';
  }
  // the public page never shows any part of an account id (lead 12-03), never BLITZ, no control characters
  function mask(t) {
    return String(t == null ? '' : t).replace(/[\x00-\x1f\x7f]/g, ' ')
      .replace(/\b[A-Z]{3,}[A-Z0-9_-]*?(?:…|\.\.\.)?\d{3,}\b/g, 'account').replace(/(?:…|\.\.\.)\d{3,}\b/g, 'account').replace(/\d{6,}/g, 'account')
      .replace(/\b(ATLAS|LIT) account\b/g, '$1').replace(/\baccount(?: account)+\b/g, 'account').replace(/\bBLITZ\b/gi, 'a paper lane').replace(/\s+/g, ' ').trim();
  }
  function cut(t, n) { t = String(t || ''); return t.length <= n ? t : t.slice(0, n - 1).replace(/\s+\S*$/, '') + '…'; }
  function clean(x, src) {   // one item, checked: real time, known level, plain text, masked
    if (!isObj(x)) return null;
    var t = num(x.t), lvl = LVLS.indexOf(x.lvl) >= 0 ? x.lvl : 'info', txt = cut(mask(x.txt), 120);
    if (t == null || !txt || HIDE.test(String(x.k || '')) || /blitz/i.test(String(x.txt || ''))) return null;
    if (t > 1e12) t = t / 1000;
    return { t: t, lvl: lvl, k: String(x.k || txt).slice(0, 60), txt: txt, fix: x.fix ? cut(mask(x.fix), 140) : null, src: x.src || src };
  }
  function postT(L) {
    var ts = [L.t, L.ext_t, isObj(L.reporter) ? L.reporter.t : null, isObj(L.pc) ? L.pc.t : null].map(num).filter(function (x) { return x != null; });
    return ts.length ? Math.max.apply(null, ts) : null;
  }

  // ------------------------------------------------------------------ derived from the current post (until upd / updates.json exist)
  function derive(L, now) {
    var out = [], t = postT(L);
    if (t == null) return out;
    var age = now - t, ck = isObj(L.ck) ? L.ck : {};
    function add(lvl, k, txt, fix) { out.push({ t: t, lvl: lvl, k: k, txt: txt, fix: fix || null, src: 'dashboard' }); }
    // 1 is the PC talking? (this one's time is NOW: it is about the silence itself)
    if (age > 3600) out.push({ t: now, lvl: 'bad', k: 'pc_silent', txt: 'The PC has not reported for ' + ageText(age) + '.', fix: 'Is the PC on and awake? On the PC: TRADE_HOME, press 1 (Status).', src: 'dashboard' });
    else if (age > 1200) out.push({ t: now, lvl: 'warn', k: 'pc_late', txt: 'The PC report is late (' + ageText(age) + ').', fix: null, src: 'dashboard' });
    else add('ok', 'pc_ok', 'The PC reports normally.');
    // 2 the PC's own "needs you" line
    if (isObj(ck.need) && ck.need.t) {
      var nt = mask(ck.need.t), i = nt.indexOf(': ');
      add('bad', 'need_' + String(ck.need.k || ''), i > 0 ? nt.slice(0, i) + '.' : nt, i > 0 ? nt.slice(i + 2) : null);
    }
    // 3 NinjaTrader
    var n = Array.isArray(ck.nt) ? ck.nt : null;
    if (n && n[0] === 0) add('bad', 'nt', 'NinjaTrader is closed.', 'Open NinjaTrader and log in.');
    else if (n && n[1] === 0) add('bad', 'nt', 'NinjaTrader is not connected.', 'NinjaTrader: Connections, connect your account.');
    else if (n && n[2] === 0) add('warn', 'nt', 'NinjaTrader will not log in by itself after a restart.', 'Control Center > Connections > Configure > tick "Connect on startup".');
    // 4 accounts armed (public labels; never BLITZ keys)
    var ar = isObj(L.ar) ? L.ar : {}, ks = Object.keys(ar).filter(function (k) { return !HIDE.test(k) && Array.isArray(ar[k]); });
    var off = ks.filter(function (k) { return !ar[k][1]; });
    off.forEach(function (k) { add('bad', 'arm_' + k, (NAMES[k] || 'An extra account') + ' is NOT armed.', 'On the PC: TRADE_HOME, press 2 and type your arm phrase yourself.'); });
    if (ks.length && !off.length) add('ok', 'armed', 'All ' + ks.length + ' accounts armed.');
    // 5 the MFFU 7-day clocks
    (isObj(L.k7) ? arr(L.k7.a) : []).forEach(function (x) {
      if (!isObj(x) || HIDE.test(String(x.id || '')) || (x.lvl !== 'warn' && x.lvl !== 'bad')) return;
      var left = num(x.left), nm = NAMES[x.id] || mask(x.nm || 'An account');
      add(x.lvl === 'bad' ? 'bad' : 'warn', 'k7_' + x.id, nm + ': ' + (left == null ? 'the 7-day clock is short' : left + ' day' + (left === 1 ? '' : 's') + ' left on the 7-day rule') + '.',
        x.on ? 'Keep-alive is on: it places 1 micro before the deadline.' : 'Turn keep-alive on for it (TRADE_HOME, press 3).');
    });
    // 6 pchealth's own red / amber checks that have a fix (one source of words with the PC Health page)
    var H = root.PCHEALTH;
    if (H && H.checks) {
      var seen = {}; out.forEach(function (x) { seen[x.k] = 1; });
      H.checks(L, { now: now }).checks.forEach(function (c) {
        if (c.id === 'report' || c.id === 'nt' || c.id === 'armed' || (c.state !== 'red' && c.state !== 'amber') || !c.fix || /^Nothing to do/i.test(c.fix)) return;
        if (seen['chk_' + c.id]) return;
        add(c.state === 'red' ? 'bad' : 'warn', 'chk_' + c.id, short(c), mask(c.fix));
      });
    }
    return out;
  }

  // pchealth's sentence -> one short plain line (owner: no walls of text; the full words stay on PC Health)
  function short(c) {
    var say = mask(c.say || '');
    if (/disagree/i.test(say)) return c.title + ': the check and the live state disagree.';
    var first = say.replace(/([.!?])\s[\s\S]*$/, '$1').replace(/^Old report:\s*/i, '');
    var low = first.toLowerCase(), tl = String(c.title || '').toLowerCase();
    return cut(low.indexOf('the ' + tl) === 0 || low.indexOf(tl) === 0 ? first : c.title + ': ' + first.charAt(0).toLowerCase() + first.slice(1), 80);
  }

  /** the merged list, newest first; ok items only when nothing is wrong (they are the "all good" proof, not noise) */
  function model(post, cloud, pushed, now) {
    now = num(now) != null ? +now : Date.now() / 1000;
    var L = isObj(post) ? post : null, by = {}, list = [];
    function take(x, src) { var c = clean(x, src); if (!c || c.t > now + 300 || now - c.t > 7 * 86400) return; var o = by[c.k]; if (!o || c.t >= o.t) by[c.k] = c; }
    if (L) arr(L.upd).forEach(function (x) { take(x, 'pc'); });
    if (isObj(cloud)) arr(cloud.items).forEach(function (x) { take(x, x && x.src ? x.src : 'claude'); });
    arr(pushed).forEach(function (x) { take(x, x && x.src ? x.src : 'dashboard'); });
    if (L) derive(L, now).forEach(function (x) { if (!by[x.k] || by[x.k].src === 'dashboard') take(x, 'dashboard'); });
    for (var k in by) list.push(by[k]);
    // same words twice (a PC item and a derived one): keep the newest
    var txtSeen = {};
    list.sort(function (a, b) { return b.t - a.t || RANK[b.lvl] - RANK[a.lvl]; });
    list = list.filter(function (x) { var key = x.txt.toLowerCase(); if (txtSeen[key]) return false; txtSeen[key] = 1; return true; });
    var problems = list.filter(function (x) { return x.lvl === 'bad' || x.lvl === 'warn'; });
    var worst = problems.reduce(function (m, x) { return RANK[x.lvl] > RANK[m] ? x.lvl : m; }, 'ok');
    var t = L ? postT(L) : null;
    return { none: !L && !list.length, items: list, problems: problems, worst: list.length ? worst : 'none', postAge: t != null ? now - t : null,
      say: !list.length ? 'No update yet' : problems.length ? problems.length + (problems.length === 1 ? ' thing needs' : ' things need') + ' a look' : 'All good' };
  }

  // ================================================================== DOM
  function el(tag, cls, txt) { var e = document.createElement(tag); if (cls) e.className = cls; if (txt != null) e.textContent = String(txt); return e; }
  function D() { return root.NQX && root.NQX.design; }
  var SRC_WORD = { pc: 'PC', claude: 'Claude', dashboard: 'Dashboard' };
  function ageChip(t, demo) {
    var X = D();
    if (X && X.age) return X.age(t * 1000, { fresh: 1200, stale: 3600, demo: demo }).el;
    return el('span', 'xu-age', demo ? 'DEMO' : ageText(Date.now() / 1000 - t));
  }
  function row(x, demo, full) {
    var r = el(full && x.fix ? 'details' : 'div', 'xu-it ' + x.lvl), top = full && x.fix ? el('summary') : r;
    top.appendChild(el('i', 'xu-dot'));
    var tx = el('span', 'xu-tx', x.txt); top.appendChild(tx);
    top.appendChild(ageChip(x.t, demo));
    if (top !== r) r.appendChild(top);
    if (full) {
      var meta = el('div', 'xu-meta'); meta.appendChild(el('span', 'xu-src', SRC_WORD[x.src] || 'PC'));
      if (x.fix) { var f = el('p', 'xu-fix'); f.appendChild(el('b', null, 'Fix ')); f.appendChild(document.createTextNode(x.fix)); r.appendChild(f); }
      r.appendChild(meta);
    }
    return r;
  }

  // shared state: one post, one cloud file, one pushed list for every card / feed on the page
  var S = { post: null, cloud: null, pushed: [], demo: false, subs: [], started: false, base: '', settled: false };   // settled = we KNOW whether there is a post
  // motion (v8 r2: a 156 ms frame): ONE model per change for every view (memo), the first-screen card draws now, the off-screen feed in
  // an idle slice; a cloud file that did not change triggers nothing
  var memo = { key: null, m: null };
  function current() {
    var now = Date.now() / 1000, key = [S.post ? postT(S.post) : 0, S.cloudKey || '', S.pushed.length && S.pushed[S.pushed.length - 1].t, S.pushed.length, S.settled, Math.floor(now / 30)].join('|');
    if (memo.key !== key) { memo.key = key; memo.m = model(S.post, S.cloud, S.pushed, now); }
    return memo.m;
  }
  var idle = root.requestIdleCallback ? function (f) { root.requestIdleCallback(f, { timeout: 600 }); } : function (f) { setTimeout(f, 60); };
  function notify() {
    S.subs.forEach(function (sub) {
      var run = function () { try { sub.draw(); } catch (e) { /* one view's bug never stops the others */ } };
      if (sub.later) idle(run); else run();
    });
  }
  function pick(f) { return isObj(f) ? (isObj(f.lite) ? f.lite : f.ck || f.t || f.ar ? f : null) : null; }
  function getJSON(url) { return fetch(url, { cache: 'no-store' }).then(function (r) { return r.ok ? r.json() : null; }).catch(function () { return null; }); }
  function shiftTimes(o, d) {
    if (Array.isArray(o)) return o.map(function (x) { return shiftTimes(x, d); });
    if (isObj(o)) { var r = {}; for (var k in o) r[k] = shiftTimes(o[k], d); return r; }
    return typeof o === 'number' && o > 1.7e9 && o < 2.2e9 ? o + d : o;
  }
  function start(ctx) {
    if (S.started) return; S.started = true;
    S.base = String(ctx.base || '').replace(/\/?$/, '/');
    if (ctx.demo) {
      S.demo = true;
      getJSON(S.base + 'x-system-demo.json').then(function (fx) {
        if (!fx) { S.settled = true; notify(); return; }
        var s = shiftTimes(fx, Math.round(Date.now() / 1000 - 240 - fx.anchor)); S.post = s.post; S.settled = true;
        if (ctx.demoGood) {   // lab only: the same post with every problem fixed, to show the ALL GOOD state
          var ck = {}; for (var k in S.post.ck) ck[k] = S.post.ck[k]; ck.need = null; ck.nt = [1, 1, 1];
          S.post = Object.assign({}, S.post, { ck: ck, sh: null, rd: null, rc: null });
        }
        notify();
      });
      return;
    }
    S.post = pick(ctx.feed);
    var Q = root.NQ_FEED;
    if (!S.post && Q && Q.cached) S.post = pick(Q.cached());
    if (Q && Q.on) Q.on(function (j) { var p = pick(j); if (p && (!S.post || (postT(p) || 0) >= (postT(S.post) || 0))) { S.post = p; S.settled = true; notify(); } });
    if (S.post) S.settled = true;
    function settle() { if (!S.settled) { S.settled = true; notify(); } }
    if (!S.post && Q && Q.latest) Q.latest().then(function (j) { var p = pick(j); if (p) { S.post = p; S.settled = true; notify(); } else settle(); }, settle);
    else if (!S.post && root.PC_FEED && root.PC_FEED.fetchLatest) root.PC_FEED.fetchLatest({ feedUrl: new URL(S.base + '../status_feed.json', location.href).href }).then(function (j) { var p = pick(j); if (p) { S.post = p; S.settled = true; notify(); } else settle(); }, settle);
    setTimeout(settle, 6000);
    function cloud() { getJSON(S.base + 'updates.json?t=' + Math.floor(Date.now() / 60000)).then(function (j) {
      if (!isObj(j) || !Array.isArray(j.items)) return;
      var k = (num(j.t) || 0) + ':' + j.items.length + ':' + (j.items[0] && j.items[0].t || 0);
      if (k === S.cloudKey) return;   // unchanged (the usual case, and the empty initial file): nothing to redraw
      S.cloudKey = k; S.cloud = j; if (j.items.length) notify();
    }); }
    cloud(); setInterval(function () { if (document.visibilityState !== 'hidden') cloud(); }, 10 * 60000);
    setInterval(function () { if (document.visibilityState !== 'hidden') notify(); }, 30000);   // the ages and the PC-silence item keep counting
  }

  /** the compact Command card */
  function okWord(x) {   // the ok items as 1-3 word chips
    return x.k === 'pc_ok' ? 'PC reporting' : x.k === 'armed' ? x.txt.replace(/^All (\d+) accounts armed\.$/, '$1 accounts armed') : cut(x.txt.replace(/\.$/, ''), 26);
  }
  function card(host, ctx) {
    ctx = ctx || {}; start(ctx);
    var lastT = null;
    function draw() {
      var m = current(), X = D();
      if (m.none && !S.settled) {   // still loading: hold the full card's size (motion: no jump when the post lands)
        var lw = el('div', 'xu-card none'); lw.setAttribute('aria-busy', 'true');
        if (X && X.holo) X.holo(lw, { z: 2 });
        var lh = el('div', 'xu-head'); lh.appendChild(el('i', 'xu-dot big')); lh.appendChild(el('b', 'xu-say', 'Updates')); lw.appendChild(lh);
        lw.appendChild(el('p', 'xu-none', 'Loading…'));
        host.textContent = ''; host.appendChild(lw); return;
      }
      if (m.none) {   // critic v8 r1: no post and nothing pushed = ONE quiet 52 px row, not a big empty card
        var r0 = el('a', 'xu-card xu-row0 none'); r0.href = '#system'; r0.setAttribute('aria-label', 'Updates: waiting for the PC. Open System.');
        r0.appendChild(el('i', 'xu-dot')); r0.appendChild(el('b', 'xu-r0t', 'Updates')); r0.appendChild(el('span', 'xu-r0s', 'waiting for the PC'));
        r0.appendChild(el('span', 'xu-go', '›'));
        host.textContent = ''; host.appendChild(r0); return;
      }
      var a = el('a', 'xu-card ' + m.worst); a.href = '#system'; a.setAttribute('aria-label', 'Updates: ' + m.say + '. Open the full list in System.');
      if (X && X.holo) X.holo(a, { z: 2 });
      var head = el('div', 'xu-head');
      head.appendChild(el('i', 'xu-dot big'));
      head.appendChild(el('b', 'xu-say', m.say));
      if (S.demo) head.appendChild(el('span', 'xu-demo', 'DEMO'));
      head.appendChild(el('span', 'xu-go', '›'));
      a.appendChild(head);
      if (m.problems.length) m.problems.slice(0, 3).forEach(function (x) { a.appendChild(row(x, S.demo, false)); });
      else if (m.items.length) {   // ALL GOOD: what was checked, as mint check chips (real ok items only) + when
        var oks = m.items.filter(function (x) { return x.lvl === 'ok'; }), chips = el('div', 'xu-oks');
        oks.slice(0, 4).forEach(function (x) {
          var c = el('span', 'xu-ok');
          if (X && X.icon) c.appendChild(X.icon('check')); else c.appendChild(el('i', 'xu-dot'));
          c.appendChild(document.createTextNode(okWord(x))); chips.appendChild(c);
        });
        a.appendChild(chips);
        var last = el('div', 'xu-last'); last.appendChild(el('span', null, 'Checked with the PC report'));
        last.appendChild(ageChip(m.items[0].t, S.demo)); a.appendChild(last);
        m.items.filter(function (x) { return x.lvl === 'info'; }).slice(0, 2).forEach(function (x) { a.appendChild(row(x, S.demo, false)); });
      } else a.appendChild(el('p', 'xu-none', 'Waiting for the first PC report.'));
      host.textContent = ''; host.appendChild(a);
      var pt = S.post ? postT(S.post) : null;   // a NEW post: the panel's refresh effect (scan + edge + specular sweep)
      if (X && X.scan && pt != null && lastT != null && pt > lastT) X.scan(a);
      lastT = pt;
    }
    S.subs.push({ draw: draw }); draw();
    return { refresh: draw };
  }

  /** the full feed (System) */
  function feed(host, ctx) {
    ctx = ctx || {}; start(ctx);
    var filter = 'problems';
    try { filter = localStorage.getItem('nqx.updates.f') || 'problems'; } catch (e) { /* private mode */ }
    function draw() {
      var m = current(), X = D();
      var p = el('section', 'x-card xu-feed ' + m.worst);
      if (X && X.holo) { X.holo(p, { z: 2 }); p.appendChild(el('span', 'x-micro xu-micro', 'From the PC, Claude and the dashboard')); }
      var h = el('div', 'xu-fh'), tt = el('h3', 'xu-title', 'Updates');
      if (X && X.icon) tt.insertBefore(X.icon('alert'), tt.firstChild);
      h.appendChild(tt);
      var seg = el('div', 'xu-seg'); seg.setAttribute('role', 'group'); seg.setAttribute('aria-label', 'Show');
      [['problems', 'Problems ' + m.problems.length], ['all', 'All ' + m.items.length]].forEach(function (f) {
        var b = el('button', 'xu-sb', f[1]); b.type = 'button'; b.setAttribute('aria-pressed', String(filter === f[0]));
        b.addEventListener('click', function () { filter = f[0]; try { localStorage.setItem('nqx.updates.f', filter); } catch (e) { /* private */ } draw(); });
        seg.appendChild(b);
      });
      h.appendChild(seg); p.appendChild(h);
      p.appendChild(el('p', 'xu-sum ' + m.worst, m.say + (S.demo ? ' · DEMO' : '')));
      var list = filter === 'all' ? m.items : m.problems, ul = el('div', 'xu-list');
      if (!list.length) ul.appendChild(el('p', 'xu-none', filter === 'all' ? 'No update yet: waiting for the first PC report.' : 'No problem right now. Verified:'));
      if (!list.length && filter !== 'all') m.items.filter(function (x) { return x.lvl === 'ok'; }).forEach(function (x) { ul.appendChild(row(x, S.demo, true)); });   // ALL GOOD: what was checked
      list.slice(0, 30).forEach(function (x) { ul.appendChild(row(x, S.demo, true)); });
      p.appendChild(ul);
      host.textContent = ''; host.appendChild(p);
    }
    S.subs.push({ draw: draw, later: true }); idle(draw);   // below the fold (System): never in the first screen's frame
    return { refresh: draw };
  }

  /** other lanes: push one item ({t, lvl, k, txt, fix?, src?}); same k = replaced by the newer one */
  function push(item) {
    var c = clean(item, 'dashboard'); if (!c) return false;
    S.pushed = S.pushed.filter(function (x) { return x.k !== c.k; }).concat([c]).slice(-40);
    notify(); return true;
  }

  /** remove a pushed item when its source recovers (ports: clear('ports:bars')) */
  function clear(k) { var n = S.pushed.length; S.pushed = S.pushed.filter(function (x) { return x.k !== String(k); }); if (S.pushed.length !== n) notify(); return S.pushed.length !== n; }

  // frame's slot calls NQX.updates.mount(el, ctx): the Command card
  NQX.updates = { mount: card, card: card, feed: feed, push: push, clear: clear, model: model, mask: mask, _state: S };
  try { root.dispatchEvent(new Event('nqx-updates-ready')); } catch (e) { /* node / old browser */ }
  if (typeof module !== 'undefined' && module.exports) module.exports = NQX.updates;
})(typeof window !== 'undefined' ? window : globalThis);
