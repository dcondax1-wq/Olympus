/* MONEY CENTER + PROJECT FREEDOM page (PROJECT ASCEND 2026-12-09). Reads money/truth.json (the repo's real money) and this phone's entries
 * (fincore.js). Writes text only. Every entered row shows "entered by you"; sim profit and ESTIMATES stay in their own boxes.
 * Home screen (home wave 12-25): the coin with its ring of light = ATLAS's profit against the first payout (business/goals.json, read by
 * payroad.js PAYROAD.parse / .next: never the raw PC post), the "$ a week" slider with the tested odds, real cash in one row; the rest is
 * folded with its key figure; every entry can be added, edited and deleted (with Undo) in place. */
import * as F from './fincore.js?v=1';
import { el, row, list, monthBars, legend, hbars, barsWithLine } from './ob2ui.js?v=5';

const $ = (id) => document.getElementById(id);
const ROOT = new URL('../', import.meta.url).href;
const HS = window.HS || null;                                     // hs.js (classic, deferred, runs first); the page works without it
const ACC = 'var(--hs-acc)';                                      // legend swatch = the bars' colour (money-hs.css)
let T, E = F.load();                                              // T: undefined = on its way, null = did not load
const now = () => Date.now() / 1000;
const today = () => F.etDay(now());
const persist = () => { const ok = F.save(E); if (!ok) msg('Could not save on this phone (private mode?). Export to keep a copy.'); return ok; };
/* one line at the bottom, with Undo when there is something to take back */
let toastT = 0, undoTo = null;
function msg(t, undo) {
  $('kMsg').textContent = t; $('toast').hidden = false; undoTo = undo || null; $('toastUndo').hidden = !undo;
  clearTimeout(toastT); toastT = setTimeout(() => { $('toast').hidden = true; undoTo = null; }, undo ? 7000 : 4000);
}
const snapshot = () => JSON.stringify(E);
$('toastUndo').addEventListener('click', () => { if (!undoTo) return; E = F.clean(JSON.parse(undoTo)); undoTo = null; stopEdit(); if (persist()) msg('Put back.'); draw(); });
function fig(id, v, opts) {
  const b = $(id); if (!b) return; b.textContent = '';
  if (v == null) { b.textContent = '—'; return; }
  if (v < -0.5 && !(opts && opts.noMark)) b.appendChild(el('i', 'mk neg'));
  b.appendChild(el('span', '', F.money(v, opts && opts.sign)));
}
/* a number never gets cut: shrink it a pixel at a time until it fits its column */
function fitNums() {
  for (const b of document.querySelectorAll('.mo-cash b')) {
    b.style.fontSize = ''; let fs = parseFloat(getComputedStyle(b).fontSize) || 24, n = 0;
    while (b.scrollWidth > b.clientWidth + 0.5 && fs > 14 && n++ < 14) { fs -= 1; b.style.fontSize = fs + 'px'; }
  }
}
let fitT = 0;
window.addEventListener('resize', () => { clearTimeout(fitT); fitT = setTimeout(fitNums, 120); });
const FORM = { income: 'fIn', spend: 'fOut', recur: 'fRec', goals: 'fGoal' }, NAMES = { income: 'income', spend: 'expense', recur: 'bill', goals: 'goal' };
const LAB = {}; for (const id of Object.values(FORM)) LAB[id] = $(id).querySelector('[type=submit]').textContent;
let EDIT = null;                                                   // { kind, id } while a saved entry is open in its form
function openTo(node) { for (let d = node && node.closest('details'); d; d = d.parentElement && d.parentElement.closest('details')) d.open = true; }
function showForm(id) {
  const f = $(id); openTo(f); f.scrollIntoView({ block: 'center', behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' });
  const i = f.querySelector('[name=usd], [name=label]'); if (i) i.focus({ preventScroll: true });
}
function stopEdit() {
  if (!EDIT) return; const f = $(FORM[EDIT.kind]); EDIT = null; f.reset(); defaults();
  f.querySelector('[type=submit]').textContent = LAB[f.id]; const c = f.querySelector('.mh-cancel'); if (c) c.remove();
}
function startEdit(kind, r) {
  stopEdit(); EDIT = { kind, id: r.id }; const f = $(FORM[kind]);
  for (const n of f.elements) if (n.name && n.name in r) { if (n.type === 'checkbox') n.checked = !!r[n.name]; else n.value = r[n.name] == null ? '' : String(r[n.name]); }
  if (kind === 'recur') more();
  const s = f.querySelector('[type=submit]'); s.textContent = 'Save changes';
  const c = el('button', 'btn-ghost mh-cancel', 'Cancel'); c.type = 'button'; c.addEventListener('click', stopEdit); s.after(c);
  showForm(f.id);
}
/* add a new row, or put the edited one back in its place */
function put(kind, row) {
  if (EDIT && EDIT.kind === kind) { const i = E[kind].findIndex((r) => r.id === EDIT.id); if (i >= 0) { E[kind][i] = { ...E[kind][i], ...row }; return 'changed'; } }
  E[kind].push({ id: F.newId(), ...row }); return 'added';
}
function del(kind, id, name) {
  const b = el('button', 'xbtn', '×'); b.type = 'button'; b.setAttribute('aria-label', `Delete ${name}`);
  b.addEventListener('click', (e) => { e.preventDefault(); const was = snapshot(); if (EDIT && EDIT.id === id) stopEdit(); E[kind] = E[kind].filter((r) => r.id !== id); const ok = persist(); draw(); if (ok) msg(`Deleted: ${name}`, was); });
  return b;
}
function edit(kind, r, name) { const b = el('button', 'mh-edit', 'Edit'); b.type = 'button'; b.setAttribute('aria-label', `Edit ${name}`); b.addEventListener('click', () => startEdit(kind, r)); return b; }
function entryRow(kind, r, title, sub, right) {
  const x = row({ dept: r.scope === 'personal' ? 'planner' : 'home', title, sub, right, rightUp: true }); x.classList.add('mine'); x.append(edit(kind, r, title), del(kind, r.id, title)); return x;
}

const day = (s, wd) => { const [y, m, d] = s.split('-').map(Number); return new Date(Date.UTC(y, m - 1, d)).toLocaleDateString('en-US', { timeZone: 'UTC', month: 'short', day: 'numeric', ...(wd ? { weekday: 'short' } : {}) }).replace(',', ''); };
const clock12 = (s) => s.replace(/\b(\d{1,2}):(\d\d) ET\b/, (_, h, m) => `${h % 12 || 12}:${m} ${h < 12 ? 'AM' : 'PM'} ET`);

let X = null;                                                      // the funded account on its way to a payout (PAYROAD.parse), filled by road()
/* sim profit in its own fold: the money file's total, else the one account the plan file knows */
function simText(S) { $('simT').textContent = S && S.total != null ? F.money(S.total, true) : X ? `${X.name.replace(/\s*\(.*\)$/, '')} ${F.money(X.now, true)}` : 'no report yet'; }

function draw() {
  const t = now(), ov = F.overview(T, E, t), R = ov.repo, cur = ov.cur, prev = ov.prev;
  $('lead').textContent = R.has ? `Money file of ${/^\d{4}-\d\d-\d\d/.test(R.asof) ? day(R.asof.slice(0, 10), 1) : 'an unknown date'}, plus what you typed on this phone.` : 'The money file did not load: showing only what you entered on this phone.';
  /* as-of stamp (night-d-ops 2026-12-10): which money these numbers are, and when it was written; a $0 is never presented as a real zero without it */
  $('oStamp').textContent = R.has ? `Real money file as of ${/^\d{4}-\d\d-\d\d/.test(R.asof) ? day(R.asof.slice(0, 10), 1) : 'a date it does not give'}, plus ${E.income.length + E.spend.length + E.recur.length} rows entered on this phone. Trades are sim, not cash.` : 'The money file did not load, so $0 below means nothing entered on this phone, not a confirmed zero.';
  $('oAsof').textContent = cur.partial ? `${cur.label} so far` : cur.label;
  $('evN').textContent = R.has ? `Evals so far: ${F.money(R.feesTotal)} spent, ${F.money(R.paid)} paid out.` : T === undefined ? '' : 'The money file did not load, so evals and payouts are missing here.';
  /* cash flow, this month */
  const none = !R.has; fig('oIn', none && !cur.allIn ? null : cur.allIn); $('oInN').textContent = cur.payout ? `${F.money(cur.payout)} payouts` : cur.allIn ? 'entered by you' : '';
  fig('oOut', none && !cur.allOut ? null : cur.allOut); $('oOutN').textContent = cur.allOut ? (!cur.personal ? 'all business' : !cur.bizCost ? 'all personal' : `${F.money(cur.personal)} personal`) : '';
  fig('oNet', none && !cur.allIn && !cur.allOut ? null : cur.net); $('oNetN').textContent = '';
  fig('oOp', ov.year.operating);
  const twelve = ov.months.slice(-12);
  monthBars($('oChart'), twelve.map((m) => ({ label: m.label, inn: m.allIn, out: m.allOut, draft: m.draft,
    tip: [`${m.label} ${m.ym.slice(0, 4)}${m.partial ? ' (so far)' : ''}`, `In: ${F.money(m.allIn)}`, `Out: ${F.money(m.allOut)} (business ${F.money(m.bizCost)}, personal ${F.money(m.personal)})`, ...(m.draft ? [`Waiting for your yes: ${F.money(m.draft)}`] : [])] })), { id: 'm', w: 552, h: 240, label: 'Last 12 months: money in and money out' });
  legend($('oLegend'), [[ACC, 'Money in (real + entered)'], ['#7a7d80', 'Money out'], ['hatch', 'Draft fees waiting for your yes']]);
  const cmp = $('oCmp'); cmp.textContent = '';
  const tr = (a, b, c, d) => { const r = el('tr'); [a, b, c, d].forEach((v) => r.appendChild(el('td', '', v))); cmp.appendChild(r); };
  tr(`${cur.label} (so far)`, F.money(cur.allIn), F.money(cur.allOut), F.money(cur.net));
  tr(prev.label, F.money(prev.allIn), F.money(prev.allOut), F.money(prev.net));
  tr(`${ov.year.y} so far`, F.money(ov.year.in), F.money(ov.year.out), F.money(ov.year.net));
  tr(ov.lastYear.y, ov.lastYear.any ? F.money(ov.lastYear.in) : 'no data', ov.lastYear.any ? F.money(ov.lastYear.out) : '', ov.lastYear.any ? F.money(ov.lastYear.net) : '');
  /* actual vs projected */
  const est = R.estimates.find((e) => e.id === 'atlas_month');
  const proj = [{ dept: 'home', title: `Trading payouts this month: ${F.money(cur.payout)} actual`, sub: est ? `ESTIMATE once ATLAS pays: ${F.money(est.usd)} a month (range ${F.money(est.range && est.range.bad_market)} to ${F.money(est.range && est.range.good_market)}), from a backtest, as of ${est.asof}` : 'No projection in the money file' },
    ...R.estimates.filter((e) => e.id !== 'atlas_month').map((e) => ({ dept: 'jarvis', title: e.label.replace(/^ESTIMATE:\s*/, ''), sub: `ESTIMATE ${F.money(e.usd)}${e.range ? ` (bad ${F.money(e.range.bad_market)}, good ${F.money(e.range.good_market)})` : ''} · not counted`, right: '' })),
    { dept: 'mercury', title: `Mercury agency this month: ${F.money(cur.mercury)} actual`, sub: cur.mercury ? 'entered by you' : 'no projection: no signed client yet' }];
  list($('oProj'), proj, row, '');
  /* simulated */
  const S = R.sim; simText(S);
  if (S) hbars($('simB'), S.items.map((i) => ({ name: `${i.name}${i.stage === 'funded' ? ' (sim-funded)' : ' (eval)'}`, v: i.profit, text: F.money(Math.round(i.profit), true) })));
  /* income by source, this year */
  const Y = ov.months.filter((m) => m.ym.startsWith(ov.year.y)), s = (k) => Y.reduce((a, m) => a + m[k], 0);
  $('iYr').textContent = `${ov.year.y} so far`;
  hbars($('iSrc'), [['MFFU payouts (from the money file)', s('payout')], ['Mercury agency (entered by you)', s('mercury')], ['Other business (entered by you)', s('biz')], ['Job (entered by you)', s('job')], ['Other (entered by you)', s('other')]]
    .map(([name, v]) => ({ name, v, text: F.money(v) })));
  const inc = [...R.payouts.map((p) => ({ k: p.date, el: row({ dept: 'home', title: `MFFU payout ${F.money(p.usd)}`, sub: `${p.date} · from the money file`, right: '' }) })),
    ...E.income.map((r) => ({ k: r.date, el: entryRow('income', r, `${F.SOURCES[r.src]}${r.label ? ': ' + r.label : ''}`, `${r.date} · entered by you`, F.money(r.usd)) }))].sort((a, b) => b.k.localeCompare(a.k));
  list($('iList'), inc.slice(0, 30), (x) => x.el, 'No income recorded yet. Payouts appear here when one reaches your bank; add your job or agency income below.');
  /* spending */
  const yb = s('bizCost'), yp = s('personal');
  fig('xBiz', yb, { noMark: true }); $('xBizN').textContent = `${F.money(s('fees'))} eval fees (confirmed)${s('subs') + s('bizSpend') ? ` + ${F.money(s('subs') + s('bizSpend'))} entered by you` : ''}${R.draftTotal ? ` · ${F.money(R.draftTotal)} waiting for your yes` : ''}`;
  fig('xPer', yp, { noMark: true }); $('xPerN').textContent = yp ? 'entered by you' : 'nothing entered yet';
  const out = [...R.fees.map((f) => ({ k: f.date, el: row({ dept: 'home', title: f.what || 'Eval purchase', sub: `${f.date} · business · confirmed (money file)`, right: F.money(f.usd), rightUp: true }) })),
    ...R.drafts.map((f) => ({ k: f.date || '0', el: row({ dept: 'home', title: f.what || 'Eval purchase', sub: `${f.date || 'date unknown'} · draft: waiting for your yes, not counted`, right: F.money(f.usd), href: '../ledger/' }) })),
    ...E.spend.map((r) => ({ k: r.date, el: entryRow('spend', r, r.label || (r.scope === 'business' ? 'Business expense' : 'Personal expense'), `${r.date} · ${r.scope}${r.essential ? ' · essential' : ''} · entered by you`, F.money(r.usd)) }))].sort((a, b) => b.k.localeCompare(a.k));
  list($('xList'), out.slice(0, 40), (x) => x.el, 'No expenses yet.');
  /* bills + subscriptions (the Personal page keeps its own: only its count / sum is read here) */
  let PB = null; try { PB = JSON.parse(localStorage.getItem('ren.personal.home') || 'null'); } catch (e) { /* no storage */ }
  const up = F.upcoming(E, t, 31);
  list($('bUp'), up, (b) => row({ dept: b.scope === 'personal' ? 'planner' : 'home', title: b.label, sub: `${b.kind} · ${b.scope} · due ${b.due}${b.inDays === 0 ? ' (today)' : b.inDays === 1 ? ' (tomorrow)' : ` (in ${b.inDays} days)`}`, right: F.money(b.usd), rightUp: true }), 'Nothing due: add your bills and subscriptions below.');
  const late = PB && PB.late ? `${PB.late} late, ` : '';
  $('bSum').textContent = late + (up.length ? `${up[0].label.slice(0, 18)} ${F.money(up[0].usd)}, ${up[0].inDays === 0 ? 'today' : up[0].inDays === 1 ? 'tomorrow' : day(up[0].due)}` : late || (PB && PB.bills7) ? `${(PB && PB.bills7) || 0} due in 7 days` : 'add your first');
  $('bMonth').textContent = ov.recurring.n ? `${F.money(ov.recurring.biz + ov.recurring.personal)} a month in all` : PB && PB.bills7 ? `On your Personal page: ${PB.bills7} bill${PB.bills7 === 1 ? '' : 's'} in the next 7 days${PB.sum7 != null ? `, ${F.money(PB.sum7)}` : ''}${PB.late ? `, ${PB.late} late` : ''}.` : 'Rent, phone, subscriptions: add one and its next date shows here.';
  list($('bList'), E.recur, (r) => entryRow('recur', r, r.label, `${r.kind} · ${r.scope} · day ${r.day} · since ${r.start}${r.essential ? ' · essential' : ''} · entered by you`, `${F.money(r.usd)}/mo`), '');
  /* tax */
  const tx = ov.taxReserve; $('tPct').value = String(tx.pct);
  $('tUsd').textContent = F.money(tx.usd);
  $('tWhy').textContent = tx.base > 0 ? `${tx.pct}% of this year's business profit (${F.money(tx.base)})` : `Nothing to set aside yet: the business is at ${F.money(tx.base)} this year (costs above income).`;
  /* goals */
  list($('gList'), E.goals, (g) => {
    const p = Math.max(0, Math.min(100, Math.round(g.saved / g.target * 100))), r = el('div', 'rw');
    const tx2 = el('div', 'tx'); tx2.appendChild(el('b', '', g.label)); tx2.appendChild(el('span', '', `${F.money(g.saved)} of ${F.money(g.target)} · ${p}% · entered by you`));
    const m = el('div', 'meter2'), i = el('i'); i.style.width = p + '%'; m.appendChild(i); m.style.marginTop = '6px'; tx2.appendChild(m);
    const inp = el('input'); inp.type = 'number'; inp.inputMode = 'decimal'; inp.min = '0'; inp.value = String(g.saved); inp.setAttribute('aria-label', `Saved for ${g.label}`);
    inp.className = 'mh-in';
    inp.addEventListener('change', () => { const v = Number(inp.value); if (Number.isFinite(v) && v >= 0) { g.saved = v; persist(); draw(); } });
    r.appendChild(el('span', 'dt home')); r.appendChild(tx2); r.classList.add('mine'); r.append(inp, edit('goals', g, g.label), del('goals', g.id, g.label)); return r;
  }, 'No goals yet.');
  /* each fold's key figure */
  const set = (id, t2) => { $(id).textContent = t2; };
  set('vFlow', `${ov.year.y}: ${F.money(ov.year.net)}`); set('vInc', `${F.money(ov.year.in)} in ${ov.year.y}`); set('vOut', `${F.money(ov.year.out)} in ${ov.year.y}`);
  set('vTax', F.money(tx.usd)); set('vGoal', E.goals.length ? `${F.money(E.goals.reduce((a, g) => a + g.saved, 0))} of ${F.money(E.goals.reduce((a, g) => a + g.target, 0))}` : 'add your first');
  freedom();
  fitNums();
  const n = E.income.length + E.spend.length + E.recur.length + E.goals.length;
  $('kN').textContent = `${n} entr${n === 1 ? 'y' : 'ies'} on this phone`;
}

function freedom() {
  const fr = F.freedom(T, E, now()), P = E.plan;
  for (const [id, k] of [['pJob', 'job'], ['pEss', 'essentials'], ['pBiz', 'bizCosts'], ['pTax', 'taxPct'], ['pSav', 'savings'], ['pEm', 'emergency'], ['pMile', 'milestone']]) { const i = $(id); if (document.activeElement !== i) i.value = P[k] == null ? '' : String(P[k]); }
  $('pBiz').placeholder = fr.bizCosts ? `${Math.round(fr.bizCosts)} (your subscriptions)` : '0';
  $('fScore').textContent = String(fr.score); $('vFree').textContent = `${fr.score} of 100`;
  $('fArc').setAttribute('stroke-dashoffset', String(301.6 * (1 - fr.score / 100)));
  const v = $('fVerdict'); v.textContent = fr.verdict.word; v.className = 'verdict ' + fr.verdict.tone;
  $('fNeed').textContent = fr.need ? `You need ${F.money(fr.need)} a month of business income (before ${Math.round(fr.tax * 100)}% tax, with ${F.money(fr.bizCosts)} business costs).` : 'Enter the job income to replace, or your essential expenses.';
  $('fAvg').textContent = `Real business income: ${F.money(Math.round(fr.avg3))} a month (last 3 full months), ${F.money(Math.round(fr.avg6))} (last 6).`;
  $('fMile').textContent = `${F.money(Math.round(fr.avg3))} of ${F.money(fr.milestone.target)} · ${fr.milestone.pct}%`;
  $('fMileBar').style.width = Math.max(fr.milestone.pct > 0 ? 2 : 0, fr.milestone.pct) + '%';
  barsWithLine($('fChart'), fr.window.months.map((m) => ({ label: m.label, v: m.v, text: F.money(m.v) })), fr.need || 0, { label: 'Real business income, last 6 full months, against what you need', lineLabel: fr.need ? `need ${F.money(fr.need)}` : '' });
  legend($('fLegend'), fr.need ? [[ACC, 'Real business income'], ['var(--hs-ink)', 'What you need (dashed)']] : [[ACC, 'Real business income']]);
  if (!fr.window.months.some((m) => m.v > 0)) $('fLegend').appendChild(el('span', '', `No real business income recorded ${fr.window.months[0].label}-${fr.window.months[5].label}.`));
  const box = $('fParts'); box.textContent = '';
  fr.parts.forEach((p) => { const d = el('div', 'part'); d.appendChild(el('span', 't-small', p.label)); d.appendChild(el('span', 'pts', `${p.pts} / ${p.max}`));
    const m = el('div', 'meter2'), i = el('i'); i.style.width = Math.round(p.pts / p.max * 100) + '%'; m.appendChild(i); d.appendChild(m); d.appendChild(el('span', 'why', p.why)); box.appendChild(d); });
  list($('fNot'), fr.notCounted, (x) => row({ dept: 'jarvis', title: x.what, sub: x.why, right: x.usd != null ? F.money(Math.round(x.usd)) : '' }), '');
}

/* forms */
const num = (v) => { const n = Number(String(v || '').replace(/[$,\s]/g, '')); return Number.isFinite(n) && n >= 0 ? n : null; };
function form(id, fn) { const f = $(id); f.addEventListener('submit', (e) => { e.preventDefault(); const d = Object.fromEntries(new FormData(f).entries()); const was = snapshot(), did = fn(d); if (!did) { msg('Check the amount and the date.'); return; } E = F.clean(E); const ok = persist(), kind = Object.keys(FORM).find((k) => FORM[k] === id); if (EDIT) stopEdit(); else { f.reset(); defaults(); } draw(); if (ok) msg(`${did === 'changed' ? 'Saved' : 'Added'}: ${d.label || NAMES[kind]}`, was); }); }
function defaults() { const d = today(); for (const id of ['inDate', 'xDate']) if (!$(id).value) $(id).value = d; if (!$('rStart').value) $('rStart').value = d.slice(0, 7); more(); }
/* what the folded half of the bill form will save, in words */
function more() { const o = (id) => $(id).selectedOptions[0].textContent, m = /^(\d{4})-(\d\d)$/.exec($('rStart').value); $('rMore').textContent = `${o('rScope')} ${o('rKind').toLowerCase()}${m ? `, since ${F.MON[m[2] - 1]} ${m[1]}` : ''}. Change`; }
$('fRec').addEventListener('change', more);
form('fIn', (d) => { const u = num(d.usd); return u != null && d.date && put('income', { date: d.date, src: d.src, label: d.label, usd: u }); });
form('fOut', (d) => { const u = num(d.usd); return u != null && d.date && put('spend', { date: d.date, scope: d.scope, label: d.label, usd: u, essential: !!d.essential }); });
form('fRec', (d) => { const u = num(d.usd); return u != null && d.label.trim() && d.start && put('recur', { label: d.label, usd: u, kind: d.kind, scope: d.scope, day: Number(d.day) || 1, start: d.start, essential: !!d.essential }); });
form('fGoal', (d) => { const tg = num(d.target); return !!tg && d.label.trim() && put('goals', { label: d.label, target: tg, saved: num(d.saved) || 0 }); });
$('fTax').addEventListener('submit', (e) => { e.preventDefault(); const v = num($('tPct').value); if (v != null && v <= 70) { E.plan.taxPct = v; const ok = persist(); draw(); if (ok) msg('Tax percent saved.'); } });
$('fPlan').addEventListener('submit', (e) => {
  e.preventDefault(); const d = Object.fromEntries(new FormData($('fPlan')).entries());
  for (const k of ['job', 'essentials', 'bizCosts', 'savings', 'emergency']) E.plan[k] = d[k] === '' ? null : num(d[k]);
  if (num(d.taxPct) != null && num(d.taxPct) <= 70) E.plan.taxPct = num(d.taxPct);
  E.plan.milestone = num(d.milestone) || F.MILESTONE; E = F.clean(E); const ok = persist(); draw(); if (ok) msg('Freedom numbers saved on this phone.');
});
/* backup */
$('kExp').addEventListener('click', () => {
  const txt = F.exportText(E, now());
  try { const a = el('a'); a.href = URL.createObjectURL(new Blob([txt], { type: 'application/json' })); a.download = `olympus-money-${today()}.json`; document.body.appendChild(a); a.click(); setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 1000); msg('Exported. Keep the file somewhere safe.'); }
  catch (e) { $('kTxt').value = txt; openTo($('kTxt')); msg('Copy the text in the box to keep it.'); }
});
function doImport(text) { const r = F.importText(text); if (!r.ok) { msg(r.error); return; } if (!confirm(`Replace this phone's entries with the ${r.n} in the export?`)) return; const was = snapshot(); stopEdit(); E = r.E; const ok = persist(); draw(); if (ok) msg(`Imported ${r.n} entries.`, was); }
$('kFile').addEventListener('change', () => { const f = $('kFile').files[0]; if (!f) return; f.text().then(doImport).catch(() => msg('Could not read the file.')); $('kFile').value = ''; });
$('kImp').addEventListener('click', () => doImport($('kTxt').value));
$('kClr').addEventListener('click', () => { if (!confirm('Delete every entry on this phone? Export first if you want a copy.')) return; const was = snapshot(); stopEdit(); E = F.blank(); const ok = persist(); draw(); if (ok) msg('Cleared.', was); });

/* one-tap add, and a link to money.html#tax (or any id inside a fold) opens its fold */
for (const b of document.querySelectorAll('[data-add]')) b.addEventListener('click', () => { stopEdit(); showForm(b.dataset.add); });
function openHash() { const t = /^#[\w-]+$/.test(location.hash) && document.getElementById(location.hash.slice(1)); if (!t) return; const d = t.querySelector(':scope > details'); if (d) d.open = true; openTo(t); t.scrollIntoView({ block: 'start' }); }
window.addEventListener('hashchange', openHash);
/* the other tab (or Home) changed the entries: show the same ones here, never write an old copy over them */
window.addEventListener('storage', (e) => { if (e.key === F.KEY) { stopEdit(); E = F.load(); draw(); } });
window.addEventListener('pageshow', (e) => { if (e.persisted && !EDIT) { E = F.load(); draw(); } });

/* the 12 months are wider than the phone (44 px a month to tap): start at the newest */
const newest = () => { const s = $('oScroll'); s.scrollLeft = s.scrollWidth; };
$('flow').querySelector('details').addEventListener('toggle', newest);
defaults(); draw(); openHash(); newest();
fetch(ROOT + 'money/truth.json?t=' + Math.floor(Date.now() / 60000), { cache: 'no-store' }).then((r) => (r.ok ? r.json() : null)).catch(() => null).then((j) => { T = j; draw(); });

/* ------------------------------------------------------------------ the coin, its ring of light, the next date, "$ a week" */
const SPLIT = 0.8;                                                 // MFFU Builder: 80% of a request reaches you (docs/ACCOUNT_RULES.md)
const COIN = { ar: 1206 / 1626, cy: 0.5038, r: 0.2805, floor: 0.7816 };   // the picture's own geometry, parts of its width (tools/films/intros/money_hs.py)
let G = null, CLK = null, wk = 0, lit = 0, hold = 0;                  // lit = how much of the ring is on (0 to 1, the entrance); hold = beads brighten under the finger
const GLOW = Array.from({ length: 16 }, (_, i) => [40 - i * 2.2, '126,66,255', .007 + .034 * (i / 15) ** 2]).concat([[4.6, '196,162,255', .9], [1.9, '255,255,255', .9]]);   // a smooth fall-off, no bands
const frac = (v) => Math.max(0, Math.min(1, v / X.goal));
/** the trading day (Mon to Fri) the profit gets there at `perWeek`, counting `start` as the first one */
export function reachDay(togo, perWeek, start) {
  let n = Math.max(1, Math.ceil(togo / (perWeek / 5) - 1e-9)); const d = new Date(start + 'T12:00:00Z');
  for (;;) { const w = d.getUTCDay(); if (w && w !== 6 && !--n) return d.toISOString().slice(0, 10); d.setUTCDate(d.getUTCDate() + 1); }
}
/** the odds sentence of business/goals.json (tools/money/goals_build.py, the one source here): paid / lost first by Jan 31, [like 2026, like 2021-25], or null */
export function odds(txt) {
  const p = /(\d+) in 100 to get there by Jan 31 in a 2026-like market, (\d+) in 100 in a 2021-25-like/.exec(txt || ''), l = /lost first: (\d+) and (\d+) in 100/.exec(txt || '');
  return p && l ? { paid: [p[1], p[2]], lost: [l[1], l[2]] } : null;
}
/* The ring is drawn only when something changes (the entrance, the slider, a new size); at rest the canvas stands still and one small light breathes in CSS.
   The costly soft light is painted once (`lamp`), then only copied. */
function geo(w, h) {
  const W = w / h >= 0.8 ? h * COIN.ar : Math.max(w, h * COIN.ar);   // whole picture on a wide screen, else it covers the hero (money-hs.css does the same)
  const cx = w / 2, cy = COIN.cy * W, R = COIN.r * W, fl = COIN.floor * W, r = R * 1.02, gap = 0.24, a0 = Math.PI / 2 + gap, span = Math.PI * 2 - gap * 2, at = (k) => a0 + span * k;
  const x0 = Math.max(0, Math.floor(cx - r - 26)), y0 = Math.max(0, Math.floor(cy - r - 26));
  return { cx, cy, R, fl, r, at, p: (k) => [cx + Math.cos(at(k)) * r, cy + Math.sin(at(k)) * r], x0, y0, w: Math.ceil(Math.min(w, cx + r + 26)) - x0, h: Math.ceil(Math.min(h, fl + R * 1.5)) - y0 };
}
const arc = (x, g, k0, k1, lw, st) => { x.beginPath(); x.arc(g.cx, g.cy, g.r, g.at(k0), g.at(k1)); x.lineWidth = lw; x.strokeStyle = st; x.stroke(); };
/** the light at rest: the lit arc and its reflection on the glass */
function lamp(x, g) {
  const now = frac(X.now), light = (a) => { x.globalCompositeOperation = 'lighter'; x.lineCap = 'round'; if (now > 0) for (const [lw, c, o] of GLOW) arc(x, g, 0, now, lw, `rgba(${c},${o * a})`); x.globalCompositeOperation = 'source-over'; };
  const X0 = g.x0, W = g.w, H = g.y0 + g.h - g.fl;
  x.save(); x.beginPath(); x.rect(X0, g.fl, W, H); x.clip(); x.translate(0, 2 * g.fl); x.scale(1, -1); arc(x, g, 0, 1, 1.2, 'rgba(210,214,235,.10)'); light(.3); x.restore();
  x.save(); x.globalCompositeOperation = 'destination-out'; const f = x.createLinearGradient(0, g.fl, 0, g.fl + g.R * 1.5); f.addColorStop(0, 'rgba(0,0,0,0)'); f.addColorStop(1, 'rgba(0,0,0,1)'); x.fillStyle = f; x.fillRect(X0, g.fl, W, H); x.restore();
  light(1);
}
/** its light on the coin's own metal, softer toward the middle */
function spill(x, g) {
  const now = frac(X.now);
  if (now > 0) {
    x.save(); x.beginPath(); x.arc(g.cx, g.cy, g.R, 0, 7); x.clip(); x.globalCompositeOperation = 'lighter'; x.lineCap = 'round';
    for (let i = 0; i < 14; i++) arc(x, g, 0, now, g.R * (1.1 - i * .078), `rgba(132,74,255,${.008 + .0021 * i})`); x.restore();
  }
}
let held = false;
const VIEW = (() => {
  const box = $('coin'); if (!HS || !box) return { redraw() {} };
  HS.view(box, { still: 'assets/hs-money-coin.webp', loop: 'assets/hs-money-coin.mp4' });
  const c = el('canvas', 'mo-ring'), tip = el('i', 'mo-tip'), mk = () => { const q = document.createElement('canvas'); return [q, q.getContext('2d')]; }, A = mk(), B = mk(), x = c.getContext('2d'); tip.hidden = true; box.append(c, tip);
  { const [q, o] = mk(), n = q.width = q.height = 148, f = o.createRadialGradient(n / 2, n / 2, 0, n / 2, n / 2, n / 2); f.addColorStop(0, 'rgba(214,190,255,.85)'); f.addColorStop(.3, 'rgba(160,104,255,.32)'); f.addColorStop(1, 'rgba(120,60,255,0)'); o.fillStyle = f; o.fillRect(0, 0, n, n); tip.append(q); }   // the halo at the tip
  let g = null, d = 1, key = '', one = false, raf = 0, last = 0, dirty = true;
  const fresh = () => { const k = `${c.width}x${c.height}:${X.now}/${X.goal}`; if (k === key && !(one && lit < 1)) return; key = k; one = false; for (const [[q, o], f] of [[A, lamp], [B, spill]]) { q.width = c.width; q.height = c.height; o.setTransform(d, 0, 0, d, -g.x0 * d, -g.y0 * d); f(o, g); } };
  function paint() {
    if (!X || !g || !(g.w > 0 && g.h > 0)) return; fresh();
    const k = 1 - Math.pow(1 - lit, 3), now = frac(X.now) * k, blit = (q) => { x.globalCompositeOperation = 'lighter'; x.drawImage(q[0], g.x0, g.y0, g.w, g.h); x.globalCompositeOperation = 'source-over'; };
    x.clearRect(g.x0, g.y0, g.w, g.h);
    /* the way still to go: a hairline, one bead for every week at the slider's pace */
    x.lineCap = 'round'; arc(x, g, 0, 1, 1.4, 'rgba(210,214,235,.30)');
    if (wk > 0 && X.togo > 0) for (let i = 1, n = Math.ceil(X.togo / wk); i <= n; i++) {
      const end = i === n, [bx, by] = g.p(frac(Math.min(X.goal, X.now + wk * i))); x.beginPath(); x.arc(bx, by, end ? 4 : 2.3, 0, 7); x.fillStyle = end ? '#fff' : `rgba(222,212,255,${.6 + .4 * hold})`; x.fill(); }
    if (k >= 1 && !one) { const o = A[1]; o.globalCompositeOperation = 'lighter'; o.drawImage(B[0], g.x0, g.y0, g.w, g.h); o.globalCompositeOperation = 'source-over'; one = true; }   // the entrance is over: one layer from here on
    if (k >= 1) blit(A);
    else if (now > 0) for (const up of [true, false]) {             // the entrance: the finished light, uncovered as far as the tip has come (above the glass, then its mirror)
      x.save(); x.beginPath(); x.rect(g.x0, up ? g.y0 : g.fl, g.w, up ? g.fl - g.y0 : g.y0 + g.h - g.fl); x.clip();
      const L = g.r * 3, a = g.at(0) - .22, b = g.at(now); x.beginPath(); x.moveTo(g.cx, up ? g.cy : 2 * g.fl - g.cy); if (up) x.arc(g.cx, g.cy, L, a, b); else x.arc(g.cx, 2 * g.fl - g.cy, L, -a, -b, true); x.closePath(); x.clip(); blit(A); x.restore(); }
    if (!one) { x.globalAlpha = k; blit(B); x.globalAlpha = 1; }
    const [hx, hy] = g.p(now); tip.style.transform = `translate(${hx.toFixed(2)}px,${hy.toFixed(2)}px)`; tip.hidden = false;
  }
  function size() {
    const r = box.offsetWidth, h = box.offsetHeight; if (!r || !h) return; g = geo(r, h); d = Math.min(3, window.devicePixelRatio || 1);
    c.style.cssText = `left:${g.x0}px;top:${g.y0}px;width:${g.w}px;height:${g.h}px`; c.width = Math.round(g.w * d); c.height = Math.round(g.h * d); x.setTransform(d, 0, 0, d, -g.x0 * d, -g.y0 * d); key = ''; paint();
  }
  const busy = () => X && (dirty || lit < 1 || Math.abs((held ? 1 : 0) - hold) > .01);
  function step(n) {
    raf = 0; const dt = last ? Math.min(.05, (n - last) / 1000) : 0; last = n; dirty = false;
    if (lit < 1) lit = Math.min(1, lit + dt / 1.1); const to = held ? 1 : 0; hold += (to - hold) * Math.min(1, dt * 9); if (Math.abs(to - hold) <= .01) hold = to;
    paint(); go();
  }
  function go() { if (raf) return; if (!busy() || HS.held()) { last = 0; return; } raf = requestAnimationFrame(step); }
  size(); try { new ResizeObserver(size).observe(box); } catch (e) { window.addEventListener('resize', size); }
  try { new MutationObserver(go).observe(document.documentElement, { attributes: true, attributeFilter: ['class'] }); } catch (e) { /* */ } document.addEventListener('visibilitychange', go);
  return { redraw() { dirty = true; if (HS.held()) paint(); else go(); } };
})();

/** the nearest last day without a trade and how many accounts share it (nq/week_review.json, this week's clock, `hard` only) */
export function lastDay(w, t) {
  const k = ((w && w.weeks) || []).filter((x) => x && x.current)[0], h = ((k && k.clock) || []).map((c) => (c && /^\d{4}-\d\d-\d\d$/.test(c.hard || '') ? c.hard : '')).filter((d) => d && d >= t).sort();
  return h.length ? { day: h[0], n: h.filter((d) => d === h[0]).length } : null;
}

/* 3:15 PM ET in the plan = the last moment; starting can take 32 minutes, so he reads half an hour earlier. On the day itself: now, then over. */
function startLine(cut, d) {
  const m = /^(\d{1,2}):(\d\d) ([AP])M/.exec(cut || ''); if (!m) return 'Needs the bot on.';
  const c = (+m[1] % 12 + (m[3] === 'P' ? 12 : 0)) * 60 + +m[2], a = c - 30, h = d === today() ? new Intl.DateTimeFormat('en-GB', { timeZone: 'America/New_York', hour: '2-digit', minute: '2-digit', hourCycle: 'h23' }).format(new Date(now() * 1000)).split(':') : [0, 0], n = +h[0] * 60 + +h[1];
  return n >= c ? `The last moment to start the bot was ${cut}.` : n >= a ? `Bot not on yet? Start it now: ${cut} is the last moment.` : `Start the bot by ${Math.floor(a / 60) % 12 || 12}:${String(a % 60).padStart(2, '0')} ${a >= 720 ? 'PM' : 'AM'} ET.`;
}
function road() {
  const P = window.PAYROAD, t = today();
  X = P && G ? P.parse(G) : null;
  document.querySelector('main').classList.remove('mo-wait');       // the plan is here (or did not load): the places kept for it go
  const nx = P && G ? P.next(G, t) : null, m = G && (G.ladder || []).filter((s) => s.status === 'next')[0];
  const ka = lastDay(CLK, t), at = ka && (/before (\d{1,2}:\d\d [AP]M ET)/.exec(((G && G.week) || []).filter((x) => x && x.date === ka.day).map((x) => x.what).join(' ')) || [])[1];
  if (ka) { $('nT').textContent = `${ka.n} account${ka.n === 1 ? ' needs' : 's need'} a trade by ${day(ka.day)}`; $('nS').textContent = startLine(at, ka.day); }
  else if (nx) { $('nT').textContent = `Next date: ${day(nx.date, true)}`; const wk = ((G && G.week) || []).find((x) => x && x.date === nx.date && x.what && x.status !== 'done'); $('nS').textContent = wk ? wk.what.split(/, then |; /)[0].replace(/\.?$/, '.') : nx.text.split(/(?<=\.)\s+/)[0]; }      // what he does that day, not why
  $('next').href = ROOT + 'business/goals.html#weekH'; $('next').hidden = !(ka || nx);
  $('when').hidden = !(X && X.togo > 0);
  if (!X) {                                                        // the honest plain version
    $('hNum').className = 'hs-line'; $('hNum').textContent = m ? m.what : 'The plan file did not load'; $('hSub').textContent = m ? '' : 'Your own entries below still work.'; $('vRoad').textContent = ''; return;
  }
  const name = X.name.replace(/\s*\(.*\)$/, ''), get = `Then ${F.money(X.ask)} comes out and ${F.money(Math.round(X.ask * SPLIT))} is yours.`;
  $('hK').textContent = `${name}\u2019s first payout`;
  $('hSub').textContent = X.togo > 0 ? `${F.money(X.now)} of ${F.money(X.goal)} made. ${get}` : `${F.money(X.goal)} is made. ${get}`;
  const word = (v) => `${F.money(Math.round(v))} to go`;
  if (X.togo > 0) { if (HS) HS.count($('hNum'), X.togo, word); else $('hNum').textContent = word(X.togo); } else $('hNum').textContent = 'Reached';
  $('vRoad').textContent = `closes at ${F.money(Math.round(X.floor))}`;
  $('cashN').textContent = `${name}\u2019s ${F.money(X.now)} is MFFU sim profit, not cash${X.asof ? ` (${clock12(X.asof)})` : ''}. It counts here when a payout reaches your bank.`;
  simText(F.overview(T, E, now()).repo.sim);
  if (HS) { if (HS.calm || !HS.once('coin', () => { lit = 0; })) lit = 1; } else lit = 1;
  if (X.togo > 0) slider(name, t);
  VIEW.redraw();
}
function slider(name, t) {
  const S = $('wk'), until = G.hold && G.hold.until, start = until && until > t ? until : t, O = odds(X.odds);
  /* its own pace: profit so far over the weeks from the day it was funded to the PC's report */
  const from = ((G.ladder || []).filter((s) => s.id === 'atlas_funded')[0] || {}).date, up = String(G.updated || '').slice(0, 10), rp = /report, ([A-Z][a-z]{2}) (\d+)/.exec(X.asof || '');
  let end = up; if (rp && up) { const mm = F.MON.indexOf(rp[1]) + 1, y = Number(up.slice(0, 4)) - (mm > Number(up.slice(5, 7)) ? 1 : 0); end = `${y}-${String(mm).padStart(2, '0')}-${rp[2].padStart(2, '0')}`; }
  const weeks = from && /^\d{4}-\d\d-\d\d$/.test(end) ? (Date.parse(end) - Date.parse(from)) / 6048e5 : 0, own = weeks >= 2 && X.now > 0 ? Math.round(X.now / weeks) : 0;
  const put = () => {
    wk = Number(S.value); const d = reachDay(X.togo, wk, start), far = d.slice(0, 4) !== start.slice(0, 4), txt = day(d, true) + (far ? `, ${d.slice(0, 4)}` : '');
    $('wkUsd').textContent = F.money(wk); $('wkDate').textContent = txt; S.setAttribute('aria-valuetext', `${F.money(wk)} a week: ${txt}`);
    S.style.setProperty('--k', String((wk - S.min) / (S.max - S.min))); $('wkOwn').setAttribute('aria-pressed', String(wk === Number(S.dataset.own)));
    VIEW.redraw();
  };
  if (own) { const v = Math.max(+S.min, Math.min(+S.max, Math.round(own / 5) * 5)); S.dataset.own = v; S.value = v; const k = (v - S.min) / (S.max - S.min); $('wkTr').style.setProperty('--o', String(k)); $('wkOwn').className = k > .5 ? 'r' : ''; $('wkOwn').hidden = false; $('wkOwn').textContent = `${name}\u2019s own pace: ${F.money(own)}`; $('wkOwn').onclick = () => { S.value = v; put(); }; }
  $('wkIf').textContent = start > t ? `, if trading restarts ${day(start).replace(' ', '\u00a0')}` : `, if ${name} is trading`;
  $('wkFrom').textContent = `Tests are not a promise. MFFU also wants 2 traded days and no day above half the profit.`;
  if (O) [['paid', 'J'], ['lost', 'L']].forEach(([k, id]) => O[k].forEach((v, i) => { $(`od${id}${i}`).textContent = v; }));
  $('odBox').textContent = O ? `Tested chance of a payout in one month of trading: ${O.paid[0]} in 100 in a market like 2026, ${O.paid[1]} in 100 like 2021-25` : 'The tested odds did not load, so this date is only arithmetic.'; if (O) { const w = document.createElement('span'), x = $('odBox'), T = x.textContent; w.style.whiteSpace = 'nowrap'; w.textContent = '2021-25'; x.replaceChildren(T.slice(0, T.lastIndexOf('2021-25')), w, T.slice(T.lastIndexOf('2021-25') + 7)); }
  $('odds').hidden = !O;
  S.oninput = put; put();
}
for (const [e, v] of [['pointerdown', true], ['pointerup', false], ['pointercancel', false]]) $('wk').addEventListener(e, () => { held = v; VIEW.redraw(); });
const get = (p) => fetch(ROOT + p, { cache: 'no-cache' }).then((r) => (r.ok ? r.json() : null)).catch(() => null);
Promise.all([get('business/goals.json'), get('nq/week_review.json')]).then(([g, w]) => { G = g; CLK = w; road(); });
