// STRATEGY HEALTH card on the NQ page (night-d-polish 2026-12-10, lead's add-on). Reads ../aegis/data/health.json (the AEGIS lane envelope:
// headline, verdict, generated, cards[{label,value,note,level}]). No real file = the card stays hidden (2026-12-26: it used to show the lane's
// made-up example, 'Verdict: HEALTHY', on the published page). Read only, textContent only, one small GET. Nothing here is computed or invented.
(function () {
  'use strict';
  var box = document.getElementById('stratHealth');
  if (!box) return;
  var LV = { ok: 1, warn: 1, bad: 1, info: 1 };
  function el(t, c, x) { var e = document.createElement(t); if (c) e.className = c; if (x != null) e.textContent = String(x); return e; }
  function get(u) { return fetch(u, { cache: 'no-cache' }).then(function (r) { return r.ok ? r.json() : null; }).catch(function () { return null; }); }
  function ok(j) { return j && typeof j === 'object' && Array.isArray(j.cards) && j.cards.length; }
  function stamp(g) {
    var t = Date.parse(g); if (!isFinite(t)) return { text: 'time unknown', old: true };
    var s = Math.max(0, (Date.now() - t) / 1000), ago = s < 5400 ? Math.round(s / 60) + ' min ago' : s < 172800 ? Math.round(s / 3600) + ' h ago' : Math.round(s / 86400) + ' days ago', et = '';
    try { et = new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit' }).format(new Date(t)) + ' ET · '; } catch (e) { /* no zone */ }
    return { text: et + ago, old: s > 36 * 3600 };
  }
  function draw(j) {
    box.textContent = '';
    var h = el('div', 'sh-h'); h.appendChild(el('h2', null, 'Strategy health'));
    var st = stamp(j.generated); h.appendChild(el('span', 'sh-age' + (st.old ? ' old' : ''), 'as of ' + st.text)); box.appendChild(h);
    if (j.headline) box.appendChild(el('p', 'sh-say', String(j.headline).slice(0, 220)));
    var g = el('div', 'sh-g');
    j.cards.slice(0, 4).forEach(function (c) {
      if (!c || c.value == null) return;
      var d = el('div', 'sh-c ' + (LV[c.level] ? c.level : 'info'));
      d.appendChild(el('span', 'sh-l', String(c.label || '').slice(0, 40))); d.appendChild(el('b', 'sh-v', String(c.value).slice(0, 30)));
      if (c.note) d.appendChild(el('small', 'sh-n', String(c.note).slice(0, 90)));
      g.appendChild(d);
    });
    box.appendChild(g);
    if (j.verdict) box.appendChild(el('p', 'sh-vd', 'Verdict: ' + String(j.verdict).slice(0, 80)));
    var a = el('a', 'sh-a', 'Full audit ›'); a.href = '../aegis/audit.html'; box.appendChild(a);
    box.hidden = false;
  }
  get('../aegis/data/health.json').then(function (j) { if (ok(j)) draw(j); });
})();
