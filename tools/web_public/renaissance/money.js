/* MONEY CENTER + PROJECT FREEDOM page (PROJECT ASCEND 2026-12-09). Reads money/truth.json (the repo's real money) and this phone's entries
 * (fincore.js). Writes text only. Every entered row shows "entered by you"; sim profit and ESTIMATES stay in their own boxes.
 * HUD (day-hud-money 2026-12-17): the panels wear the hud.css kit (money-hud.css); hud.js (window.HUD) scans each panel in once and rolls its
 * big numbers up to the exact text, once the money file has answered.
 * Team wave 12-25: the road to the first payout (payroad.js) is the page's one effect (the pink particle wave is gone); everything under
 * "Real money" is folded, one row each with its key figure; every entry can be added, edited and deleted (with Undo) in place. */
import * as F from './fincore.js?v=1';
import { el, row, list, monthBars, legend, hbars, barsWithLine } from './ob2ui.js?v=3';

const $ = (id) => document.getElementById(id);
const ROOT = new URL('../', import.meta.url).href;
const HUD = window.HUD || null;                                   // hud.js (classic, deferred, runs first); the page works without it
const ACC = 'var(--hud-accent, #4aa85f)';                         // legend swatch = the panel's accent (the bars take it from money-hud.css)
let T = null, E = F.load();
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
  const s = el('span', '', F.money(v, opts && opts.sign)); s.setAttribute('data-hud-roll', ''); b.appendChild(s);   // the roll-up keeps the marker
}
/* a big HUD numeral never gets cut: shrink it a pixel at a time until it fits its column */
function fitNums() {
  for (const b of document.querySelectorAll('.mh-nums .hud-num b')) {
    b.style.fontSize = ''; let fs = parseFloat(getComputedStyle(b).fontSize) || 22, n = 0;
    while (b.scrollWidth > b.clientWidth + 0.5 && fs > 13 && n++ < 14) { fs -= 1; b.style.fontSize = fs + 'px'; }
  }
}
let fitT = 0;
window.addEventListener('resize', () => { clearTimeout(fitT); fitT = setTimeout(fitNums, 120); });
/* the scan-in + roll-up start once the money file answered (or after 1.5 s), so the numbers roll to the real figures */
let shown = false;
function reveal() {
  if (shown) return; shown = true;
  if (!HUD) return;
  HUD.observe(document);
}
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

