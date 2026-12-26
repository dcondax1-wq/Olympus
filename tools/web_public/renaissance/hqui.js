// BOTS HQ + MFFU CENTER: the shared page part (fetch + small DOM helpers). Text only (textContent, never HTML from data); GET only;
// no storage writes. The pure numbers are hqcore.js (window.HQ_CORE). Loads the PC's status post with ../pc_feed.js (the same reader every page
// uses) and the published files; each can be missing: the page then says so.
(function (root) {
  'use strict';
  const H = root.HQ_CORE;
  try {   // the hidden bots: the last list an Olympus page saw (main.js keeps it in localStorage 'oly.hiddenBots'; read only here)
    const s = root.localStorage && root.localStorage.getItem('oly.hiddenBots');
    if (s && H && H.hide) H.hide(JSON.parse(s));
  } catch (e) { /* none known: the accounts / trades allow list still keeps every hidden bot off */ }
  function el(tag, cls, text) { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = String(text); return e; }
  function clear(e) { while (e && e.firstChild) e.removeChild(e.firstChild); return e; }
  const $ = (id) => document.getElementById(id);
  async function getJSON(path, ms) {
    try {
      const c = new AbortController(), tm = setTimeout(() => c.abort(), ms || 8000);
      const r = await fetch(path + (path.indexOf('?') >= 0 ? '&' : '?') + 't=' + Math.floor(Date.now() / 60000), { cache: 'no-store', signal: c.signal });
      clearTimeout(tm); return r.ok ? await r.json() : null;
    } catch (e) { return null; }
  }
  async function liteFeed() {
    const F = root.PC_FEED;
    if (!F || typeof F.fetchLatest !== 'function') return null;
    try { return await Promise.race([F.fetchLatest({ feedUrl: '../status_feed.json' }), new Promise((r) => setTimeout(() => r(null), 7000))]); } catch (e) { return null; }
  }
  /** needs: list of 'trades' | 'review' | 'news' | 'money' | 'replay' | 'board' | 'goals' */
  async function load(needs) {
    const P = { trades: '../trading/trades.json', review: '../nq/week_review.json', news: '../nq/news_week.json', money: '../money/truth.json', replay: '../nq/replay/index.json', board: '../board/board.json', goals: '../business/goals.json' };
    const keys = needs.filter((k) => P[k]);
    const got = await Promise.all([liteFeed()].concat(keys.map((k) => getJSON(P[k]))));
    const raw = { lite: got[0] };
    keys.forEach((k, i) => { raw[k] = got[i + 1]; });
    return raw;
  }
  function kv(box, rows) {
    const g = el('div', 'kv');
    for (const r of rows) { if (!r) continue; const d = el('div'); d.appendChild(el('span', '', r[0])); d.appendChild(el('b', r[2] || '', r[1])); g.appendChild(d); }
    box.appendChild(g); return g;
  }
  function tile(box, label, value, cls, small) {
    const t = el('div', 'tile'); t.appendChild(el('span', '', label)); t.appendChild(el('b', cls || '', value)); if (small) t.appendChild(el('small', '', small)); box.appendChild(t); return t;
  }
  function badge(kind, text) { return el('span', 'badge ' + kind, text); }
  function head(box, title, right) {
    const h = el('div', 'hd'); h.appendChild(el('h2', '', title)); if (right) h.appendChild(right); box.appendChild(h); return h;
  }
  function fresh(F) {
    const f = $('fresh'), t = $('freshT'); if (!f || !t) return;
    t.textContent = F.text; f.classList.toggle('ok', F.state === 'live');
  }
  function tabs(box, items, current, onPick) {
    clear(box);
    for (const it of items) {
      const b = el('button'); b.type = 'button'; b.setAttribute('role', 'tab'); b.setAttribute('aria-selected', it.key === current ? 'true' : 'false'); b.dataset.k = it.key;
      if (it.tone != null) b.appendChild(el('i', 'dot t-' + it.tone));
      b.appendChild(el('span', '', it.label));
      b.addEventListener('click', () => onPick(it.key));
      box.appendChild(b);
    }
    const on = box.querySelector('[aria-selected="true"]');
    if (on && box.scrollWidth > box.clientWidth) { try { box.scrollLeft = Math.max(0, on.offsetLeft - box.clientWidth / 2 + on.offsetWidth / 2); } catch (e) { /* old browser */ } }
  }
  function setQuery(k, v) {
    try { const u = new URL(location.href); if (v) u.searchParams.set(k, v); else u.searchParams.delete(k); history.replaceState(null, '', u.pathname + u.search + u.hash); } catch (e) { /* file:// */ }
  }
  function query(k) { try { return new URLSearchParams(location.search).get(k); } catch (e) { return null; } }
  /** a tiny equity line (closed trades, sim) */
  function spark(svgBox, values) {
    const NS = 'http://www.w3.org/2000/svg', s = document.createElementNS(NS, 'svg');
    s.setAttribute('class', 'spark'); s.setAttribute('viewBox', '0 0 300 64'); s.setAttribute('preserveAspectRatio', 'none'); s.setAttribute('role', 'img');
    const v = [0].concat(values), lo = Math.min(...v), hi = Math.max(...v), sp = hi - lo || 1;
    const pts = v.map((x, i) => [(i / Math.max(1, v.length - 1)) * 300, 58 - ((x - lo) / sp) * 52]);
    const z = 58 - ((0 - lo) / sp) * 52;
    const base = document.createElementNS(NS, 'line'); base.setAttribute('x1', '0'); base.setAttribute('x2', '300'); base.setAttribute('y1', String(z)); base.setAttribute('y2', String(z));
    base.setAttribute('stroke', 'rgba(134,137,140,.25)'); base.setAttribute('stroke-dasharray', '3 4'); s.appendChild(base);
    const p = document.createElementNS(NS, 'polyline'); p.setAttribute('points', pts.map((q) => q[0].toFixed(1) + ',' + q[1].toFixed(1)).join(' '));
    p.setAttribute('fill', 'none'); p.setAttribute('stroke', v[v.length - 1] >= 0 ? '#77db89' : '#F0968F'); p.setAttribute('stroke-width', '2.2'); p.setAttribute('stroke-linejoin', 'round'); p.setAttribute('vector-effect', 'non-scaling-stroke');
    s.appendChild(p); s.setAttribute('aria-label', 'Closed-trade P&L line, ' + values.length + ' trades');
    svgBox.appendChild(s);
  }
  root.HQ_UI = { el, clear, $, getJSON, load, kv, tile, badge, head, fresh, tabs, setQuery, query, spark, H };
})(window);
