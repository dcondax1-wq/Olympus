// PAYOUT READINESS + ORDER PROBLEM (e6-prop 2026-12-03). Two status-post blocks that had no phone card:
//   "pr" = engine/payout_ready.build: {v, a: [{nm, s, lv, ln, ...}]} per real MFFU account, the worst first; lv ok | warn | bad, ln = one plain line
//   "op" = tools/pc_report.order_problems: {lane: [t, reason]} the last order problem per NinjaTrader lane (entry rejected / never filled,
//          a bracket leg lost, a stop moved by hand), last 3 days, ids masked by the PC
// Classic script, self-mounting (no nq.js / accounts.js change): on NQ Accounts it fills <section id="prCard">, on the NQ home
// <section id="opBanner"> (red, only while a problem is < 24 h old). Reads the post the page already has (window.NQ_FEED, else
// PC_FEED.fetchLatest): GET only, textContent only, sends nothing, stores nothing. CommonJS for node tests (tests/test_prop_cards.py).
(function (root) {
  'use strict';
  const OP_FRESH_S = 24 * 3600;
  const isObj = (x) => !!x && typeof x === 'object' && !Array.isArray(x);
  const okN = (v) => typeof v === 'number' && Number.isFinite(v);
  // no broker id ever reaches the screen: a run of 5+ digits that is not money keeps nothing, an MFFU account name is dropped
  const scrub = (t, n) => String(t == null ? '' : t).replace(/[\x00-\x1f\x7f<>]/g, ' ').replace(/\bMFFU[A-Z]*\d+/gi, 'account')
    .replace(/(^|[^$\d,.])\d{5,}(?![\d,])/g, '$1#').replace(/\s+/g, ' ').trim().slice(0, n || 200);
  // op lane -> the owner's account name (engine/ninjatrader state file tags: "" lit, acctb atlas, acctr / acctr2 / acctr3 the Rapids'
  // ATLAS lanes, rapid / rapid2 / rapid3 their LIT lanes, b25k_2 (+x combo) the 25K #2). BLITZ (acctc / blitz) is paper: hidden.
  function laneName(lane) {
    const l = String(lane == null ? '' : lane).trim().toLowerCase();
    if (!l || /blitz|acct_?c\b|acctc|^acct_?rb\d*(?:_|$)/.test(l)) return null;   // BLITZ: account C + BLITZ on each Rapid (acctrb*)
    if (l === 'lit' || l === 'mffu50k_eval' || l === 'zlarior') return 'Zlarior 50K';
    if (l === 'atlas' || l === 'acctb' || l === 'acct_b') return 'ATLAS 25K funded';
    const r = /^(?:acct_?r|rapid)([23])?(?:_|$)/.exec(l);
    if (r) return 'Rapid EOD 25K' + (r[1] ? ' #' + r[1] : '');
    if (/^b25k_?2/.test(l) || l === 'fresh25') return 'Zlarior 25K #2';
    return scrub(l.replace(/_/g, ' '), 24).replace(/\b\w/g, (c) => c.toUpperCase()) || 'An account';
  }
  function ago(s) {
    s = Math.max(0, Math.round(s));
    if (s < 90) return 'just now';
    if (s < 5400) return Math.round(s / 60) + ' min ago';
    return Math.round(s / 3600) + ' h ago';
  }
  /** the "pr" rows as the card shows them: [{name, line, lv}] (lv ok | warn | bad; anything else = ok), at most 8; [] = no card */
  function prRows(lite) {
    // 12-25: a STOPPED bot's readiness lines are its paper twin's ('floor $1,169 away' while the 50K held $1,159): no card then; the gauges
    // above show the PC's last real report (same test as renaissance/hqcore.js paperPost)
    const pc = isObj(lite) && isObj(lite.pc) ? lite.pc : null;
    if (pc && (pc.running === false || String(pc.adapter || '').toLowerCase() === 'paper')) return [];
    const pr = isObj(lite) && isObj(lite.pr) ? lite.pr : null;
    if (!pr || !Array.isArray(pr.a)) return [];
    const out = [];
    for (const r of pr.a) {
      if (!isObj(r) || /blitz/i.test(String(r.nm || ''))) continue;
      const name = scrub(r.nm, 32) || 'An account', full = scrub(r.ln, 220);
      const line = full.startsWith(name + ':') ? full.slice(name.length + 1).trim() : full;   // the PC's line starts with the name: said once
      if (!line) continue;
      out.push({ name, line, lv: r.lv === 'bad' || r.lv === 'warn' ? r.lv : 'ok', stage: r.s === 'funded' ? 'Funded' : 'Eval' });
      if (out.length >= 8) break;
    }
    return out;
  }
  function prCard(lite, nowS) {
    const rows = prRows(lite);
    if (!rows.length) return null;
    const t = isObj(lite) ? +((isObj(lite.reporter) && lite.reporter.t) || lite.t) : NaN;
    const age = okN(t) && okN(nowS) ? nowS - t : null;
    const n = { bad: rows.filter((r) => r.lv === 'bad').length, warn: rows.filter((r) => r.lv === 'warn').length };
    return { rows, level: n.bad ? 'bad' : n.warn ? 'warn' : 'ok', age: age == null ? '' : age > 20 * 60 ? `from the PC report of ${ago(age)}` : '',
      sum: n.bad ? `${n.bad} account${n.bad === 1 ? '' : 's'} near a limit` : n.warn ? `${n.warn} to watch` : 'every account OK' };
  }
  /** the red banner: order problems younger than 24 h (newest first, at most 3, BLITZ hidden); null = no banner */
  function opBanner(lite, nowS) {
    const op = isObj(lite) && isObj(lite.op) ? lite.op : null;
    if (!op || !okN(nowS)) return null;
    const rows = [];
    for (const [lane, v] of Object.entries(op)) {
      if (!Array.isArray(v) || v.length < 2) continue;
      const t = +v[0], name = laneName(lane), why = scrub(v[1], 120);
      if (!name || !okN(t) || !why) continue;
      const age = nowS - t;
      if (age < -600 || age > OP_FRESH_S) continue;
      rows.push({ t, name, why, ago: ago(age) });
    }
    if (!rows.length) return null;
    rows.sort((a, b) => b.t - a.t);
    const top = rows.slice(0, 3);
    return { level: 'bad', title: `Order problem on ${top[0].name} (${top[0].ago})`, lines: top.map((r, i) => (i ? `${r.name}, ${r.ago}: ${r.why}` : r.why)),   // the title already names the newest
      more: rows.length > 3 ? rows.length - 3 : 0, note: 'Check the account in NinjaTrader: is the position flat or protected by its stop? Read only: this page changes nothing.' };
  }
  const API = { OP_FRESH_S, laneName, prRows, prCard, opBanner, scrub };
  if (typeof module !== 'undefined' && module.exports) module.exports = API;
  root.NQ_PR = API;
  if (typeof document === 'undefined') return;

  // ------------------------------------------------------------------ the page side (textContent / createElement only)
  const el = (t, c, x) => { const e = document.createElement(t); if (c) e.className = c; if (x != null) e.textContent = String(x); return e; };
  const AT = (() => { try { const v = new URLSearchParams(location.search).get('at'); const t = v ? Date.parse(v) : NaN; return Number.isFinite(t) ? t / 1000 : null; } catch (_) { return null; } })();
  const T0 = Date.now() / 1000, now = () => (AT ? AT + (Date.now() / 1000 - T0) : Date.now() / 1000);
  let last = null;
  function drawPr(box, lite) {
    const M = prCard(lite, now());
    box.textContent = ''; box.hidden = !M;
    if (!M) return;
    box.dataset.level = M.level;
    const hd = el('div', 'pr-head'); hd.append(el('h2', 'pr-h', 'Payout readiness'), el('span', 'pr-sum ' + M.level, M.sum)); box.appendChild(hd);
    const ul = el('ul', 'pr-list');
    for (const r of M.rows) {
      const li = el('li', 'pr-row'); li.dataset.lv = r.lv;
      li.append(el('b', 'pr-nm', `${r.name} · ${r.stage}`), el('span', 'pr-ln', r.line));
      ul.appendChild(li);
    }
    box.appendChild(ul);
    if (M.age) box.appendChild(el('p', 'pr-age', M.age));
  }
  function drawOp(box, lite) {
    const M = opBanner(lite, now());
    box.textContent = ''; box.hidden = !M;
    if (!M) return;
    box.appendChild(el('p', 'opb-t', '⚠ ' + M.title));
    for (const l of M.lines) box.appendChild(el('p', 'opb-x', l));
    if (M.more) box.appendChild(el('p', 'opb-x', `+${M.more} more`));
    box.appendChild(el('p', 'opb-n', M.note));
  }
  function draw(lite) {
    if (lite) last = lite;
    const pb = document.getElementById('prCard'), ob = document.getElementById('opBanner');
    try { if (pb) drawPr(pb, last); } catch (_) { /* keeps the page */ }
    try { if (ob) drawOp(ob, last); } catch (_) { /* keeps the page */ }
  }
  function start() {
    if (!document.getElementById('prCard') && !document.getElementById('opBanner')) return;
    const css = document.createElement('link'); css.rel = 'stylesheet'; css.href = 'prop.css?v=3'; document.head.appendChild(css);   // not render-blocking
    const NQF = window.NQ_FEED;
    try { if (NQF && NQF.cached) draw(NQF.cached()); } catch (_) { /* none */ }
    try { if (NQF && NQF.on) NQF.on((l) => { if (l) draw(l); }); } catch (_) { /* none */ }
    const F = window.PC_FEED;
    if (F && F.fetchLatest) {
      Promise.race([F.fetchLatest({ feedUrl: new URL('../status_feed.json', location.href).href }), new Promise((r) => setTimeout(() => r(null), 15000))])
        .then((l) => { if (l) draw(l); }).catch(() => {});
    }
    setInterval(() => draw(null), 60000);            // the 24 h window and ages move on
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
})(typeof window !== 'undefined' ? window : globalThis);
