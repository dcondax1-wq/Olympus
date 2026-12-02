// EVAL PASSED page (h2-passprotocol 2026-12-02). Read only: GET ./pass.json (engine/pass_protocol.py --site) + the PC's status
// post through ../pc_feed.js (block "pps": [label, stage, balance, $ to go, src]). Text only through textContent; the step ticks
// live only in this phone's localStorage (try/catch: a private window just forgets them). window.PASS_PAGE = test hook.
(function () {
  'use strict';
  const $ = (id) => document.getElementById(id);
  const usd = (v) => (typeof v === 'number' && isFinite(v) ? '$' + Math.round(v).toLocaleString('en-US') : '-');
  function el(tag, cls, text) { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = String(text); return e; }
  function store(k, v) { try { if (v === undefined) return localStorage.getItem(k); localStorage.setItem(k, v ? '1' : '0'); } catch (e) { /* none */ } return null; }

  async function getJson(u) {
    try { const r = await fetch(u, { cache: 'no-cache' }); if (r.ok) return await r.json(); } catch (e) { /* none */ }
    return null;
  }

  // the PC's row for this eval: its own label first, else the one row of the same size (an account named differently on the PC)
  function liveRow(pps, label, plan) {
    const rows = (pps && Array.isArray(pps.e) ? pps.e : []).filter((r) => Array.isArray(r));
    const own = rows.find((r) => String(r[0]) === label);
    if (own) return own;
    const size = plan === 'builder50k' ? '50K' : '25K';
    const same = rows.filter((r) => String(r[0]).includes(size));
    return same.length === 1 ? same[0] : null;
  }

  function evalCard(ev, pps) {
    const c = el('section', 'card');
    c.setAttribute('aria-label', ev.label);
    c.appendChild(el('h2', null, ev.label + ' (' + (ev.plan === 'builder50k' ? 'Builder 50K' : 'Builder 25K') + ' eval)'));
    const live = el('div', 'live');
    const r = liveRow(pps, ev.label, ev.plan);
    if (r) {
      const passed = r[1] === 'passed';
      live.appendChild(el('span', 'big', usd(r[2])));
      live.appendChild(el('span', null, passed ? 'target reached' : usd(r[3]) + ' to ' + usd(ev.target_balance)));
      live.appendChild(el('span', 'chip' + (passed ? ' passed' : ''), passed ? 'PASSED: stood down' : 'trading'));
      live.appendChild(el('span', 'note', r[4] === 'nt' ? 'NinjaTrader' : "the bot's book"));
    } else {
      live.appendChild(el('span', 'note', 'Target ' + usd(ev.target_balance) + '. No live number from the PC right now.'));
    }
    c.appendChild(live);
    c.appendChild(el('h3', null, 'What the bot does'));
    const ul = el('ul', 'bot');
    (ev.bot_does || []).forEach((t) => ul.appendChild(el('li', null, t)));
    c.appendChild(ul);
    c.appendChild(el('h3', null, 'Your steps'));
    const ol = el('ol', 'steps');
    (ev.steps || []).forEach((s, i) => {
      const li = el('li');
      const lab = el('label');
      const box = el('input');
      box.type = 'checkbox';
      const key = 'pass:' + ev.key + ':' + i;
      box.checked = store(key) === '1';
      box.addEventListener('change', () => store(key, box.checked));
      const t = el('span', 't', s.t);
      t.appendChild(el('span', 'who', s.who === 'bot' ? 'the bot' : 'you'));
      lab.appendChild(box);
      lab.appendChild(t);
      li.appendChild(lab);
      ol.appendChild(li);
    });
    c.appendChild(ol);
    return c;
  }

  function render(doc, pps) {
    const box = $('evals');
    box.textContent = '';
    (doc && Array.isArray(doc.evals) ? doc.evals : []).forEach((ev) => box.appendChild(evalCard(ev, pps)));
    const g = $('guard');
    g.textContent = '';
    (doc && Array.isArray(doc.guard) ? doc.guard : []).forEach((t) => g.appendChild(el('li', null, t)));
    const n = pps && typeof pps.g === 'number' ? pps.g : null;
    $('guardNow').textContent = n == null ? '' : n ? n + ' safety alert(s) in the last 24 h: check your alerts.' : 'No safety alert in the last 24 h.';
    if (n) $('guardNow').classList.add('warn');
  }

  async function start() {
    const doc = await getJson('pass.json');
    let pps = null;
    try { if (window.PC_FEED) { const lite = await window.PC_FEED.fetchLatest({ feedUrl: '../status_feed.json' }); pps = lite && (lite.pps || (lite.ext && lite.ext.pps)) || null; } } catch (e) { /* none */ }
    if (!doc) { $('status').textContent = 'Could not load the steps. Pull down to retry.'; return; }
    render(doc, pps);
    $('status').textContent = pps ? 'Live numbers from the PC.' : 'Steps loaded. Live numbers appear when the PC reports.';
  }

  window.PASS_PAGE = { render, liveRow };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
})();
