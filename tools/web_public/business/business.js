// BUSINESS page (ES module): reads ./business.json (the PC's own, tools/biz_publish.py) else ./fixture.json (DEMO), and ../home.json (the
// published evals) for the payout plan (businesscore.planPayouts = engine/payout_plan.py). Sends nothing. The ONE money place (2026-11-16).
import * as C from './businesscore.js?v=7';

const $ = (id) => document.getElementById(id);
const KEY = 'business.week.v1';
let READY = false;
window.BUSINESS = { ready: () => READY };   // for the tests (tests/agora_kit.open_app)
function h(tag, cls, text) { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; }

async function getJSON(url) {
  try { const r = await fetch(url, { cache: 'no-cache' }); return r.ok ? await r.json() : null; } catch (_) { return null; }
}
function loadTicks() { try { return JSON.parse(localStorage.getItem(KEY) || '{}') || {}; } catch (_) { return {}; } }
function saveTicks(t) { try { localStorage.setItem(KEY, JSON.stringify(t)); } catch (_) { /* private window: ticks just do not stay */ } }

function kv(dl, k, v) { dl.appendChild(h('dt', '', k)); dl.appendChild(h('dd', '', v)); }

function render(doc) {
  const st = doc.state;                     // demo (the example: the public site, always) / snapshot (the PC's copy, old) / fresh
  $('demo').hidden = st.kind !== 'demo';
  const snap = $('snap'); if (snap) snap.hidden = st.kind !== 'snapshot';
  $('status').textContent = st.text;
  $('status').dataset.kind = st.kind;
  $('heroM3').textContent = `${C.range(doc.total.usd_m3)} a month`;
  $('heroText').textContent = st.kind === 'demo' ? 'Example estimate for month 3, all side work together (DEMO numbers, not advice for you).'
    : `Estimate for month 3, all side work together. Do next: ${C.firstAction(doc)}`;
  const kvs = $('heroKv'); kvs.textContent = '';
  kv(kvs, 'Month 1', `${C.range(doc.total.usd_m1)} a month`);
  kv(kvs, 'Your hours', `${doc.total.hours[0]}-${doc.total.hours[1]} a week`);
  kv(kvs, 'Real money so far', `${C.money(doc.total.real)} a month`);

  const tb = $('tbl').querySelector('tbody'); tb.textContent = '';
  for (const m of doc.models) {
    const tr = h('tr');
    tr.appendChild(h('td', '', m.paused ? `${m.name} (paused)` : m.name));
    tr.appendChild(h('td', 'n', C.range(m.usd_m1)));
    tr.appendChild(h('td', 'n', C.range(m.usd_m3)));
    tr.appendChild(h('td', 'n', `${m.hours[0]}-${m.hours[1]}`));
    tb.appendChild(tr);
  }

  const box = $('models'); box.textContent = '';
  for (const m of doc.models) {
    const s = h('section', `ag-card card model${m.paused ? ' paused' : ''}`);
    const row = h('div', 'row'); row.appendChild(h('h2', '', m.name)); row.appendChild(h('span', `pill ${m.paused ? '' : 'ok'}`, m.paused ? 'Paused' : `${C.range(m.usd_m3)} by month 3`));
    s.appendChild(row);
    s.appendChild(h('p', 'lead', m.what));
    s.appendChild(h('p', 'next', `Next: ${m.next}`));
    if (!m.paused) {
      s.appendChild(h('p', 'note', 'Still needed before the first $:'));
      const ul = h('ul'); for (const x of m.first_dollar) ul.appendChild(h('li', '', x)); s.appendChild(ul);
    }
    const d = h('details'); d.appendChild(h('summary', '', `Already built (${m.built.length})`));
    const ub = h('ul'); for (const x of m.built) ub.appendChild(h('li', '', x)); d.appendChild(ub); s.appendChild(d);
    s.appendChild(h('p', 'note', `${m.why} More: ${m.doc}`));
    box.appendChild(s);
  }

  const pr = $('prices'); pr.textContent = '';
  for (const p of doc.prices) kv(pr, p.name, C.priceLine(p));

  const ticks = loadTicks(); const wk = $('week'); wk.textContent = '';
  const count = () => { const n = Object.entries(ticks).filter(([k, v]) => v && /^d\d/.test(k)).length; $('weekPill').textContent = `${n} done`; };
  for (const d of doc.week) {
    wk.appendChild(h('h3', '', `Day ${d.day}: ${d.title}`));
    const ol = h('ol');
    d.tasks.forEach((t, i) => {
      const k = C.taskKey(d.day, i), li = h('li'), lab = h('label', 'chk'), cb = document.createElement('input');
      cb.type = 'checkbox'; cb.checked = !!ticks[k];
      cb.onchange = () => { ticks[k] = cb.checked; saveTicks(ticks); count(); };
      lab.appendChild(cb); lab.appendChild(h('span', '', t)); li.appendChild(lab); ol.appendChild(li);
    });
    wk.appendChild(ol);
  }
  count();
  const ru = $('rules'); ru.textContent = ''; for (const r of [...doc.rules, ...(doc.x.door_rules || [])]) ru.appendChild(h('li', '', r));
  renderDoor(doc, ticks);
  renderProp(doc.prop);
}

