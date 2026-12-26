/* KALSHI LAB, the page. Seven views by hash (#/floor ...), one sheet for a full report (#/scan/<id>) or a desk (#/floor/<id>). Reads files, sends nothing. */
import * as M from './model.js?v=1';
import * as C from './charts.js?v=1';
import * as L from './floor.js?v=1';
import * as K from './desks.js?v=1';
const { h, s } = C, { pct, cents, usd, int, num, first, arr } = M;
const $ = q => document.querySelector(q);
const FILES = ['state', 'scan', 'paper', 'strategies', 'calib', 'sims', 'ranking', 'econ_calendar'];
const RAW = 'https://raw.githubusercontent.com/dcondax1-wq/Olympus/pc/';
const VIEWS = [['floor', 'Floor'], ['overview', 'Overview'], ['scan', 'Scanner'], ['results', 'Results'], ['risk', 'Risk'], ['simulate', 'Simulate'], ['evidence', 'Evidence']];
const D = { files: {}, ui: { dec: 'ALL', strat: '', by: 'best', q: '', all: false }, sim: { p: 60, c: 52, keep: 50, kelly: 25, bets: 200, together: 1 } };

/* ---- reading */
async function get(url) { const c = new AbortController(), t = setTimeout(() => c.abort(), 9000); try { const r = await fetch(url, { cache: 'no-store', signal: c.signal }); return r.ok ? r : null; } catch (e) { return null; } finally { clearTimeout(t); } }
async function json(url) { const r = await get(url); if (!r) return null; try { const j = await r.json(); return j && typeof j === 'object' ? j : null; } catch (e) { return null; } }
async function load(render) {
  const loc = Object.fromEntries(await Promise.all(FILES.map(async f => [f, await json('data/' + f + '.json')])));
  for (const f of FILES) D.files[f] = M.newer(D.files[f], loc[f]);
  build(); render();
  const sig = JSON.stringify(D.files), raw = await Promise.all(FILES.map(async f => [f, await json(RAW + 'tools/web_public/kalshilab/data/' + f + '.json')]));
  for (const [f, j] of raw) D.files[f] = M.newer(D.files[f], j);
  if (JSON.stringify(D.files) !== sig) { build(); render(); }
}
async function summary() {
  if (D.summary) return D.summary;
  const r = await get('data/summary.md') || await get(RAW + 'docs/kalshilab/EXECUTIVE_SUMMARY.md');
  if (r) D.summary = M.md(await r.text()); return D.summary || null;
}
function build() {
  const now = D.now = Date.now(), F = D.files, st = F.state || {}, a = st.account || {}, p = F.paper || {};
  D.at = M.T(st.at); D.scanAt = M.T(F.scan && F.scan.at);
  D.opps = arr(F.scan && F.scan.opportunities).map(o => M.opp(o, now));
  D.positions = arr(p.positions).map(M.trade); D.trades = arr(p.trades).map(M.trade).filter(t => t.pnl !== null);
  D.trades = K.split(D.trades, p.byStrategy); D.positions = K.split(D.positions, p.byStrategy, true);            // bets under an older version of a rule keep their own name
  D.curve = M.curve(p.equity); D.dd = M.drawdown(D.curve); D.perf = M.perf(D.trades);
  const start = num(a.start) ?? (D.curve[0] ? D.curve[0][1] : null), eq = num(a.equity) ?? (D.curve.length ? D.curve[D.curve.length - 1][1] : null);
  const dep = num(a.deployed) ?? (D.positions.length ? D.positions.reduce((x, t) => x + (t.cost || 0), 0) : null);
  const U = M.policy(st.policy).inPct ? 1 : 100, of = v => v === null || !eq ? null : v / eq * 100, ofs = v => v === null || !start ? null : v / start * 100;
  D.acc = eq === null ? null : { eq, start, growth: start ? (eq / start - 1) * 100 : null, cash: of(num(a.cash)), deployed: of(dep), real: ofs(num(a.realized)), unreal: ofs(num(a.unrealized)),
    dd: D.dd.length ? -D.dd[D.dd.length - 1][1] : num(a.dd) === null ? null : Math.abs(num(a.dd)) * U, maxDd: num(a.maxDd) !== null ? Math.abs(num(a.maxDd)) * U : D.dd.length ? -Math.min(...D.dd.map(x => x[1])) : null };
  D.strats = arr(F.strategies && F.strategies.strategies).map(x => K.rebuilt(x, arr(F.ranking && F.ranking.strategies).find(r => r && r.id === x.id))).map(x => ({ ...x, lv: M.level(x.level) })).sort((x, y) => (num(x.rank) ?? 99) - (num(y.rank) ?? 99));
  D.sname = id => { const was = K.oldName(id); if (was) return D.sname(was) + ', older version'; const x = D.strats.find(q => q.id === id); return x ? String(x.name) : id === null ? 'Not labelled' : /[_-]/.test(id) || id === String(id).toLowerCase() ? M.words(id) : String(id); };
}

/* ---- his balance: on this phone only */
const KEY = 'kalshilab.equity'; let memBal = null;
const bal = () => { try { const v = num(localStorage.getItem(KEY)); return v && v > 0 ? v : memBal; } catch (e) { return memBal; } };
function setBal(v) { const n = num(String(v).replace(/[$,\s]/g, '')); memBal = n && n > 0 ? n : null; try { if (memBal) localStorage.setItem(KEY, String(memBal)); else localStorage.removeItem(KEY); } catch (e) { /* storage blocked: kept for this visit */ } }
const inUsd = (p, sign) => { const b = bal(); return b && num(p) !== null ? usd(b * p / 100, sign) : null; };
const both = (p, d = 1, sign) => { const u = inUsd(p, sign); return pct(p, d, sign) + (u ? ' (' + u + ')' : ''); };

/* ---- pieces */
const tone = v => num(v) === null || Math.abs(v) < 1e-9 ? '' : v > 0 ? 'up' : 'dn';
const card = (title, note, ...kids) => { const c = h('section', 'card', h('div', 'ch', h('h2', '', title), note ? h('p', '', note) : null), ...kids); return c; };
const wide = c => { c.classList.add('wide'); return c; };
const empty = (t, d) => h('div', 'empty', h('b', '', t), d ? h('p', '', d) : null);
const kv = (rows, cls) => h('dl', 'kv ' + (cls || ''), rows.filter(Boolean).map(r => h('div', '', h('dt', '', r[0]), h('dd', r[2] || '', r[1] === null || r[1] === undefined || r[1] === '' ? h('span', 'nil', 'Not recorded') : r[1]))));
const badge = d => h('span', 'badge ' + d.toLowerCase(), { PAPER: 'Paper trade', WATCH: 'Watch', PASS: 'Pass', TRADE: 'Paper trade' }[d] || M.words(d));
const buy = x => x === '–' ? x : x === 'SET' ? 'The set' : x + ' side';
const side = x => h('span', 'side-t ' + (x === 'YES' ? 'yes' : x === 'NO' ? 'no' : ''), buy(x));
const go = to => { location.hash = '#/' + to; };
const link = (t, to) => { const a = h('a', 'more', t); a.href = '#/' + to; return a; };
const lev = n => n === null ? 'Not rated' : `Level ${n}: ${M.LEVELS[n][0].toLowerCase()}`;
const sourceName = x => String(first(x, 'name', 'id') || 'Source');

