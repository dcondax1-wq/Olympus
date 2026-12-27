// STRATEGY HEALTH card on the NQ page (night-d-polish 2026-12-10, lead's add-on). Reads ../aegis/data/health.json (the AEGIS lane envelope:
// headline, verdict, generated, cards[{label,value,note,level}]); falls back to health.fixture.json (shown as EXAMPLE) when that lane ships one.
// Neither file = the card stays hidden. Read only, textContent only, one small GET. Real data only: nothing here is computed or invented.
(function () {
  'use strict';
  var box = document.getElementById('stratHealth');
  if (!box) return;
  var LV = { ok: 1, warn: 1, bad: 1, info: 1 };
  function el(t, c, x) { var e = document.createElement(t); if (c) e.className = c; if (x != null) e.textContent = String(x); return e; }
  function get(u) { return fetch(u, { cache: 'no-cache' }).then(function (r) { return r.ok ? r.json() : null; }).catch(function () { return null; }); }
  // an audit older than 10 days says nothing about today (it still said "7 live signals" from Dec 10): the card steps aside, the full audit keeps it
  function ok(j) { return j && typeof j === 'object' && Array.isArray(j.cards) && j.cards.length && !(Date.now() - Date.parse(j.generated) > 10 * 86400000); }
  function stamp(g) {
    var t = Date.parse(g); if (!isFinite(t)) return { text: 'time unknown', old: true };
    var s = Math.max(0, (Date.now() - t) / 1000), ago = s < 5400 ? Math.round(s / 60) + ' min ago' : s < 172800 ? Math.round(s / 3600) + ' h ago' : Math.round(s / 86400) + ' days ago', et = '';
    try { et = new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit' }).format(new Date(t)) + ' ET · '; } catch (e) { /* no zone */ }
    return { text: et + ago, old: s > 36 * 3600 };
  }
  /* the audit's short codes in plain words; a long note ends at a word */
  function plain(n) {
    var MO = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'], md = function (m, d) { return MO[+m - 1] + ' ' + (+d); };
    var t = String(n || '').replace(/backtest mfe\b/g, 'winners run less far').replace(/backtest frequency\b/g, 'fewer trades than usual')
      .replace(/Backtest last (\d+) signals \d{4}-(\d\d)-(\d\d)\.\.\d{4}-(\d\d)-(\d\d): (-?\$[\d,]+)/, function (_, k, a, b, c, d, u) { return 'Last ' + k + ' backtest trades (' + md(a, b) + ' to ' + md(c, d) + '): ' + u; })
      .replace(/\bfixed (\$\d+) risk/, '$1 risk each').replace(/;? live signals in the repo.*$/, '');
    return t.length > 170 ? t.slice(0, 169).replace(/\s+\S*$/, '') + '…' : t.charAt(0).toUpperCase() + t.slice(1);
  }
  function draw(j, example) {
    box.textContent = '';
    var h = el('div', 'sh-h'); h.appendChild(el('h2', null, 'Strategy health'));
    var st = stamp(j.generated); h.appendChild(el('span', 'sh-age' + (example || st.old ? ' old' : ''), (example ? 'EXAMPLE · ' : 'as of ') + st.text)); box.appendChild(h);
    if (j.headline) box.appendChild(el('p', 'sh-say', String(j.headline).slice(0, 220)));
    var g = el('div', 'sh-g');
    j.cards.slice(0, 4).forEach(function (c) {
      if (!c || c.value == null) return;
      var d = el('div', 'sh-c ' + (LV[c.level] ? c.level : 'info'));
      d.appendChild(el('span', 'sh-l', String(c.label || '').slice(0, 40))); d.appendChild(el('b', 'sh-v', String(c.value).slice(0, 30)));
      if (c.note) d.appendChild(el('small', 'sh-n', plain(c.note)));
      g.appendChild(d);
    });
    box.appendChild(g);
    if (j.verdict) box.appendChild(el('p', 'sh-vd', 'Verdict: ' + String(j.verdict).slice(0, 80)));
    var a = el('a', 'sh-a', 'Full audit ›'); a.href = '../aegis/audit.html'; box.appendChild(a);
    box.style.removeProperty('display'); box.hidden = false;
  }
  /* no card today: give back the space index.html holds for it now, not when its 9 s timer ends (the page jumped 549 px under his thumb);
     what is on the screen stays where it is */
  function release() {
    var n = box.nextElementSibling, above = box.getBoundingClientRect().bottom <= 0, y = n ? n.getBoundingClientRect().top : 0;
    box.style.setProperty('display', 'none', 'important');
    var by = n ? n.getBoundingClientRect().top - y : 0;
    if (above && Math.abs(by) > 1) window.scrollBy({ top: by, behavior: 'instant' });
  }
  get('../aegis/data/health.json').then(function (j) {
    if (ok(j)) return draw(j, false);
    return get('../aegis/data/health.fixture.json').then(function (f) { if (ok(f)) draw(f, true); else release(); });
  });
})();
