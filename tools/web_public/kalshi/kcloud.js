/* K8 cloud paper card (lead 2026-12-10, owner: "Kalshi without me, PC 100%").
 * tools/kalshi_cloud.py runs the K8 clock legs in PAPER from a scheduled Claude cloud session every weekday (public Kalshi prices,
 * no key, no orders), commits tools/web_public/kalshi/cloud_paper.json onto Olympus pc AND pushes the same file to the site
 * (kalshi_cloud.py --commit --pages), so this card reads only this site's own copy, like the rest of the page (never raw / API).
 * Text only (textContent), never HTML from the file. */
(function () {
  'use strict';
  var box = document.getElementById('kcloud');
  if (!box) return;
  var $ = function (id) { return document.getElementById(id); };
  var money = function (v) {
    var n = Number(v);
    if (!isFinite(n)) return '—';
    var s = '$' + Math.abs(n).toFixed(2);
    return n > 0 ? '+' + s : n < 0 ? '−' + s : s;
  };
  async function get(url) {
    var ac = typeof AbortController === 'function' ? new AbortController() : null;
    var tm = setTimeout(function () { if (ac) ac.abort(); }, 8000);
    try {
      var r = await fetch(url, { cache: 'no-cache', signal: ac ? ac.signal : undefined });
      if (!r || !r.ok) return null;
      var j = await r.json();
      return j && typeof j === 'object' && Array.isArray(j.rows) ? j : null;
    } catch (_) { return null; } finally { clearTimeout(tm); }
  }
  function el(tag, cls, text) { var e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; }
  function row(r) {                                  /* the K8 today list's look (kalshi.css .k8t-l): time | leg | result */
    var bet = r.kind === 'bet', won = r.result === 'won', lost = r.result === 'lost';
    var li = el('li', bet ? (won ? 'w' : lost ? 'l' : '') : 'sk');
    li.appendChild(el('span', '', r.open_et || ''));
    li.appendChild(el('span', '', String(r.name || r.leg || 'bet').split(' ').slice(0, 2).join(' ')
      + (r.live_leg === false ? ' (paper-only leg)' : '') + (bet ? '' : ' · ' + (r.why || r.kind || 'skip'))));
    li.appendChild(el('em', '', bet ? (won || lost ? money(r.pnl) : 'open') : 'skip'));
    return li;
  }
  async function draw() {
    var d = await get('cloud_paper.json');
    if (!d) { $('kcloud-age').textContent = 'no cloud runs yet'; return; }
    var L = d.live_legs || {}, A = d.all_legs || {}, st = d.stops || {};
    $('kcloud-age').textContent = d.updated_et ? 'updated ' + d.updated_et : '';
    $('kcloud-sum').textContent = 'K8 on paper, its main bets: ' + (L.bets || 0) + ' bets, ' + (L.won || 0) + ' won, ' + money(L.net_usd)
      + ' · with the paper-only ones: ' + (A.bets || 0) + ' bets, ' + money(A.net_usd)
      + (st.killed ? ' · STOPPED: ' + (st.kill_words || 'a stop was hit') : '');
    var n = Number(L.bets) || 0, w = Number(L.won) || 0, av = Number(((st.avg_price || {}).avg)), f = $('kcloud-luck');
    if (f && n && av > 0 && av < 1) {                /* could it be luck: the 95% (Wilson) range of the win rate against the break-even */
      var p = w / n, z = 1.96, m = p + z * z / (2 * n), h = z * Math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)), q = 1 + z * z / n;
      var lo = (m - h) / q, hi = (m + h) / q, need = av + 0.07 * av * (1 - av);
      f.textContent = 'Needs ' + Math.round(need * 100) + '% wins to break even. ' + w + ' of ' + n + ' fits a true rate from ' + Math.round(lo * 100) + '% to ' + Math.round(hi * 100) + '%'
        + (lo <= need ? ': this can be luck.' : ': better than luck so far, on few bets.');
    }
    var ul = $('kcloud-l');
    ul.textContent = '';
    var last = (d.rows[d.rows.length - 1] || {}).day || '';
    if (last) ul.appendChild(el('li', 'hd', 'Last run ' + last.slice(5).replace('-', '/')));
    d.rows.filter(function (r) { return r && r.day === last; }).forEach(function (r) { ul.appendChild(row(r)); });
    box.hidden = false;
  }
  draw();
})();