function verdict() {
  if (!D.files.scan) return ['Waiting for the first scan', 'The paper engine has not written a scan yet. Numbers appear here by themselves once it has.'];
  const fresh = D.scanAt !== null && D.now - D.scanAt < 36e5, live = D.opps.filter(o => o.decision === 'PAPER' || o.decision === 'TRADE'), open = live.filter(o => !o.closed), w = D.opps.filter(o => o.decision === 'WATCH' && !o.closed);
  const when = fresh ? '' : ' at the last scan', sc = D.files.scan.scanned || {}, looked = [num(sc.markets) !== null ? int(sc.markets) + ' contracts checked' : null, D.scanAt !== null ? M.ago(D.scanAt, D.now) : null].filter(Boolean).join(', ');
  const line = looked ? looked.charAt(0).toUpperCase() + looked.slice(1) + '.' : '';
  if (open.length) return [open.length === 1 ? 'One bet beat its costs' + when : open.length + ' bets beat their costs' + when, line + ' Being tested on paper, no money at risk.'];
  if (live.length) return ['The last good bets have closed', line + ' The next scan looks again.'];
  return [w.length ? 'Nothing worth a bet' + when : 'Nothing beat its costs' + when, line + (w.length ? ` ${w.length} close enough to watch.` : ' Holding cash is the right move.')];
}

/* one opportunity row, the same on every screen size */
const spanOf = l => { const m = Math.max(0, ...l.flatMap(o => o.breakeven === null ? [] : [o.fair, o.lo, o.hi].filter(x => x !== null).map(x => Math.abs(x - o.breakeven)))); return [.02, .05, .1, .15].find(x => x >= m) || .15; };
function row(o, span) {
  const b = h('button', 'opp' + (o.closed ? ' closed' : '')); b.type = 'button';
  const t = h('span', 'o-t', h('b', '', o.title), h('small', '', o.contract && o.contract !== o.title ? o.contract : D.sname(o.strategy)));
  const left = o.closed ? 'Closed' : M.until(o.settles, D.now);
  b.append(t, h('span', 'o-s', side(o.side), h('small', '', 'at ' + cents(o.price, o.set ? 1 : 0))), h('span', 'o-g', C.gauge(o, span)),
    h('span', 'o-e ' + tone(o.net), cents(o.net, 1, true), h('small', '', o.set ? 'per $1' : 'a contract')), h('span', 'o-x', o.riskPct ? pct(o.riskPct, 1) : 'None', h('small', '', 'to risk')), h('span', 'o-w', left || '–', h('small', '', o.closed ? '' : 'to result')), h('span', 'o-d', badge(o.decision)));
  b.setAttribute('aria-label', `${o.title}. ${o.side} at ${cents(o.price)}. Net edge ${cents(o.net, 1, true)}. ${o.decision}. Open the full report`);
  b.addEventListener('click', () => go('scan/' + encodeURIComponent(o.id))); return b;
}
const gaugeKey = span => h('p', 'gkey', h('span', '', h('i', 'be'), 'Break-even after costs'), h('span', '', h('i', 'bn'), 'Likely range'), h('span', '', h('i', 'dt'), 'Our estimate'), h('span', '', `Ends are ${cents(span)} away`));

/* ---- views */
const V = {};
const ctx = { D, row, spanOf, gaugeKey, link, kv, bal, balance: () => balance().querySelector('form'), go, draw: () => draw() };
V.floor = () => L.view(ctx);
V.overview = () => {
  const [t, d] = verdict(), a = D.acc, o = [];
  const hero = h('section', 'hero', h('div', 'h-v', h('h2', '', t), h('p', '', d)));
  const acc = h('div', 'h-a');
  if (a) {
    acc.append(h('div', 'eq', h('span', '', 'Paper account'), h('strong', tone(a.growth), pct(a.growth, 2, true)), h('small', '', bal() ? `${usd(bal())} would be ${usd(bal() * (1 + (a.growth || 0) / 100))}` : 'Growth since the start')));
    if (D.curve.length > 1) acc.append(C.line([{ name: 'Equity', color: 'var(--up)', area: true, base: a.start, pts: D.curve }], { bare: true, height: 120, ref: { v: a.start }, label: 'Paper account equity since the start' }));
    else acc.append(h('p', 'quiet', 'The line starts when the first paper trade settles.'));
  } else acc.append(empty('No paper account yet', 'It starts at 100% with the first run of the paper engine.'));
  hero.append(acc); o.push(hero);
  if (a) o.push(kv([['Available', both(a.cash)], ['In open bets', both(a.deployed)], ['Settled profit', both(a.real, 2, true), tone(a.real)], ['Open profit', both(a.unreal, 2, true), tone(a.unreal)], ['Below its best', both(a.dd)], ['Worst drop', both(a.maxDd)]], 'strip'));
  const top = M.sortOpps(D.opps.filter(x => !x.closed && x.decision !== 'PASS'), 'best').slice(0, 5), near = top.length ? top : M.sortOpps(D.opps.filter(x => !x.closed), 'best').slice(0, 3);
  o.push(wide(card(top.length ? 'Best right now' : 'Closest to a bet', top.length || !near.length ? null : 'All of these lose to costs or doubt, so the answer is pass.', near.length ? h('div', 'opps', near.map(x => row(x, spanOf(near)))) : empty('No open opportunities', D.files.scan ? 'Every contract in the last scan was turned down or has closed.' : 'They appear after the first scan.'), near.length ? gaugeKey(spanOf(near)) : null, D.opps.length ? link('All ' + D.opps.length + ' in the scanner', 'scan') : null)));
  o.push(funnel(), h('div', 'stack', sources(), balance()));
  return o;
};
function funnel() {
  const f = D.files.scan; if (!f) return card('From every contract to a bet', null, empty('No scan yet'));
  const sc = f.scanned || {}, rej = Object.entries(f.rejected || {}).map(([k, v]) => [k, num(v)]).filter(x => x[1]).sort((x, y) => y[1] - x[1]);
  const steps = [['Contracts checked', num(sc.markets)], ['Order books read', num(sc.books)], ['Written up', D.opps.length], ['Paper trades', D.opps.filter(o => o.decision === 'PAPER').length]].filter(x => x[1] !== null), m = Math.max(...steps.map(x => x[1]), 1);
  const wd = v => v <= 0 ? 0 : Math.max(3, Math.log(v + 1) / Math.log(m + 1) * 100);
  const l = h('ol', 'fun', steps.map(([n, v]) => { const i = h('i'); i.style.width = wd(v) + '%'; return h('li', '', h('span', '', n), h('b', '', int(v)), i); }));
  return card('From every contract to a bet', 'Bars are drawn on a log scale.', l, rej.length ? h('div', 'rej', h('h3', '', 'Why the rest were dropped'), h('ul', '', rej.slice(0, 7).map(([k, v]) => h('li', '', h('span', '', M.words(k)), h('b', '', int(v)))))) : null);
}
function sources() {
  const x = arr(D.files.state && D.files.state.sources);
  return card('Is the data fresh?', D.at !== null ? 'Engine last wrote ' + M.ago(D.at, D.now) + '.' : null, x.length ? h('ul', 'src', x.map(q => h('li', q.ok ? 'ok' : 'bad', h('span', 'st', q.ok ? 'OK' : 'Down'), h('div', '', h('b', '', sourceName(q)), q.note ? h('small', '', q.note) : null), h('time', '', M.T(q.at) === null ? 'Not read yet' : M.ago(M.T(q.at), D.now))))) : empty('No data sources listed yet', 'Each feed shows here with the time it was last read.'));
}
function balance() {
  const i = h('input'); i.id = 'bal'; i.type = 'text'; i.inputMode = 'decimal'; i.autocomplete = 'off'; i.placeholder = 'For example 100'; i.value = bal() || '';
  const l = h('label', '', 'Your Kalshi balance in dollars'); l.htmlFor = 'bal'; const b = h('button', 'btn', 'Save'); b.type = 'submit';
  const f = h('form', 'bal', l, h('div', '', i, b)); f.addEventListener('submit', e => { e.preventDefault(); setBal(i.value); draw(); });
  return card('See it in dollars', 'Stays on this phone. It only turns percents into dollars.', f);
}

