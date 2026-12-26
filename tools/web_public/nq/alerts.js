// ALERTS CENTER page (h7-alertlog 2026-12-02): renders ALERTS_CORE.view(). textContent only; GET only (the site's status_feed.json and
// the PC's public ntfy topic). The notices it saw stay on this phone (localStorage, 14 days) so the list grows past the 12-hour window.
(function () {
  'use strict';
  var C = window.ALERTS_CORE, KEY = 'olympus.alerts.v1', FKEY = 'olympus.alerts.filter';
  function lget(k) { try { var s = localStorage.getItem(k); return s ? JSON.parse(s) : null; } catch (e) { return null; } }
  function lset(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) { /* private mode: this visit only */ } }
  var now = function () { return Date.now() / 1000; };
  var list = C.merge(lget(KEY) || [], [], now()), filter = lget(FKEY) || 'all', newest = 0, loaded = false, off = [];
  var DOWN = /bot server is down|bot (?:is )?(?:stopped|down)|bots back|bots_back|server (?:is )?down|PC silent/i;
  function resting() { try { return off.indexOf(new Date().toLocaleDateString('en-CA', { timeZone: 'America/New_York' })) >= 0; } catch (e) { return false; } }   // a day he switched the PC off on purpose
  function el(tag, cls, txt) { var e = document.createElement(tag); if (cls) e.className = cls; if (txt != null) e.textContent = txt; return e; }
  function render() {
    var v = C.view(list, filter, now()), log = document.getElementById('log');
    log.textContent = '';
    v.rows.forEach(function (r, i) {
      var li = el('li', r.cat + (r.good ? ' good' : '') + (r.bad ? ' bad' : '')); li.style.setProperty('--i', Math.min(i, 20));
      li.appendChild(el('span', 'ic' + (r.cat === 'trades' && /closed/i.test(r.text) && /[-−]\$/.test(r.text) ? ' down' : r.cat === 'problems' && /\bok\)/i.test(r.text) ? ' over' : ''), r.icon)); li.appendChild(el('div', 'tm', r.when + ' · ' + r.cat)); li.appendChild(el('div', 'tx', r.text));
      log.appendChild(li);
    });
    document.getElementById('empty').hidden = !!v.rows.length || !loaded;
    Array.prototype.forEach.call(document.querySelectorAll('#chips .chip'), function (b) {
      var f = b.getAttribute('data-f'); b.setAttribute('aria-pressed', String(f === v.filter)); b.querySelector('span').textContent = String(v.counts[f] || 0);
    });
    var op = C.openProblem(list, now()), p = op.open, rest = resting() && (!p || DOWN.test(p.text)); if (rest) p = null;   // a problem a later "Bot started" answered is not shown as open
    document.getElementById('say').textContent = !list.length ? (loaded ? (resting() ? 'Quiet: the PC is off today, your choice.' : 'No notices from the PC yet.') : 'Loading the bot\'s notices...')
      : (list.length > C.SHOW ? 'The last ' + C.SHOW + ' notices' : list.length + ' notice' + (list.length === 1 ? '' : 's')) + (p ? '. A problem ' + C.when(p.t, now()) + ': tap Problems.' : op.fixed ? '. No open problem: the last one (' + C.when(op.fixed.t, now()) + ') was fixed ' + C.when(op.fixed.by, now()) + '.' : rest ? '. PC off today, your choice.' : '. No problem in the last 24 hours.');
    document.getElementById('meta').textContent = newest ? 'Newest PC post ' + C.when(newest, now()) + '. Kept on this phone: ' + list.length + '.' : (loaded ? 'The PC keeps 12 hours of notices online; none is newer than that, and this phone has none saved.' : '');
  }
  function take(posts) {
    var fresh = [];
    posts.forEach(function (p) { if (p && +p.t) { newest = Math.max(newest, +p.t); fresh = fresh.concat(C.extract(p)); } });
    list = C.merge(list, fresh, now()); lset(KEY, list); render();
  }
  function history() {
    var F = window.PC_FEED;
    fetch('../status_feed.json', { cache: 'no-cache' }).then(function (r) { return r.ok ? r.json() : null; }).then(function (cfg) {
      if (!cfg || !cfg.topic || !/^[A-Za-z0-9_-]{1,64}$/.test(String(cfg.topic))) return null;
      var base = String(cfg.ntfy || 'https://ntfy.sh').replace(/\/+$/, '');
      if (!/^https:\/\//.test(base)) return null;
      return fetch(base + '/' + encodeURIComponent(cfg.topic) + '/json?poll=1&since=12h', { cache: 'no-store' }).then(function (r) { return r.ok ? r.text() : ''; }).then(function (t) {
        var ks = F && F.feedKeys ? F.feedKeys(cfg) : [];
        return ks.length && F.keepSigned ? F.keepSigned(t, ks) : t;     // only the PC's own signed lines, like every NQ page
      });
    }).then(function (t) { loaded = true; if (t) take(C.posts(t)); else render(); }, function () { loaded = true; render(); });
  }
  document.getElementById('chips').addEventListener('click', function (ev) {
    var b = ev.target.closest ? ev.target.closest('.chip') : null; if (!b) return;
    filter = b.getAttribute('data-f'); lset(FKEY, filter); render();
  });
  render();
  fetch('../pc_off.json', { cache: 'no-cache' }).then(function (r) { return r.ok ? r.json() : null; }).then(function (o) { if (o && Array.isArray(o.days)) { off = o.days.map(String); render(); } }, function () {});
  var NQF = window.NQ_FEED;   // the shared feed: the kept post at once + every newer one (its brd / at / ck blocks)
  if (NQF) { var c = NQF.cached(); if (c) take([c]); NQF.on(function (j) { if (j) take([j]); }); NQF.latest().then(function (j) { loaded = true; if (j) take([j]); else render(); }, function () {}); }
  else if (window.PC_FEED) window.PC_FEED.fetchLatest({ feedUrl: new URL('../status_feed.json', location.href).href }).then(function (j) { loaded = true; if (j) take([j]); else render(); }, function () { loaded = true; render(); });
  history();
  setInterval(function () { if (document.visibilityState !== 'hidden') history(); }, 5 * 60000);
})();