function draw() {
  const t = now(), ov = F.overview(T, E, t), R = ov.repo, cur = ov.cur, prev = ov.prev;
  $('lead').textContent = R.has ? `Money file of ${R.asof.slice(0, 10) || 'an unknown date'}, plus what you typed on this phone.` : 'The money file did not load: showing only what you entered on this phone.';
  /* as-of stamp (night-d-ops 2026-12-10): which money these numbers are, and when it was written; a $0 is never presented as a real zero without it */
  $('oStamp').textContent = R.has ? `Real money file as of ${R.asof.slice(0, 10) || 'a date it does not give'}, plus ${E.income.length + E.spend.length + E.recur.length} rows entered on this phone. Trades are sim, not cash.` : 'The money file did not load, so $0 below means nothing entered on this phone, not a confirmed zero.';
  $('oAsof').textContent = cur.partial ? `${cur.label} so far` : cur.label;
  /* cash flow, this month */
  fig('oIn', cur.allIn); $('oInN').textContent = cur.payout ? `${F.money(cur.payout)} payouts` : cur.allIn ? 'entered by you' : 'no income recorded';
  fig('oOut', cur.allOut); $('oOutN').textContent = `${F.money(cur.bizCost)} business · ${F.money(cur.personal)} personal`;
  fig('oNet', cur.net); $('oNetN').textContent = 'in − out';
  fig('oOp', ov.year.operating);
  const twelve = ov.months.slice(-12);
  monthBars($('oChart'), twelve.map((m) => ({ label: m.label, inn: m.allIn, out: m.allOut, draft: m.draft,
    tip: [`${m.label} ${m.ym.slice(0, 4)}${m.partial ? ' (so far)' : ''}`, `In: ${F.money(m.allIn)}`, `Out: ${F.money(m.allOut)} (business ${F.money(m.bizCost)}, personal ${F.money(m.personal)})`, ...(m.draft ? [`Waiting for your yes: ${F.money(m.draft)}`] : [])] })), { id: 'm', h: 160, label: 'Last 12 months: money in and money out' });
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
  const S = R.sim; $('simT').textContent = S && S.total != null ? F.money(S.total, true) : 'waiting for data';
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
  /* bills + subscriptions */
  const up = F.upcoming(E, t, 31);
  list($('bUp'), up, (b) => row({ dept: b.scope === 'personal' ? 'planner' : 'home', title: b.label, sub: `${b.kind} · ${b.scope} · due ${b.due}${b.inDays === 0 ? ' (today)' : b.inDays === 1 ? ' (tomorrow)' : ` (in ${b.inDays} days)`}`, right: F.money(b.usd), rightUp: true }), 'Nothing due: add your bills and subscriptions below.');
  $('bSum').textContent = ov.recurring.n ? `${F.money(ov.recurring.biz + ov.recurring.personal)} a month` : 'none entered';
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
  set('vTax', F.money(tx.usd)); set('vGoal', E.goals.length ? `${F.money(E.goals.reduce((a, g) => a + g.saved, 0))} of ${F.money(E.goals.reduce((a, g) => a + g.target, 0))}` : 'none yet');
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
  legend($('fLegend'), fr.need ? [[ACC, 'Real business income'], ['var(--hud-text, #4baff1)', 'What you need (dashed)']] : [[ACC, 'Real business income']]);
  if (!fr.window.months.some((m) => m.v > 0)) $('fLegend').appendChild(el('span', '', `No real business income recorded ${fr.window.months[0].label}-${fr.window.months[5].label}.`));
  const box = $('fParts'); box.textContent = '';
  fr.parts.forEach((p) => { const d = el('div', 'part'); d.appendChild(el('span', 't-small', p.label)); d.appendChild(el('span', 'pts', `${p.pts} / ${p.max}`));
    const m = el('div', 'meter2'), i = el('i'); i.style.width = Math.round(p.pts / p.max * 100) + '%'; m.appendChild(i); d.appendChild(m); d.appendChild(el('span', 'why', p.why)); box.appendChild(d); });
  list($('fNot'), fr.notCounted, (x) => row({ dept: 'jarvis', title: x.what, sub: x.why, right: x.usd != null ? F.money(Math.round(x.usd)) : '' }), '');
}

/* forms */
const num = (v) => { const n = Number(String(v || '').replace(/[$,\s]/g, '')); return Number.isFinite(n) && n >= 0 ? n : null; };
function form(id, fn) { const f = $(id); f.addEventListener('submit', (e) => { e.preventDefault(); const d = Object.fromEntries(new FormData(f).entries()); const was = snapshot(), did = fn(d); if (!did) { msg('Check the amount and the date.'); return; } E = F.clean(E); const ok = persist(), kind = Object.keys(FORM).find((k) => FORM[k] === id); if (EDIT) stopEdit(); else { f.reset(); defaults(); } draw(); if (ok) msg(`${did === 'changed' ? 'Saved' : 'Added'}: ${d.label || NAMES[kind]}`, was); }); }
function defaults() { const d = today(); for (const id of ['inDate', 'xDate']) if (!$(id).value) $(id).value = d; if (!$('rStart').value) $('rStart').value = d.slice(0, 7); }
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
setTimeout(reveal, 1500);
fetch(ROOT + 'money/truth.json?t=' + Math.floor(Date.now() / 60000), { cache: 'no-store' }).then((r) => (r.ok ? r.json() : null)).catch(() => null).then((j) => { T = j; draw(); reveal(); });