V.scan = () => {
  const u = D.ui, o = [], n = k => D.opps.filter(x => k === 'ALL' || x.decision === k).length;
  const seg = h('div', 'seg', [['ALL', 'All'], ['PAPER', 'Paper'], ['WATCH', 'Watch'], ['PASS', 'Pass']].map(([k, t]) => { const b = h('button', '', t, h('i', '', n(k))); b.type = 'button'; b.setAttribute('aria-pressed', u.dec === k); b.addEventListener('click', () => { u.dec = k; draw(); }); return b; })); seg.setAttribute('role', 'group'); seg.setAttribute('aria-label', 'Decision');
  const sel = (id, name, opts, v, set) => { const e = h('select', '', opts.map(([k, t]) => { const q = h('option', '', t); q.value = k; return q; })); e.id = id; e.value = v; e.setAttribute('aria-label', name); e.addEventListener('change', () => { set(e.value); draw(); }); return e; };
  const ids = [...new Set(D.opps.map(x => x.strategy).filter(Boolean))];
  o.push(head('Scanner', D.scanAt !== null ? `Prices from ${C.stamp(D.scanAt)}, ${M.ago(D.scanAt, D.now)}. Prices move, so check before trusting one.` : 'Every contract that was close enough to write up.'));
  if (!D.opps.length) { o.push(wide(card('Opportunities', null, empty(D.files.scan ? 'The last scan wrote up nothing' : 'Waiting for the first scan', 'When a price looks wrong after fees, it shows here with the full report.'))), funnel()); return o; }
  const list = M.sortOpps(D.opps.filter(x => (u.dec === 'ALL' || x.decision === u.dec) && (!u.strat || x.strategy === u.strat)), u.by), cut = u.all ? list : list.slice(0, 40);
  const more = h('button', 'btn ghost', `Show all ${list.length}`); more.type = 'button'; more.addEventListener('click', () => { u.all = true; draw(); });
  o.push(h('div', 'filters', seg, h('div', 'sels', sel('f-s', 'Strategy', [['', 'Every strategy'], ...ids.map(i => [i, D.sname(i)])], u.strat, v => { u.strat = v; }), sel('f-b', 'Sort by', [['best', 'Best first'], ['net', 'Biggest edge'], ['roi', 'Biggest return'], ['soon', 'Soonest result'], ['liq', 'Most to buy']], u.by, v => { u.by = v; }))),
    h('section', 'card wide', gaugeKey(spanOf(cut)), list.length ? h('div', 'opps', h('div', 'opp-h', ['Contract', 'Side', 'Break-even against our range', 'Net edge', 'Risk', 'Time', 'Decision'].map(x => h('span', '', x))), cut.map(x => row(x, spanOf(cut)))) : empty('Nothing matches these filters', 'Pick All or another strategy.'), cut.length < list.length ? more : null), wide(funnel()));
  return o;
};
const head = (t, d) => h('div', 'vh', h('h2', '', t), d ? h('p', '', d) : null);

