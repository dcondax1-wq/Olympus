// Glance page (widget/glance.html): draws OLY_WIDGET's model as a big Home Screen card. Refreshes every 60 s while open and when the
// app comes back to the front. Text only through textContent; the SVG rings are built with createElementNS. Last good copy in
// localStorage (wrapped in try/catch), shown as CACHED with its age when the phone is offline.
(function () {
  'use strict';
  const W = window.OLY_WIDGET;
  if (!W) return;
  const $ = (id) => document.getElementById(id);
  const KEY = 'oly.glance.v1';
  const NS = 'http://www.w3.org/2000/svg';
  const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
  const sgn = (v) => (typeof v === 'number' && v < 0 ? 'down' : typeof v === 'number' && v > 0 ? 'up' : 'soft');
  let last = null, drawn = !!(window.OlyOnce && window.OlyOnce.instant);   // the rings fill once per app open, not on every refresh
  const cap = (t) => (t ? t.charAt(0).toUpperCase() + t.slice(1) + (/[.!?]$/.test(t) ? '' : '.') : '');

  function ring(frac) {
    const r = 26, C = 2 * Math.PI * r, f = typeof frac === 'number' ? Math.max(0, Math.min(1, frac)) : 0;
    const s = document.createElementNS(NS, 'svg');
    s.setAttribute('viewBox', '0 0 64 64'); s.setAttribute('class', 'ring'); s.setAttribute('role', 'img');
    s.setAttribute('aria-label', typeof frac === 'number' ? 'Drawdown room left ' + Math.round(f * 100) + ' percent' : 'Drawdown room unknown');
    const mk = (cls) => { const c = document.createElementNS(NS, 'circle'); c.setAttribute('cx', 32); c.setAttribute('cy', 32); c.setAttribute('r', r); c.setAttribute('class', cls); return c; };
    const tr = mk('tr'), fg = mk('fg');
    fg.setAttribute('stroke', f < 0.35 ? 'var(--bad-fill)' : f < 0.6 ? 'var(--warn)' : 'var(--good-fill)');
    fg.setAttribute('stroke-dasharray', C.toFixed(2));
    fg.setAttribute('stroke-dashoffset', (drawn ? C * (1 - f) : C).toFixed(2));
    s.append(tr, fg);
    const t = document.createElementNS(NS, 'text'); t.setAttribute('x', 32); t.setAttribute('y', 29); t.textContent = typeof frac === 'number' ? Math.round(f * 100) + '%' : '—';
    const l = document.createElementNS(NS, 'text'); l.setAttribute('x', 32); l.setAttribute('y', 43); l.setAttribute('class', 'lb'); l.textContent = 'ROOM';
    s.append(t, l);
    if (!drawn) requestAnimationFrame(() => requestAnimationFrame(() => fg.setAttribute('stroke-dashoffset', (C * (1 - f)).toFixed(2))));
    return s;
  }
  function kv(label, value, cls) { const d = el('div'); d.append(el('small', null, label), el('b', cls || null, value)); return d; }

  function acct(c) {
    const row = el('div', 'acct');
    row.append(ring(c.room_frac));
    const body = el('div');
    const nm = el('div', 'nm');
    nm.append(el('span', null, c.name)); if (c.badge !== 'REPORT') nm.append(el('span', 'tag ' + (c.badge === 'LIVE' ? 'live' : 'paper'), c.badge));
    if (c.funded) nm.append(el('span', 'tag bt', 'FUNDED'));
    body.append(nm, el('div', 'bal num', W.usd(c.balance)));
    const g = el('div', 'kv3');
    if (c.badge !== 'REPORT') g.append(kv('today', W.usd(c.today, true), sgn(c.today))); else g.style.gridTemplateColumns = 'repeat(2, minmax(0, 1fr))';
    g.append(kv(c.to_go == null && c.funded ? 'to payout' : c.to_label, c.to_go == null && c.funded ? 'see Payouts' : W.usd(c.to_go), 'gold'), kv('room left', W.usd(c.room), c.room_frac != null && c.room_frac < 0.35 ? 'down' : ''));
    body.append(g);
    const b = el('div', 'bar'); b.setAttribute('role', 'progressbar'); b.setAttribute('aria-label', c.to_label);
    const pct = c.progress != null ? Math.round(c.progress * 100) : 0;
    b.setAttribute('aria-valuenow', String(pct)); b.setAttribute('aria-valuemin', '0'); b.setAttribute('aria-valuemax', '100');
    const i = el('i'); i.style.setProperty('--w', pct + '%'); b.append(i);
    body.append(b, el('p', 'wait', (c.under ? W.usd(c.under) + ' under its start. ' : c.progress != null ? pct + '% of the way ' + c.to_label.replace('to ', 'to the ') + '. ' : '') + cap(c.window || c.waiting || '')));
    row.append(body);
    return row;
  }

  function draw(d) {
    const m = d.m, now = d.now;
    const src = $('src');
    if (!m) { src.textContent = 'OFFLINE'; src.className = 'tag bad'; $('accts').replaceChildren(el('p', 'muted', 'No numbers yet: no signal and no saved copy. Pull to refresh when you are online.')); return; }
    src.textContent = m.src === 'PC' ? (m.stale ? 'PC · OLD' : 'LIVE · PC') : m.src === 'REPORT' ? 'LAST REPORT' : m.src === 'SITE' ? 'PAPER · SITE' : 'CACHED';
    src.className = 'tag ' + (m.src === 'PC' && !m.stale ? 'live' : m.src === 'CACHED' ? 'cached' : m.src === 'REPORT' ? 'bt' : 'paper');
    const t = $('today'); t.textContent = m.src === 'REPORT' && m.rest ? 'No trades' : W.usd(m.today, true); t.className = 'g-big num ' + sgn(m.today);
    $('pcDot').className = 'dot ' + (m.pc.level || 'warn');
    $('pcLabel').textContent = m.pc.label;
    $('model').textContent = m.pc.model || '';
    const box = $('accts');
    box.replaceChildren(...(m.accounts.length ? m.accounts.map(acct) : [el('p', 'muted', 'The PC has not posted account numbers yet.')])); drawn = true;
    const k = d.kalshi;
    $('kNext').textContent = k ? k.text + ' · ' + k.name : 'No window in the next week';
    $('kIn').textContent = k ? 'in ' + (k.in_s < 3600 ? Math.max(1, Math.round(k.in_s / 60)) + ' min' : Math.round(k.in_s / 3600) + ' h') : '';
    const kp = d.kpaper;
    const kb = d.kbal;   // cities3: the Kalshi bot's real balance + today when kalshi.json has them
    $('kPaper').textContent = (kb ? 'Balance $' + kb.balance.toFixed(2) + (kb.today != null ? ', today ' + W.usd(kb.today, true) : '') + (kb.age_s != null ? ' (' + W.ago(kb.age_s) + ')' : '') + '. ' : '') + (kp ? 'Paper rewards so far: ' + W.usd(kp.net, true) + (kp.per100 != null ? ' ($' + kp.per100.toFixed(2) + ' a day per $100)' : '') + (kp.t ? ', updated ' + W.ago(now - kp.t) : '') : 'No fresh paper result this week.');
    const A = window.OLY_AGE, ageEl = $('age');   // olympus2: the site-wide data-age chip (age.js) when it is there
    if (A && A.chip && m.t) { A.chip(ageEl, now - m.t, m.src === 'PC' ? 'pc' : 'daily'); ageEl.id = 'age'; ageEl.textContent = (m.src === 'PC' || m.src === 'REPORT' ? 'PC report ' : m.src === 'SITE' ? 'Site copy ' : 'Saved copy ') + ageEl.textContent; }
    else ageEl.textContent = (m.src === 'PC' || m.src === 'REPORT' ? 'PC posted ' : m.src === 'SITE' ? 'Site built ' : 'Saved ') + (m.t ? W.ago(now - m.t) : '—');
    $('upd').textContent = 'Checked ' + new Date(now * 1000).toLocaleTimeString('en-US', { timeZone: 'America/New_York', hour: 'numeric', minute: '2-digit' }) + ' ET';
    $('app').setAttribute('aria-busy', 'false');
  }

  // the PC is quiet (off by choice, paused): its last report on the Board, through JARVIS's own reader (../jarvis/now.js), with its date
  async function report() {
    const n = await (await import('../jarvis/now.js?v=11')).createNow({ live: () => null }).night();
    if (!n.rows.length) return null;
    return { src: 'REPORT', stale: true, rest: n.off, t: Math.max(...n.rows.map((r) => r.t || 0)) || null, today: null, asOf: n.asOf,
      pc: { label: n.off ? 'PC off (your choice)' : 'PC quiet', level: n.off ? 'rest' : 'warn', model: [n.offText, n.pauseText].filter(Boolean).join(' ') },
      accounts: n.rows.map((r) => ({ name: r.name.replace(' funded', ''), badge: 'REPORT', funded: r.funded, balance: r.balance, today: null, to_go: r.go, to_label: r.funded ? 'to payout' : 'to pass', room: r.room, room_frac: r.frac, waiting: '', under: !r.funded && r.balance < (r.max === 2000 ? 50000 : 25000) ? (r.max === 2000 ? 50000 : 25000) - r.balance : 0,
        progress: r.funded ? Math.max(0, Math.min(1, r.balance / (r.balance + r.go))) : Math.max(0, Math.min(1, 1 - r.go / (r.max === 2000 ? 3000 : 1500))) })) };
  }
  async function refresh() {
    let cached = null;
    try { cached = JSON.parse(localStorage.getItem(KEY) || 'null'); } catch (_) { cached = null; }
    const d = await W.load({ site: '../', cached });
    if (!d.m || d.m.src !== 'PC' || d.m.stale) { const r = await report().catch(() => null); if (r && (!d.m || !(d.m.t > r.t) || d.m.src === 'SITE')) d.m = r; }
    if (d.m && d.m.src !== 'CACHED' && d.m.src !== 'REPORT' && d.m.accounts.length) { try { localStorage.setItem(KEY, JSON.stringify(d.m)); } catch (_) { /* private mode */ } }
    last = d;
    draw(d);
  }
  refresh();
  setInterval(() => { if (!document.hidden) refresh(); }, 60000);
  document.addEventListener('visibilitychange', () => { if (!document.hidden && (!last || Date.now() / 1000 - last.now > 30)) refresh(); });
})();