// a tick box bound to the one tick store (key prefix: m = a money move, r = a ready-to-upload step)
function tick(ticks, key, text, onChange) {
  const li = h('li'), lab = h('label', 'chk'), cb = document.createElement('input');
  cb.type = 'checkbox'; cb.checked = !!ticks[key];
  cb.onchange = () => { ticks[key] = cb.checked; saveTicks(ticks); if (onChange) onChange(); };
  lab.appendChild(cb); lab.appendChild(h('span', '', text)); li.appendChild(lab);
  return li;
}

function renderDoor(doc, ticks) {
  const X = doc.x;
  const plan = doc.livePlan || X.trading;
  const S = C.summary(doc, plan, X.costs), H = doc.onHold, T = doc.truth;
  const dl = $('door'); dl.textContent = '';
  if (H) {                                  // trading is off: the dates and "$1,600 about Feb 8" of the both-bots plan are not his plan any more
    kv(dl, 'Trading', `off until ${H.day} at the earliest (your call)`);
    if (H.month != null) kv(dl, 'All 5 accounts, ATLAS alone', `about ${C.money(H.month)} a month after that (estimate)`);
  } else {
    kv(dl, 'First trading payout to you', S.firstPayout);
    kv(dl, 'Once funded, all accounts', S.funded);
  }
  if (!H && plan && plan.funded_month_with_4) kv(dl, 'With the Rapid EOD 50K too', `${C.money(plan.funded_month_with_4)} a month`);
  kv(dl, 'Side work by month 3', S.business);
  kv(dl, 'Spent so far (evals)', T && T.spent != null ? `${C.money2(T.spent)}${T.n ? ` (${T.n} evals bought)` : ''}` : S.spent);
  kv(dl, 'Real money in so far', T && T.paid != null ? `${C.money(T.paid)} in payouts` : S.real);

  const mv = $('moves'); mv.textContent = '';
  const demo = doc.state.kind === 'demo';
  const mnote = $('movesNote');
  if (mnote) mnote.remove();
  if (demo) {                               // an example's to-do list (old dates, an example's buys) is never shown as the owner's own
    $('movesPill').textContent = 'yours on the PC';
    const n = h('p', 'note', 'Your to-do list is made on your PC from your own accounts and stays private there. Open this page from the PC to see it.');
    n.id = 'movesNote'; mv.after(n);
  }
  const mcount = () => { if (!demo) $('movesPill').textContent = `${X.moves.filter((m) => ticks['m:' + m.id]).length} of ${X.moves.length} done`; };
  for (const m of demo ? [] : X.moves) {
    const extra = [m.minutes ? `${m.minutes} min` : '', m.usd[1] ? `up to ${C.money(m.usd[1])}` : ''].filter(Boolean).join(', ');
    mv.appendChild(tick(ticks, 'm:' + m.id, extra ? `${m.what} (${extra})` : m.what, mcount));
  }
  mcount();

  const tr = $('trade'); tr.textContent = '';
  if (H) {
    $('tradeSrc').textContent = 'on hold'; $('tradeSrc').className = 'pill warn'; $('acct4').textContent = ''; const sn = $('slowNote'); if (sn) sn.hidden = true;
    tr.appendChild(h('p', 'lead', `Trading is off until ${H.day} at the earliest (your call), so there are no payout dates. If ATLAS trades alone again from then, the 6 months after it look like this:`));
    for (const a of H.accounts) {
      const box = h('div', 'acct'), row = h('div', 'row'), d2 = h('dl', 'kv');
      row.appendChild(h('h3', '', a.name)); box.appendChild(row);
      kv(d2, 'To you in 6 months, on average', C.money(a.usd_6m));
      kv(d2, 'Pays you at least once', `${Math.round(a.pay_6m)} in 100`);
      if (a.lost_6m != null) kv(d2, 'Lost, or too low to trade', `${Math.round(a.lost_6m)} in 100`);
      box.appendChild(d2); tr.appendChild(box);
    }
    const p = h('p', 'note', `${H.basis} `), l = h('a', '', 'Good and bad markets: Money plan'); l.href = 'plan.html'; p.appendChild(l); tr.appendChild(p);
    return;
  }
  $('tradeSrc').textContent = doc.livePlan ? 'your evals' : (plan && plan.demo ? 'DEMO evals' : 'plan');
  $('tradeSrc').className = `pill ${doc.livePlan ? 'ok' : 'warn'}`;
  if (!plan || !plan.accounts.length) tr.appendChild(h('p', 'note', 'No eval running yet, so no dates.'));
  for (const a of (plan ? plan.accounts : [])) {
    const box = h('div', 'acct');
    const row = h('div', 'row'); row.appendChild(h('h3', '', a.name)); row.appendChild(h('span', `pill ${a.state === 'lost' ? 'bad' : 'ok'}`, a.state === 'lost' ? 'gone' : a.label || a.state));
    box.appendChild(row);
    const d2 = h('dl', 'kv');
    if (a.state !== 'lost') {
      if (a.pass_typical) kv(d2, 'Passes about', `${a.pass_typical} (slow ${a.pass_slow})`);
      kv(d2, 'Ask for the first payout', `${a.payout_typical} (slow ${a.payout_slow})`);
      kv(d2, 'You ask / you get (80%)', `${C.money(a.request)} / ${C.money(a.to_you)}`);
      kv(d2, 'In your bank about', a.bank_typical || '-');
      kv(d2, 'Once funded, a month', C.money(a.funded_month));
      kv(d2, 'Room before it fails', C.money(a.room));
    }
    box.appendChild(d2);
    if (a.state === 'lost') box.appendChild(h('p', 'note', a.text));
    tr.appendChild(box);
  }
  // account #4's date follows the plan: the live one (your evals) says it; the example plan's date is an example's, never shown
  $('acct4').textContent = plan && plan.account4 && (doc.livePlan || !plan.demo) ? plan.account4.text : '';
  if (doc.livePlan && doc.homeHours != null && doc.homeHours > C.SNAP_H) {
    tr.prepend(h('p', 'note snap', `These eval numbers are a snapshot: the published accounts file is ${doc.homeHours < 48 ? Math.round(doc.homeHours) + ' hours' : Math.round(doc.homeHours / 24) + ' days'} old.`));
  }

  const rd = $('ready'); rd.textContent = '';
  let all = 0, done = 0;
  for (const r of X.ready) {
    const d = h('details', 'item'); const sm = h('summary');
    sm.appendChild(h('span', 'nm', r.name)); sm.appendChild(h('span', 'pr', r.usd ? C.money(r.usd) : 'free'));
    d.appendChild(sm);
    d.appendChild(h('p', 'note', `Where: ${r.where}. Takes about ${r.minutes} min. File: ${r.file}`));
    const ol = h('ol');
    const recount = () => { const n = r.steps.filter((_, i) => ticks[`r:${r.id}:${i}`]).length; sm.dataset.done = n === r.steps.length ? '1' : '0'; readyCount(); };
    r.steps.forEach((t, i) => { all += 1; if (ticks[`r:${r.id}:${i}`]) done += 1; ol.appendChild(tick(ticks, `r:${r.id}:${i}`, t, recount)); });
    d.appendChild(ol); rd.appendChild(d);
    sm.dataset.done = r.steps.every((_, i) => ticks[`r:${r.id}:${i}`]) ? '1' : '0';
  }
  function readyCount() {
    const fin = X.ready.filter((r) => r.steps.length && r.steps.every((_, i) => ticks[`r:${r.id}:${i}`])).length;
    $('readyPill').textContent = `${fin} of ${X.ready.length} live`;
  }
  readyCount();

  const I = X.ideas;
  $('ideasHow').textContent = `${I.how}${I.searched ? ` Searched ${I.searched}.` : ''}`;
  const ib = $('ideas').querySelector('tbody'); ib.textContent = '';
  for (const r of I.rows) {
    const t = h('tr');
    t.appendChild(h('td', '', `${r.rank}. ${r.name}${r.model ? ' (new model)' : ''}`));
    t.appendChild(h('td', 'n', C.range(r.usd_hour)));
    t.appendChild(h('td', 'n', C.range(r.month)));
    t.appendChild(h('td', '', r.first_dollar));
    ib.appendChild(t);
  }
  const kb = $('kits'); kb.textContent = '';
  for (const r of I.rows) {
    const k = I.kits[r.id];
    const d = h('details', 'item'); const sm = h('summary');
    sm.appendChild(h('span', 'nm', k ? k.title : `${r.name}: the risk`)); d.appendChild(sm);
    d.appendChild(h('p', 'note', `Risk: ${r.risk}`));
    d.appendChild(h('p', 'note', `Fits you: ${r.fits}`));
    if (k) {
      const ol = h('ol'); for (const s of k.steps) ol.appendChild(h('li', '', s)); d.appendChild(ol);
      const ul = h('ul'); for (const s of k.rules) ul.appendChild(h('li', '', s)); d.appendChild(ul);
      d.appendChild(h('p', 'note', k.money));
    }
    kb.appendChild(d);
  }

  const cs = $('costs'); cs.textContent = '';
  for (const b of X.costs.bought) kv(cs, b.what, C.money(b.usd));
  for (const b of X.costs.subscriptions) kv(cs, b.what, `${C.money(b.usd_month)} a month`);
  kv(cs, 'Spent so far', C.money(X.costs.spent));
  kv(cs, 'Monthly bills', X.costs.monthly ? `${C.money(X.costs.monthly)} a month` : 'none');
  $('costNote').textContent = X.costs.note;
  const nb = $('nextBuys'); nb.textContent = '';
  for (const b of demo ? [] : X.costs.next_buys) nb.appendChild(h('li', '', `Next to buy: ${b.what}, ${C.range(b.usd)}. When: ${b.when}`));
}