function calibCard(none) {
  const f = D.files.calib || {}, hist = f.source === 'history', cats = Object.keys(f.byCategory || {}).filter(k => M.bins({ bins: f.byCategory[k] && f.byCategory[k].bins || f.byCategory[k] }).length), pick = cats.includes(D.ui.cat) ? D.ui.cat : '', cb = M.bins(pick ? { bins: f.byCategory[pick].bins || f.byCategory[pick] } : f);
  if (!cb.length) return card('Do our chances come true?', null, none('No checked forecasts yet', 'It fills as events settle.'));
  const who = hist ? 'The price said' : 'We said', q = h('select', '', [['', 'Every kind of market'], ...cats.map(k => [k, M.words(k)])].map(([k, t]) => { const e = h('option', '', t); e.value = k; return e; })); q.id = 'f-c'; q.value = pick; q.setAttribute('aria-label', 'Kind of market'); q.addEventListener('change', () => { D.ui.cat = q.value; draw(); });
  return card(hist ? 'Is the Kalshi price right?' : 'Do our chances come true?', hist ? 'Past markets, not our bets. Dots on the dashed line mean the price was fair.' : 'Dots on the dashed line mean yes. Bigger dot, more bets.', cats.length > 1 ? q : null, C.calib(cb, { xname: hist ? 'What the price said' : 'What we said', label: 'Calibration' }), C.table([who, 'It happened', '95% range', 'Count'], cb.map(b => [pct(b.p * 100), pct(b.a * 100), b.lo === null ? '–' : pct(b.lo * 100, 0) + ' to ' + pct(b.hi * 100, 0), int(b.n)])), f.note ? h('p', 'quiet', f.note) : null);
}
V.results = () => {
  const o = [head('Results', 'Recorded paper trades. No money was used.')], p = D.perf, st = (D.files.paper && D.files.paper.stats) || {}, a = D.acc, E = a ? a.start : 100, P = v => v === null ? null : v / E * 100;
  const u = v => pct(v, 1, true), eqP = D.curve.map(x => [x[0], (x[1] / E - 1) * 100]);
  if (!p && eqP.length < 2) {
    o.push(wide(card('No settled paper bets yet', null, h('p', '', 'The first result fills the account line, drops, expected against real profit, returns, fees and results by strategy. Nothing here is filled in with made-up numbers.'), D.positions.length ? link(D.positions.length + ' open now, see Risk', 'risk') : link('See what the scanner found', 'scan')))), o.push(wide(calibCard(empty)));
    return o;
  }
  if (p) o.push(kv([['Settled bets', int(p.n)], ['Won', pct(p.win, 0)], ['Profit factor', p.pf === null ? 'No losses yet' : p.pf.toFixed(2)], ['Net result', both(P(p.net), 2, true), tone(p.net)], ['Fees paid', both(P(p.fees), 2)], ['Longest losing run', int(p.streak)]], 'strip'));
  if (p && p.events < 100) o.push(h('p', 'note', `Only ${p.events} separate events so far. That is too few to tell skill from luck.`));
  const none = (t, d) => empty(t, d);
  const eqS = [{ name: 'Growth', color: 'var(--up)', area: true, base: 0, pts: eqP }];
  o.push(wide(card('Paper account', 'Growth since the start, after fees.', eqP.length > 1 ? [C.line(eqS, { fmt: (v, f) => pct(v, f ? 2 : 1, true), ref: { v: 0 }, height: 250, label: 'Growth of the paper account' }), C.lineTable(eqS, { fmt: v => pct(v, 2, true) })] : none('No line yet', 'It needs two settled days.'))));
  const ddS = [{ name: 'Below the best', color: 'var(--dn)', area: true, base: 0, pts: D.dd }];
  o.push(card('Drops from the best point', 'How far under its high the account was.', D.dd.length > 1 ? [C.line(ddS, { fmt: (v, f) => pct(v, f ? 2 : 1), top0: true, label: 'Drawdown' }), C.lineTable(ddS, { fmt: v => pct(v, 2) })] : none('No drops to show')));
  if (p && p.exp.length > 1) { const S = [{ name: 'Expected', color: 'var(--mut)', pts: p.exp.map(x => [x[0], P(x[1])]) }, { name: 'Real', color: 'var(--up)', pts: p.real.map(x => [x[0], P(x[1])]) }];
    o.push(card('Expected against real', `Expected ${pct(P(p.ev), 2, true)} a bet, got ${pct(P(p.actual), 2, true)}.`, C.legend(S.map(q => [q.name, q.color])), C.line(S, { fmt: (v, f) => pct(v, f ? 2 : 1, true), ref: { v: 0 }, label: 'Expected and real profit, added up' }), C.lineTable(S, { fmt: v => pct(v, 2, true) })));
  } else o.push(card('Expected against real', null, none('Needs a few settled bets', 'It compares the edge we claimed with what came in.')));
  const rs = D.trades.filter(t => t.cost).map(t => t.pnl / t.cost * 100), H = M.hist(rs);
  o.push(card('What each bet returned', 'Profit as a share of what the bet cost.', H.length ? [C.columns(H, { fmt: v => pct(v, 0), label: 'Return per bet' }), C.table(['Return', 'Bets'], H.map(b => [pct(b.a, 0) + ' to ' + pct(b.b, 0), int(b.n)]))] : none('Needs a few settled bets')));
  const LAST = 20, ro = M.rolling(D.trades, LAST).map(x => [x[0], P(x[1])]), us = M.used([...D.trades, ...D.positions]).map(x => [x[0], P(x[1])]);
  o.push(calibCard(none));
  const roS = [{ name: 'Average', color: 'var(--up)', pts: ro }], usS = [{ name: 'In bets', color: 'var(--up)', area: true, base: 0, pts: us }];
  o.push(card('Is it getting better or worse?', `Average result of the last ${LAST} bets.`, ro.length > 1 ? [C.line(roS, { fmt: v => pct(v, 2, true), ref: { v: 0 }, min: .02, label: 'Rolling average result' }), C.lineTable(roS, { fmt: v => pct(v, 2, true) })] : none(`Needs more than ${LAST} settled bets`)),
    card('Money at work', 'Share of the starting account tied up in open bets.', us.length > 1 ? [C.line(usS, { fmt: v => pct(v, 1), step: true, ref: { v: 0 }, label: 'Money in open bets over time' }), C.lineTable(usS, { fmt: v => pct(v, 1) })] : none('No bets opened yet')));
  const grp = (t, file, key) => { let g = M.group(D.trades, key); if (!g.length || (g.length === 1 && g[0].name === 'Not labelled')) g = M.groups(D.files.paper && D.files.paper[file]); g = g.filter(x => x.n !== 0 || x.net);
    return card(t, 'Net profit as a share of the starting account.', g.length ? C.bars(g.map(x => ({ name: key === 'strategy' ? D.sname(x.name) : M.words(x.name), v: P(x.net), text: pct(P(x.net), 2, true), note: x.n !== null ? int(x.n) + (x.n === 1 ? ' bet' : ' bets') : null }))) : none('No settled bets yet')); };
  o.push(grp('By strategy', 'byStrategy', 'strategy'), grp('By kind of market', 'byCategory', 'category'));
  if (p) o.push(card('Costs and scores', D.trades.some(t => K.oldName(t.strategy)) ? 'The whole paper account, with the bets under an older version of a rule. By strategy keeps them apart.' : null, kv([['Average win', both(P(p.avgWin), 2, true)], ['Average loss', both(P(p.avgLoss), 2, true)], ['Fees as a share of money used', p.cost ? pct(p.fees / p.cost * 100, 2) : null], ['Slippage paid', p.slip ? both(P(p.slip), 2) : null], ['Separate events', int(p.events)], ...(() => { const f = st.forecast || {}, d = st.drawdown || {}, n = num(st.perEventLo) !== null ? `${pct(P(num(st.perEvent)), 2, true)} (${pct(P(num(st.perEventLo)), 2, true)} to ${pct(P(num(st.perEventHi)), 2, true)})` : null; return [['Average per event, with its 95% range', n], ['Worst 1 in 20 bets, average', num(st.shortfall) === null ? null : both(P(num(st.shortfall)), 2, true)], ['Longest recovery', num(d.recoveryDays) === null ? null : Math.round(d.recoveryDays) + ' days'],
    ['Orders that filled', num(st.fillRate) === null ? null : pct(st.fillRate * 100, 0)], ['Forecast error (Brier, lower is better)', num(f.brier) !== null ? (+f.brier).toFixed(3) : p.brier === null ? null : p.brier.toFixed(3)], ['Same score for the market price', num(f.brierMarket) === null ? null : (+f.brierMarket).toFixed(3)], ['Log loss', num(f.logLoss) === null ? null : (+f.logLoss).toFixed(3)]].filter(r => r[1] !== null); })()], 'list')));
  if (D.trades.length) { const l = [...D.trades].sort((x, y) => (y.settled || 0) - (x.settled || 0)).slice(0, 6);
    o.push(card('Latest settled bets', null, h('ul', 'tl', l.map(t => h('li', '', h('div', '', h('b', '', t.title), h('small', '', [t.contract, t.side && t.side + ' at ' + cents(t.price), t.settled && C.day(t.settled)].filter(Boolean).join(', '))), h('span', tone(t.pnl), pct(P(t.pnl), 2, true))))))); }
  return o;
};

