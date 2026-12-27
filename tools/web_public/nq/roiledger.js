// ACCOUNTS ROI ledger for nq/roi.html (h6-roi 2026-12-02). Every account ever bought (./roi_ledger.json, lane names only), what it cost
// (owner's real prices + resets / re-buys), what it has earned (payouts paid to you = the PC's funded tracker "pt"; plus the funded
// profit still in the account, MFFU's from-$0 number, x the split = "if paid out", never counted as cash), net and ROI; and the fleet
// plan's live "buy next" line (the PC post's "fl" block; roi.json's best buy when the PC has not sent it).
// Pure core (node-tested: tests/test_roi_ledger.py): ledger(), buyNext(). The DOM part: textContent / createElement only; GET only.
const isObj = (x) => !!x && typeof x === 'object' && !Array.isArray(x);
const arr = (x) => (Array.isArray(x) ? x : []);
const num = (v) => (v === null || v === undefined || v === '' || !Number.isFinite(+v) ? null : +v);
const r2 = (v) => Math.round(v * 100) / 100;
export const usd = (v, sign) => { const n = num(v); if (n === null) return '–'; const a = Math.abs(n); return (n < 0 ? '-' : sign && n > 0 ? '+' : '') + '$' + (Number.isInteger(a) || a >= 100 ? Math.round(a).toLocaleString('en-US') : a.toFixed(2)); };
const SPLIT = { rapid: 0.9, builder: 0.8 };

function liveProfit(lite, id) {
  const L = isObj(lite) ? lite : {}, b = isObj(L.board) ? L.board : {};
  if (id === 'atlas' && isObj(b.atlas) && num(b.atlas.profit) !== null) return { p: num(b.atlas.profit), src: b.atlas.src || null };
  const a = arr(L.accounts).find((x) => isObj(x) && x.id === id);
  const ev = a && isObj(a.eval) ? a.eval : null;
  if (ev && num(ev.balance) !== null) { const s = num(ev.start_balance) || 25000, bal = num(ev.balance); return { p: bal < s / 2 ? bal : r2(bal - s), src: a.src || null }; }
  return { p: null, src: null };
}

function resetSum(doc) { return r2(arr(isObj(doc) ? doc.accounts : null).reduce((t, a) => t + arr(isObj(a) ? a.resets : null).filter((x) => isObj(x) && num(x.usd) !== null).reduce((u, x) => u + num(x.usd), 0), 0)); }

/** { rows: [{lane, plan, stage, cost: {lo, hi}, resets, paid, payouts, funded, ifPaid, net: {lo, hi}, roi: {lo, hi}}], total } */
export function ledger(doc, lite) {
  const mf = arr(isObj(lite) && isObj(lite.mf) ? lite.mf.a : null).filter(isObj);
  const rows = arr(isObj(doc) ? doc.accounts : null).filter((a) => isObj(a) && a.lane).map((a) => {
    const rs = arr(a.resets).filter((x) => isObj(x) && num(x.usd) !== null);
    const base = num(a.usd) || 0, lo = r2((num(a.usd_lo) ?? base) + rs.reduce((s, x) => s + num(x.usd), 0)), hi = r2((num(a.usd_hi) ?? base) + rs.reduce((s, x) => s + num(x.usd), 0));
    const row = mf.find((r) => r.id === a.pc) || {};
    const f = isObj(row.f) ? row.f : null;
    const funded = /funded/i.test(String(a.stage || '')) || !!f || /funded/i.test(String(row.nm || ''));
    const paid = f && num(f.pt) !== null ? num(f.pt) : 0, payouts = f && num(f.pn) !== null ? num(f.pn) : 0;
    const lp = funded ? liveProfit(lite, a.pc) : { p: null, src: null };
    const split = /rapid/i.test(String(a.plan)) ? SPLIT.rapid : SPLIT.builder;
    const ifPaid = lp.p !== null && lp.p > 0 ? r2(lp.p * split) : 0;
    const net = { lo: r2(paid - hi), hi: r2(paid - lo) };
    const roi = { lo: hi ? Math.round((100 * net.lo) / hi) : null, hi: lo ? Math.round((100 * net.hi) / lo) : null };
    return { lane: String(a.lane).slice(0, 30), plan: String(a.plan || ''), stage: funded ? 'funded' : String(a.stage || 'eval'), bought: String(a.bought || ''),
      cost: { lo, hi }, resets: rs.length, note: String(a.price_note || ''), paid, payouts, funded: lp.p, fsrc: lp.src, ifPaid,
      net, roi, netIf: { lo: r2(paid + ifPaid - hi), hi: r2(paid + ifPaid - lo) } };
  });
  const sum = (k, s) => r2(rows.reduce((t, r) => t + (s ? r[k][s] : r[k]), 0));
  const tu = isObj(doc) && isObj(doc.total_usd) ? doc.total_usd : null;   // the real total range (the per-row $43 / $63 ranges overlap)
  const cost = tu && num(tu.lo) !== null && num(tu.hi) !== null
    ? { lo: r2(num(tu.lo) + resetSum(doc)), hi: r2(num(tu.hi) + resetSum(doc)) } : { lo: sum('cost', 'lo'), hi: sum('cost', 'hi') };
  const total = { n: rows.length, cost, paid: sum('paid'), ifPaid: sum('ifPaid'),
    net: { lo: r2(sum('paid') - cost.hi), hi: r2(sum('paid') - cost.lo) } };
  total.netIf = { lo: r2(total.net.lo + total.ifPaid), hi: r2(total.net.hi + total.ifPaid) };
  total.roi = { lo: total.cost.hi ? Math.round((100 * total.net.lo) / total.cost.hi) : null, hi: total.cost.lo ? Math.round((100 * total.net.hi) / total.cost.lo) : null };
  return { rows, total };
}