// the prop accounts' payout plan card (team E 2026-11-16): the money table, when Zlarior can pass / pay, the buying schedule
function renderProp(p) {
  const card = $('prop');
  card.hidden = !p;
  if (!p) return;
  $('propSpan').textContent = p.span || 'replay';
  const tb = $('propTbl').querySelector('tbody'); tb.textContent = '';
  for (const r of p.table) {
    const tr = h('tr');
    tr.appendChild(h('td', '', `${r.accounts} accounts`));
    tr.appendChild(h('td', 'n', C.signed(r.y1)));
    tr.appendChild(h('td', 'n', C.signed(r.steady)));
    tr.appendChild(h('td', 'n', C.signed(r.worst)));
    tr.appendChild(h('td', 'n', r.empty === null ? '-' : `${Math.round(r.empty)}%`));
    tr.appendChild(h('td', 'n', C.signed(r.ref)));
    tb.appendChild(tr);
  }
  const kvs = $('propKv'); kvs.textContent = '';
  const z = p.zlarior;
  if (z) {
    kv(kvs, 'Zlarior passes', z.pass_median ? `about ${z.pass_median} (earliest ${z.pass_earliest || '-'}; ${z.pass_10 ?? '-'}% within 2 weeks, ${z.fail_10 ?? '-'}% fail)` : '-');
    kv(kvs, 'First payout', z.pay_median ? `about ${z.pay_median}, ${C.money(z.pay_usd)} to you (earliest ${z.pay_earliest || '-'}; in your bank about ${z.bank_median || '-'})` : '-');
  }
  for (const b of p.buy) kv(kvs, `Buy ${b.n}`, b.median ? `about ${b.median} (${b.p25 || '-'} to ${b.p75 || '-'})` : 'not within 12 months');
  if (p.plan) kv(kvs, 'Each new account', `${p.plan}${p.price !== null ? `, ${C.money(p.price)}` : ''}`);
  const ul = $('propRules'); ul.textContent = '';
  for (const r of p.rules.concat(p.notes)) ul.appendChild(h('li', '', r));
}