const POL = () => M.policy(D.files.state && D.files.state.policy);
function warnings() {
  const w = [], P = POL(), l = { total: P.get('total'), event: P.get('event') }, a = D.acc;
  if (D.scanAt !== null && D.now - D.scanAt > 6 * 36e5) w.push(`The last scan is ${M.ago(D.scanAt, D.now).replace(' ago', '')} old. Treat its prices as history.`);
  for (const q of arr(D.files.state && D.files.state.sources)) if (!q.ok) w.push(sourceName(q) + ' is down' + (q.note ? ': ' + q.note : '.'));
  if (a && l.total && a.deployed > l.total + .01) w.push(`Open bets use ${pct(a.deployed)}, over the ${pct(l.total)} limit.`);
  if (a && l.event && D.positions.length) for (const e of M.exposure(D.positions, 'event', a.eq)) if (e.pct > l.event + .01) w.push(`${e.name} holds ${pct(e.pct)}, over the ${pct(l.event)} limit for one event.`);
  for (const x of arr(D.files.state && D.files.state.warnings)) w.push(typeof x === 'string' ? x : String(first(x, 'text', 'note', 'msg') || ''));
  return w.filter(Boolean);
}
V.risk = () => {
  const o = [head('Risk', 'What could go wrong, counted as if every open bet loses.')], a = D.acc, P = POL(), l = { total: P.get('total'), event: P.get('event'), group: P.get('group'), category: P.get('category') }, st = D.files.state, w = warnings();
  o.push(h('section', 'sysbar ' + (w.length ? 'has' : ''), h('div', '', h('b', '', w.length ? w.length + (w.length === 1 ? ' thing to know' : ' things to know') : st ? 'No warnings' : 'No engine file yet'), w.length ? h('ul', '', w.map(x => h('li', 'warn', x))) : h('p', '', st ? 'Every source answered and every limit holds.' : 'Warnings appear once the paper engine has run.')), h('p', 'off', st && st.live ? 'The engine file says live trading is on. This page cannot trade.' : 'Real orders are off. This page cannot send one.')));
  const dep = a ? a.deployed : null, worst = dep === null ? null : -dep, grow = a ? a.growth : null;
  o.push(kv([['Lost if every open bet fails', both(worst, 1), tone(worst)], ['Account after that', a && dep !== null ? both((1 + (grow || 0) / 100) * (100 - dep)) : null], ['Risk budget left', l.total && dep !== null ? both(Math.max(0, l.total - dep)) : null], ['Open bets', st || D.files.paper ? int(D.positions.length) : null]], 'strip four'));
  const eq = a ? a.eq : null, ex = (t, key, cap, d) => { const e = M.exposure(D.positions, key, eq).filter(x => x.pct !== null), m = Math.max(cap || 0, ...e.map(x => x.pct), 1) * 1.08;
    return card(t, d + (cap ? ` The tick marks the ${pct(cap)} limit.` : ''), e.length ? C.bars(e.map(x => ({ name: key === 'strategy' ? D.sname(x.name) : key === 'category' ? M.words(x.name) : x.name, v: x.pct, text: both(x.pct), cap, note: int(x.n) + (x.n === 1 ? ' bet' : ' bets') })), { max: m }) : empty('No open bets', 'All of the paper account is in cash.')); };
  o.push(ex('By event', 'event', l.event, 'Money that rides on one result.'), ex('By kind of market', 'category', l.category, 'Weather, metals, sports and so on.'));
  const groups = M.exposure(D.positions, 'group', eq).filter(x => x.n > 1);
  o.push(card('Bets tied together', l.group ? `Bets that win or lose together count as one, up to ${pct(l.group)}.` : null, groups.length ? h('ul', 'plain', groups.map(g => h('li', '', h('b', '', (D.positions.find(p => (p.group || 'Not labelled') === g.name) || g).title || g.name), ` ${g.n} bets tied together, ${pct(g.pct)} of the account.`))) : empty('None right now', 'Two bets on one event, or on the same move, would be listed here.')));
  o.push(card('The rules it sizes by', (P.provisional ? 'Provisional until the paper record is long enough. ' : '') + 'All limits are a share of the account, so they fit any balance.', P.rules.length ? kv(P.rules.map(r => [r.label, r.cents !== undefined ? +r.cents.toFixed(2) + '¢ a contract' : /Kelly|Weight|on offer/.test(r.label) ? pct(r.v, 0) : both(r.v, 0)]), 'list') : empty('No rules file yet')));
  if (D.positions.length) o.push(card('Open paper bets', null, h('ul', 'tl', D.positions.map(t => h('li', '', h('div', '', h('b', '', t.title), h('small', '', [t.contract, t.side + ' at ' + cents(t.price), t.settles && 'result in ' + M.until(t.settles, D.now)].filter(Boolean).join(', '))), h('span', '', eq && t.cost !== null ? pct(t.cost / eq * 100) : '–'))))));
  o.push(sources()); return o;
};