/** his rule first (roi.json best.key null = buy no eval now, 12-27), else the fleet plan's line (PC "fl": {s, n, sl}); never an id */
export function buyNext(lite, roi) {
  const r = isObj(roi) && isObj(roi.best) ? roi.best : null;
  if (r && r.key === null && r.head) return { src: 'rule', text: `${r.head}: no new eval until one is lost.`, slots: null };
  const fl = isObj(lite) && isObj(lite.fl) ? lite.fl : null;
  if (fl && typeof fl.s === 'string' && fl.s.trim()) return { src: 'fleet', text: fl.s.slice(0, 200), slots: typeof fl.sl === 'string' ? fl.sl : null };
  const b = isObj(roi) && isObj(roi.best) ? roi.best : null;
  if (b && b.line) return { src: 'roi', text: String(b.line), slots: null };
  return { src: null, text: 'The PC has not sent the fleet plan yet.', slots: null };
}

const range = (o, sign) => (o.lo === o.hi ? usd(o.lo, sign) : `${usd(o.lo, sign)} to ${usd(o.hi, sign)}`);
const prange = (o) => (o.lo === null ? '–' : o.lo === o.hi ? `${o.lo}%` : `${o.lo}% to ${o.hi}%`);

// ------------------------------------------------------------------ DOM
const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = String(text); return e; };
const S = { doc: null, roi: null, lite: null, ok: null, key: '' };

function render(root) {
  root.textContent = '';
  root.append(el('h2', 'lg-h', 'Every account you bought'));
  const bn = buyNext(S.lite, S.roi), nx = el('div', 'lg-next');
  nx.append(el('p', 'rb-k', bn.src === 'fleet' ? 'Buy next (fleet plan, live from the PC)' : 'Buy next'), el('p', 'lg-nt', bn.text));
  if (bn.slots) nx.append(el('p', 'rb-card', `Funded slots planned: ${bn.slots}`));
  root.append(nx);
  if (S.ok === false || !S.doc) { root.append(el('p', 'rb-card', S.ok === false ? 'Could not read the account ledger.' : 'Loading the ledger…')); return; }
  const L = ledger(S.doc, S.lite), T = L.total;
  const tot = el('div', 'sf');
  const cell = (k, v, cls) => { const d = el('div', 'sf-cell'); d.append(el('span', null, k), el('b', cls || null, v)); tot.append(d); };
  cell(`Spent on ${T.n} accounts`, range(T.cost));
  cell('Net (cash)', range(T.net, true), T.net.hi > 0 ? 'ok' : 'bad');
  cell('ROI (cash)', prange(T.roi), T.roi.hi > 0 ? 'ok' : 'bad');
  root.append(tot);
  if (T.ifPaid > 0) root.append(el('p', 'rb-card', `If the funded profit were paid out today: +${usd(T.ifPaid)} to you → net ${range(T.netIf, true)}. Not cash until MFFU pays.`));
  for (const r of L.rows) {
    const c = el('article', 'lg-row ' + (r.stage === 'funded' ? 'fund' : '')); c.id = 'lg-' + r.lane.replace(/[^A-Za-z0-9]+/g, '-').toLowerCase();
    const h = el('div', 'lg-head'); h.append(el('h3', null, r.lane), el('span', 'lg-stage', r.stage === 'funded' ? 'FUNDED' : r.stage.toUpperCase())); c.append(h);
    c.append(el('p', 'rb-card', `${r.plan}${r.bought ? ' · bought ' + r.bought : ''}${r.resets ? ` · ${r.resets} reset${r.resets === 1 ? '' : 's'}` : ''}`));
    const g = el('div', 'lg-grid');
    const kv = (k, v, cls) => { const d = el('div', 'lg-kv'); d.append(el('span', null, k), el('b', cls || null, v)); g.append(d); };
    kv('Cost', range(r.cost));
    kv('Paid to you', r.payouts ? `${usd(r.paid)} (${r.payouts})` : '$0', r.paid > 0 ? 'ok' : '');
    kv('Funded profit', r.funded === null ? '–' : `${usd(r.funded)}${r.fsrc === 'nt' ? ' NT' : ''}`, r.funded > 0 ? 'ok' : '');
    kv('Net / ROI', `${range(r.net, true)} · ${prange(r.roi)}`, r.net.hi > 0 ? 'ok' : 'bad');
    c.append(g);
    if (r.note) c.append(el('p', 'rb-card', r.note));
    root.append(c);
  }
  root.append(el('p', 'rb-card', 'Owner\'s real CLUB prices. Cash = payouts MFFU actually paid you (the PC\'s funded tracker). Funded profit sits in the account until a payout; MFFU shows it from $0.'));
}

export function mount(root) {
  const draw = () => { try { render(root); } catch (_) { /* keeps the last screen */ } };
  draw();
  fetch('./roi_ledger.json', { cache: 'no-cache' }).then((r) => (r.ok ? r.json() : null)).then((j) => { S.doc = j; S.ok = !!j; draw(); }).catch(() => { S.ok = false; draw(); });
  fetch('./roi.json', { cache: 'no-cache' }).then((r) => (r.ok ? r.json() : null)).then((j) => { S.roi = j; draw(); }).catch(() => {});
  const onPost = (p) => { if (!isObj(p)) return; const k = JSON.stringify([p.t, p.mf && p.mf.t, p.fl && p.fl.s]); if (k === S.key) return; S.key = k; S.lite = p; draw(); };
  try { const F = window.NQ_FEED; if (F && F.on) F.on(onPost); if (F && F.latest) F.latest().then(onPost).catch(() => {}); } catch (_) { /* the ledger alone still draws */ }
}
if (typeof document !== 'undefined') { const r = document.getElementById('ledger'); if (r) mount(r); }