(async function main() {
  // day-arenas 2026-11-20 (audit: 404 business/business.json): the PC's own business.json is private and never on the public site
  // (tools/biz_publish.py, gitignored), so the public site does not ask for it at all; the PC's own link and a test server still do
  const priv = /^(localhost|127\.|10\.|192\.168\.|100\.)|\.ts\.net$/.test(location.hostname) || /[?&]own=1/.test(location.search);
  const ownRaw = priv ? await getJSON('./business.json') : null;
  const own = C.clean(ownRaw);
  const raw = own ? ownRaw : await getJSON('./fixture.json');
  const doc = own || C.clean(raw);
  if (!doc) { $('status').textContent = 'No numbers yet. On the PC, run: python tools/biz_publish.py'; READY = true; lift(); return; }
  doc.x = C.cleanExtra(raw);
  doc.state = C.dataState(own ? doc : { ...doc, sample: true }, Date.now());   // the fixture is the example whatever it says
  const home = await getJSON('../home.json');
  const built = Date.parse((home && home.built) || '');
  doc.homeHours = Number.isFinite(built) ? Math.max(0, (Date.now() - built) / 3600e3) : null;
  const accts = C.accountsFromHome(home);          // the published evals: the plan follows them live
  try {   // as-of stamp (home.json built time, ET)
    const el = $('asof'), n = doc.homeHours, u = n < 1.5 ? Math.max(1, Math.round(n * 60)) + ' min' : n < 48 ? Math.round(n) + ' h' : Math.round(n / 24) + ' days';
    el.hidden = false; el.textContent = Number.isFinite(built) ? 'Account numbers as of ' + new Date(built).toLocaleString('en-US', { timeZone: 'America/New_York', weekday: 'short', hour: 'numeric', minute: '2-digit' }) + ' ET (cloud copy, ' + u + ' old). A live PC report is newer.' : 'No accounts file: the numbers above are blank, not zero.';
  } catch (_) { /* no stamp */ }
  doc.livePlan = accts.length ? C.planPayouts(accts, C.localDay(new Date())) : null;
  const [goals, only, truth] = await Promise.all([getJSON('./goals.json'), getJSON('./atlas_only.json'), getJSON('../money/truth.json')]);
  doc.onHold = C.onHold(goals, only, C.localDay(new Date())); doc.truth = C.truthMoney(truth);
  render(doc);
  READY = true; lift();
})().catch((e) => { READY = true; lift(); try { $('status').textContent = 'Something went wrong: ' + (e && e.message ? e.message : e); } catch (_) { /* no status line */ } });
// day-arenas 2026-11-20: tell the kit the page is drawn, so the loading veil lifts at once (it waited its full 12 s before: no ready() call)
function lift() { try { const O = window.OLYMPUS; if (O && typeof O.ready === 'function') O.ready(); } catch (_) { /* no kit */ } }
// night-dash3dA 2026-12-07: the 3D vault (#vault3d: olympus/stage3d.js + vault3d.js, which draws dashkit's cockpit model), after the page has loaded
function vault3d() {
  setTimeout(() => {
    const d = document, l = d.createElement('link'), a = d.createElement('script');
    l.rel = 'stylesheet'; l.href = '../olympus/stage3d.css?v=3'; d.head.appendChild(l);
    a.src = '../olympus/stage3d.js?v=1'; a.onload = a.onerror = () => { const b = d.createElement('script'); b.src = 'vault3d.js?v=2'; d.body.appendChild(b); };
    d.body.appendChild(a);
  }, 250);
}
if (document.readyState === 'complete') vault3d(); else addEventListener('load', vault3d);