const X = v => num(v) === null ? '–' : v < .01 ? 'under 0.01×' : (v >= 100 ? int(v) : (+v).toFixed(2)) + '×';
const heat = v => { const c = h('td', 'heat', v === null ? '–' : v > 0 && v < 1 ? '<1' : int(v)); if (v !== null) c.style.setProperty('--k', Math.round(Math.min(100, v) * .8) + '%'); return c; };
V.simulate = () => {
  const o = [head('Simulate', 'Simulated, never a forecast. It shows how sizing changes the ride, even with the same edge.')], f = D.files.sims, ps = arr(f && f.policies);
  o.push(wide(whatIf()));
  const sc = arr(f && f.scenarios).filter(x => arr(x.policies).length), cur = sc.find(x => x.id === D.ui.world) || sc[0], list = cur ? cur.policies : ps, k = M.simScale(f), nm = p => String(p.name || p.id || 'Unnamed rule'), sh = p => nm(p).replace(/\s*\(.*\)$/, ''), q = v => num(v) === null ? null : v * k;
  const pick = h('select', 'world', sc.map(x => { const e = h('option', '', x.name || x.id); e.value = x.id; return e; })); pick.id = 'f-w'; if (cur) pick.value = cur.id; pick.setAttribute('aria-label', 'What happens in the simulated world'); pick.addEventListener('change', () => { D.ui.world = pick.value; draw(); });
  const A = (f && f.assumptions) || {}, set = [num(A.days) && int(A.days) + ' days', num(A.bets) && A.bets + ' bets a day', num(A.paths) && int(A.paths) + ' accounts'].filter(Boolean).join(', '), long = list.filter(p => sh(p) !== nm(p));
  o.push(wide(card('How big should each bet be?', (f && f.note ? f.note : 'Each line is one sizing rule.') + (set ? ' ' + set + '.' : ''), list.length ? [sc.length > 1 ? pick : null, C.spreads(list.map(p => ({ name: sh(p), median: num(p.median), p5: num(p.p5), p10: num(p.p10), p90: num(p.p90), p95: num(p.p95) })), { x: X, label: 'Range of endings for each sizing rule' }), C.legend([['Typical ending', 'var(--ink)'], ['8 in 10 endings', 'var(--up)'], ['9 in 10', 'var(--fan-i)'], ['Start', 'var(--ax)', true]]),
    h('h3', '', 'Chance of a drop this deep, in percent'), h('div', 'tbw', h('table', 'tb hm', h('thead', '', h('tr', '', ['Rule', '10%', '25%', '50%', '75%', '90%', 'Ruin', '2×'].map(x => h('th', '', x)))), h('tbody', '', list.map(p => { const d = p.dd || {}; return h('tr', '', h('th', '', sh(p)), ...[10, 25, 50, 75, 90].map(n => heat(q(d[n]))), heat(q(p.ruin)), h('td', '', q(p.double) === null ? '–' : int(q(p.double)))); })))), h('p', 'quiet hn', 'Ruin: ever under a tenth of the start. 2×: doubled at some point.' + long.map(p => ` ${sh(p)}: ${/\((.*)\)$/.exec(nm(p))[1]}.`).join(''))] : empty('No engine simulation yet', 'The simulator above works now, on this phone.'))));
  return o;
};
function whatIf() {
  const S = D.sim, out = h('div', 'w-out'), form = h('div', 'w-in');
  const paint = () => {
    const r = M.whatif({ p: S.p / 100, c: S.c / 100, keep: S.keep / 100, kelly: S.kelly / 100, cap: .25, bets: S.bets, together: S.together }), no = r.edge <= 0;
    out.replaceChildren(h('p', 'w-say', no ? `After the fee this costs ${cents(r.cost, 1)} for a ${S.p}% chance. There is no edge, so the right size is zero.` : `Each bet risks ${both(r.f * 100)} of the account. The typical ending is ${X(r.end.p50)} the start${r.end.p50 < 1 ? ', a loss' : ''}.`),
      ...(no ? [] : [C.fan(r.fan, { x: X, label: 'Simulated account over the bets' }), C.legend([['Typical', 'var(--up)'], ['Middle half', 'var(--fan-i)'], ['9 in 10', 'var(--fan-o)'], ['Start', 'var(--ax)', true]]),
        kv([['Bad 1 in 20', X(r.end.p5)], ['Good 1 in 20', X(r.end.p95)], ['Ends below the start', pct(r.lost, 0)], ['Drops 25% on the way', pct(r.dd[25], 0)], ['Drops 50% on the way', pct(r.dd[50], 0)], ['Doubles on the way', pct(r.double, 0)]], 'strip')]));
  };
  let tm; const sl = (k, name, a, b, st, show) => { const i = h('input'); i.type = 'range'; i.min = a; i.max = b; i.step = st; i.value = S[k]; i.id = 'w-' + k; const v = h('output', '', show(S[k])), l = h('label', '', name); l.htmlFor = i.id;
    const fill = () => i.style.setProperty('--v', (i.value - a) / (b - a) * 100 + '%'); fill();
    i.addEventListener('input', () => { S[k] = +i.value; fill(); v.textContent = show(S[k]); cancelAnimationFrame(tm); tm = requestAnimationFrame(paint); }); return h('div', 'sl', l, v, i); };
  form.append(sl('p', 'Chance we think it has', 5, 97, 1, v => v + '%'), sl('c', 'Price we pay', 3, 95, 1, v => v + '¢'), sl('keep', 'How much of our edge is real', -50, 100, 10, v => v + '%'), sl('kelly', 'Bet size, share of full Kelly', 5, 100, 5, v => v + '%'), sl('bets', 'Number of bets', 20, 1000, 20, v => int(v)), sl('together', 'Bets that win or lose together', 1, 10, 1, v => v === 1 ? 'None' : v + ' at a time'));
  paint(); return card('What if?', 'Move a slider. 1,500 simulated accounts, run on this phone, fees in. One bet never risks over 25%.', h('div', 'w', form, out));
}

V.evidence = () => {
  const o = [head('Evidence', 'How sure we are about each idea. Below level 3, a profit could be luck.')], S = D.strats;
  if (S.length) {
    const by = M.LEVELS.map((x, i) => S.filter(q => q.lv === i));
    o.push(h('section', 'ladder', M.LEVELS.map(([n, d], i) => h('div', 'rg' + (by[i].length ? ' has' : ''), h('b', '', i), h('div', '', h('h3', '', n), h('p', '', d)), h('strong', '', by[i].length ? by[i].length + (by[i].length === 1 ? ' idea' : ' ideas') : 'None'))).reverse()));
    const fr = S.map(x => ({ name: String(x.name || x.id) + (num(first(x.numbers, 'olderHalf')) < 0 ? ' (newer half only)' : ''), v: num(first(x.numbers, 'netPer$1')), lo: num(first(x.numbers, 'ciLow')), hi: num(first(x.numbers, 'ciHigh')) })).filter(r => r.v !== null && r.lo !== null && r.hi !== null).map(r => ({ ...r, v: r.v * 100, lo: r.lo * 100, hi: r.hi * 100 }));
    if (fr.length) o.push(wide(card('Did it make money in the tests?', 'Tested on past markets, after costs: profit per $1 bet. If the bar touches 0%, it could be luck.', C.forest(fr, { label: 'Tested profit per dollar with its 95% range' }), C.table(['Idea', 'Per $1', '95% range'], fr.map(r => [r.name, pct(r.v, 1, true), pct(r.lo, 0, true) + ' to ' + pct(r.hi, 0, true)])))));
    o.push(h('section', 'strats wide', S.map(strat)));
  } else o.push(wide(card('Strategies', null, empty('No strategies rated yet', 'Each idea gets a level from 0 to 5 here, with the test behind it.'))));
  const box = h('div', 'sum', h('p', 'quiet', 'Reading the summary.')), at = o.findIndex(x => x.classList.contains('strats')); o.splice(at < 0 ? o.length : at, 0, wide(card('Research summary', 'Written by the research side of this project.', ...S.filter(q => q.check).map(q => h('p', 'note', `Newer than this summary. ${q.name}: ${q.check}`)), box)));
  summary().then(b => { box.replaceChildren(...(b && b.length ? sumNodes(b) : [empty('Not written yet', 'The answers to the ten questions show here after the first research run.')])); });
  return o;
};
function sumNodes(b) {
  const o = []; let ul = null, sec = null; const put = n => (sec || o).push(n);
  const flush = () => { if (!sec) return; const q = sec[0]; o.push(/\?$/.test(q.textContent) ? h('details', 's-q qa', h('summary', '', q.textContent), ...sec.slice(1)) : h('div', 's-q', sec)); sec = null; };
  for (const x of b) { if (x.k !== 'li') ul = null;
    if (x.k === 'h') { if (x.n === 1) continue; flush(); sec = [h('h3', '', x.t)]; } else if (x.k === 'li') { if (!ul) put(ul = h('ul', 'plain')); ul.append(h('li', '', x.t)); }
    else if (x.k === 'table') put(h('div', 'tbw', h('table', 'tb', h('thead', '', h('tr', '', x.rows[0].map(c => h('th', '', c)))), h('tbody', '', x.rows.slice(1).map(r => h('tr', '', r.map(c => h('td', '', c)))))))); else put(h('p', '', x.t)); }
  flush(); return o;
}
const txt = v => v === null || v === undefined || v === '' ? null : Array.isArray(v) ? v.map(txt).filter(Boolean).join('; ') : typeof v === 'object' ? Object.entries(v).map(([k, q]) => M.words(k) + ' ' + txt(q)).join(', ') : String(v);
function strat(x) {
  const d = h('details', 'strat'), nums = M.facts(x.numbers);
  d.append(h('summary', '', h('span', 'sn', h('b', '', x.name || x.id || 'Unnamed idea'), h('small', '', lev(x.lv) + (x.running ? ', in the scanner now' : ''))), C.rungs(x.lv), h('span', 'sv', txt(x.verdict) || txt(x.hypothesis) || '')),
    h('div', 'sb', kv([['Why it might work', txt(x.hypothesis)], ['Where the edge comes from', txt(x.edge)], ['Evidence so far', txt(x.evidence)], ['What kills it', txt(x.fails)], ['Data it needs', txt(x.data)], ['Risk', txt(x.risk)], ['Money it needs', txt(x.capital)], ['Room to grow', txt(x.scale)], ['Competition', txt(x.competition)], ['Hard to build?', txt(x.complexity)], ['Hard to prove?', txt(x.validation)]].filter(r => r[1]), 'prose'),
      nums.length ? kv(nums, 'nums') : null));
  return d;
}

/* ---- the full report (the owner's format, docs/projects/KALSHI.md section 13) */
function report(o) {
  const a = D.acc, U = o.set ? ' per $1 the set pays' : '', same = D.positions.filter(p => p.event && (p.event === o.event || p.event === o.title)), kin = D.positions.filter(p => p.strategy === o.strategy && !same.includes(p)), q = M.contracts(o, bal()), cl = M.clears(o), r = o.raw, x = (...k) => txt(first(r, ...k));
  const conf = (cl === 'all' ? 'The whole likely range beats break-even.' : cl === 'some' ? 'Part of the likely range still loses.' : cl === 'none' ? 'Our estimate does not beat break-even.' : '') + (o.level !== null ? ' ' + lev(o.level) + '.' : '');
  return [
    ['', [['Contract', o.contract || o.ticker], ['Direction', o.side === '–' ? null : buy(o.side)], ...(o.set ? [['What the set is', arr(r.legs).map(g => `${g.side} ${String(g.ticker || '').replace(String(o.ticker) + '-', '')} at ${cents(num(g.price), 1)}`).join(', ') || null], ['The set always pays at least', usd(o.pays)]] : []), ['Strategy', D.sname(o.strategy)], ['Price read', D.scanAt !== null ? C.stamp(D.scanAt) : null], ['Closes', o.closes ? C.stamp(o.closes) : null], ['Who decides the result', x('source', 'resolution')]]],
    ['Pricing', [['Price at the scan', cents(o.price, 1) + U], ['Our estimate', cents(o.fair, 1)], ['Likely range', o.lo === null || o.hi === null ? null : cents(o.lo, 1) + ' to ' + cents(o.hi, 1)], ['Break-even chance', o.breakeven === null ? null : pct(o.breakeven * 100)], ['Edge before costs', o.gross === null ? null : cents(o.gross, 1, true)], ['Fee', o.fee === null ? null : cents(o.fee, 2)], ['Slippage', o.slip === null ? null : cents(o.slip, 2)], ['Edge after costs', cents(o.net, 1, true), tone(o.net)], ['Return on what it costs', o.roi === null ? null : pct(o.roi, 1, true), tone(o.roi)]]],
    ['Risk', [['Share of the account to risk', o.riskPct ? both(o.riskPct, 2) : 'None'], [o.set ? 'Sets for your balance' : 'Contracts for your balance', !o.riskPct ? 'None' : bal() ? (q === 0 ? `None: one ${o.set ? 'set' : 'contract'} is over the budget` : int(q)) : 'Type your balance on Overview'], ['Most you can lose', o.maxLoss === null ? null : usd(o.maxLoss * o.pays) + ' ' + o.unit], ['Most you can win', o.maxGain === null ? null : (o.maxGain > 0 ? usd(o.maxGain * o.pays) + ' ' + o.unit : 'Nothing: it costs more than it pays')], ['Account in bets after this', a && a.deployed !== null && o.riskPct !== null ? both(a.deployed + o.riskPct) : null], ['What holds the size down', o.riskPct ? null : x('limit')], ['Tied to open bets', same.length ? same.length + ' on the same event' : kin.length ? kin.length + ' from the same strategy' : 'None'], ['Time to the result', M.until(o.settles, D.now)], [o.set ? 'Sets on offer' : 'Contracts on offer', o.liq === null ? null : int(o.liq)]]],
    ['Evidence', [['Why the price may be wrong', x('why')], ['Rebuilt since', ((D.strats.find(q => q.id === o.strategy) || {}).check) || null], ['What supports it', x('evidence')], ['Model', x('model')], ['What would make it fail', x('fails')], ['Data age', D.scanAt !== null ? M.ago(D.scanAt, D.now) : null], ['Confidence', conf.trim()]]],
    ['How the paper desk fills it', [['Never pay more than', o.maxPrice === null ? null : cents(o.maxPrice, 1)], ['Order type', x('order')], ['Cancel if', x('cancel')], ['Look again if', x('reassess') || 'The price or the forecast changes, or the scan is over an hour old'], ['Way out', x('exit') || 'Hold to the result']]],
  ];
}
function reportText(o) {
  const n = { '': '', Pricing: 'PRICING', Risk: 'RISK', Evidence: 'EVIDENCE', 'How the paper desk fills it': 'PAPER FILL' }, bar = '━'.repeat(28);
  return [bar, 'KALSHI OPPORTUNITY REPORT', 'Paper only. Not advice to bet. No idea here has a proven edge.', bar, '', 'Market: ' + o.title, ...report(o).flatMap(([t, rows]) => [...(n[t] ? ['', n[t], ''] : []), ...rows.map(r => `${r[0]}: ${r[1] ?? 'Not recorded'}`)]), '', 'FINAL DECISION', '', o.decision === 'PAPER' || o.decision === 'TRADE' ? 'PAPER TRADE' : o.decision, bar].join('\n');
}
const sheet = $('#sheet'); let back = null; const shut = () => go(cur === 'floor' ? 'floor' : 'scan');
const unfold = () => { if (!sheet.open) { back = document.activeElement; sheet.showModal(); } sheet.scrollTop = 0; };
function openDesk(d) {
  const x = h('button', 'x', '\u00d7'), t = h('h2', '', d.title); x.type = 'button'; x.setAttribute('aria-label', 'Close the desk'); x.addEventListener('click', shut); t.id = 'sheet-t'; t.tabIndex = -1; t.setAttribute('autofocus', '');
  sheet.replaceChildren(h('div', 'sh desk-s', h('div', 's-top', h('div', '', t, h('p', '', d.sub)), x), d.body)); unfold();
}
function openSheet(o) {
  const x = h('button', 'x', '\u00d7'); x.type = 'button'; x.setAttribute('aria-label', 'Close the report'); x.addEventListener('click', shut);
  const cp = h('button', 'btn ghost', 'Copy the report'); cp.type = 'button'; cp.addEventListener('click', async () => { try { await navigator.clipboard.writeText(reportText(o)); cp.textContent = 'Copied'; } catch (e) { cp.textContent = 'Copying is blocked here'; } });
  const t = h('h2', '', o.title); t.id = 'sheet-t'; t.tabIndex = -1; t.setAttribute('autofocus', ''); const why = txt(first(o.raw, 'reason', 'reasoning', 'why'));
  const say = { PAPER: 'Paper trade it', TRADE: 'Paper trade it', WATCH: 'Watch it, do not bet', PASS: 'Pass' }[o.decision] || o.decision;
  sheet.replaceChildren(h('div', 'sh', h('div', 's-top', h('div', '', t, h('p', '', [o.contract, o.side === '–' ? null : buy(o.side) + ' at ' + cents(o.price, 1)].filter(Boolean).join(', '))), x),
    h('div', 's-dec ' + o.decision.toLowerCase(), h('strong', '', o.closed ? 'Closed' : say), h('span', tone(o.net), cents(o.net, 1, true) + (o.set ? ' per $1 after costs' : ' a contract after costs')), why ? h('p', '', why.charAt(0).toUpperCase() + why.slice(1)) : null),
    C.ruler(o), ...report(o).map(([n, rows]) => h('section', '', n ? h('h3', '', n) : null, kv(rows, n === 'Evidence' || n === 'How the paper desk fills it' ? 'prose' : 'list'))), L.liveLink(o), cp));
  unfold();
}
sheet.addEventListener('cancel', e => { e.preventDefault(); shut(); });
sheet.addEventListener('click', e => { if (e.target === sheet) shut(); });

/* ---- frame */
const nav = $('#nav'); for (const [id, t] of VIEWS) { const a = h('a', '', t); a.href = '#/' + id; a.dataset.v = id; nav.append(a); }
let cur = null;
function draw() {
  const m = /^#\/([a-z]+)(?:\/(.+))?$/.exec(location.hash), v = m && V[m[1]] ? m[1] : 'floor', main = $('#main'), fresh = cur !== v, y = scrollY, f = document.activeElement && document.activeElement.id;
  for (const a of nav.children) { if (a.dataset.v === v) { a.setAttribute('aria-current', 'page'); if (fresh) nav.scrollLeft = a.offsetLeft - (nav.clientWidth - a.offsetWidth) / 2; } else a.removeAttribute('aria-current'); }
  D.now = Date.now(); main.className = 'v-' + v; main.replaceChildren(...V[v]()); cur = v;
  scrollTo(0, fresh ? 0 : y); if (f && main.querySelector('#' + CSS.escape(f))) main.querySelector('#' + CSS.escape(f)).focus({ preventScroll: true });
  const st = D.files.state; $('#sys').replaceChildren(h('b', '', 'Real orders are off'), h('span', '', D.at !== null ? 'Engine wrote ' + M.ago(D.at, D.now) : st ? 'No time in the engine file' : 'Engine has not run yet'));
  let id = null; try { id = m && (v === 'scan' || v === 'floor') && m[2] ? decodeURIComponent(m[2]) : null; } catch (e) { /* a broken link */ }
  const o = id && (v === 'floor' ? L.desk(ctx, id) : D.opps.find(q => q.id === id));
  if (o) (v === 'floor' ? openDesk : openSheet)(o); else if (sheet.open) { sheet.close(); if (back && back.isConnected) back.focus({ preventScroll: true }); }
}
let ready = false;
addEventListener('hashchange', () => { if (!ready) return; const m = /^#\/(scan|floor)(\/.+)?$/.exec(location.hash); if (m && cur === m[1]) { const y = scrollY; draw(); scrollTo(0, y); } else draw(); });
const refresh = () => load(() => { ready = true; const a = document.activeElement; if (sheet.open || (cur === 'simulate') || (a && /INPUT|SELECT/.test(a.tagName))) return; draw(); });
refresh(); setInterval(() => { if (!document.hidden) refresh(); }, 180000);
document.addEventListener('visibilitychange', () => { if (!document.hidden && ready) refresh(); });
