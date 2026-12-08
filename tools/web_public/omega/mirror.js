// MIRROR, live vs simulation (Omega, helper VAULT round 2, 2026-12-08; directive §48 #42). Read only: GET, nothing written.
// Source: nq/week_review.json weeks[].twin (the bot's own rules replayed on the PC's bars = the twin, matched per account and day to the
// live trades: matched / missed / extra / skipped, with the review's own words per row). The twin's $ is a SIMULATION at the twin's size,
// never money; the live $ is real. A row dated before an account existed (its start: the PC ledger's start day or its first real trade,
// whichever is earlier) is left out and counted, never shown as a "miss". Never: the unbought 50K #3 (rapid3), the hidden paper bot.
import { boot, getJSON, fresh, esc } from './kit.js';
import { etTime, evidence, waiting, onTap, cents, pcPost, clean, WAIT } from './vlib.js';
import { canon, hidden, namesOf, realTrades, num } from './tradelib.js';

const $ = (s) => document.querySelector(s);
const isObj = (x) => !!x && typeof x === 'object' && !Array.isArray(x);
const arr = (v) => (Array.isArray(v) ? v : []);
const ST = { matched: ['taken', 'mint'], missed: ['missed', 'red'], extra: ['live only', 'gold'], skipped: ['skipped by design', ''] };
const rTxt = (r) => (num(r) == null ? '' : `${r > 0 ? '+' : ''}${r.toFixed(1)}R`);
const S = { rows: [], accts: [], weeks: [], week: null, startsKnown: false, dropped: 0 };

boot({ art: 'bg-pantheon', nav: 'trading', back: 'gateway.html', backLabel: 'More', motes: 'gold', glows: [[50, 10, 220, 'g'], [26, 30, 130, 'v', 2], [74, 30, 130, 'v', 3.5]] });

function model(wr, lite, T) {
  const names = namesOf(lite), start = {};
  for (const r of arr(isObj(lite) && isObj(lite.mf) ? lite.mf.a : null)) if (isObj(r) && r.id && /^\d{4}-\d{2}-\d{2}$/.test(String(r.sd || ''))) start[canon(r.id)] = String(r.sd);
  for (const x of realTrades(T, null, null, wr).list) if (!start[x.acct] || x.day < start[x.acct]) start[x.acct] = x.day;   // an earlier real trade wins
  S.startsKnown = !!(isObj(lite) && isObj(lite.mf));
  const rows = [], acc = new Map();
  for (const w of arr(isObj(wr) ? wr.weeks : null)) {
    if (!isObj(w)) continue;
    for (const t of arr(w.twin)) {
      if (!isObj(t)) continue;
      const id = canon(t.id), name = names[id] || (t.name ? String(t.name) : id);
      if (hidden(id, name) || hidden(id, t.name)) continue;
      if (!acc.has(id)) acc.set(id, { id, name, matched: 0, missed: 0, extra: 0, skipped: 0, missedTwin: 0, dropped: 0, start: start[id] || null });
      const A = acc.get(id);
      for (const r of arr(t.rows)) {
        if (!isObj(r) || !r.day) continue;
        if (start[id] && String(r.day) < start[id]) { A.dropped++; S.dropped++; continue; }
        const st = ST[r.status] ? r.status : null;
        if (st) A[st]++;
        if (st === 'missed' && num(r.twin_usd) != null) A.missedTwin += r.twin_usd;
        rows.push({ week: String(w.key), label: String(w.label || w.key), id, name, day: String(r.day), hm: String(r.hm || ''), side: String(r.side || '').toUpperCase(),
          bot: r.bot ? clean(r.bot) : null, twinR: num(r.twin_r), twinUsd: num(r.twin_usd), liveUsd: num(r.live_usd), status: st, text: r.text ? clean(r.text) : '' });
      }
    }
  }
  S.rows = rows;
  S.accts = [...acc.values()];
  const wk = new Map();
  for (const r of rows) if (!wk.has(r.week)) wk.set(r.week, r.label);
  S.weeks = [...wk.entries()].sort((a, b) => (a[0] < b[0] ? 1 : -1));
  if (!S.weeks.some((w) => w[0] === S.week)) S.week = S.weeks.length ? S.weeks[0][0] : null;
}

function renderSum() {
  const el = $('#sum'), A = S.accts;
  if (!A.length) { waiting(el, 'nq/week_review.json did not load or has no twin rows'); $('#sumN').textContent = ''; return; }
  const t = (k) => A.reduce((s, a) => s + a[k], 0), exp = t('matched') + t('missed'), mt = A.reduce((s, a) => s + a.missedTwin, 0);
  $('#sumN').textContent = `${S.weeks.length} week${S.weeks.length === 1 ? '' : 's'} · ${A.length} accounts`;
  el.innerHTML = `<div class="mi-big"><b class="o-num">${esc(t('matched'))} <small>of</small> ${esc(exp)}</b><span>twin trades the live bot also took</span></div>
    <div class="o-stats c3 mi-stats">
      <div class="o-stat"><span>Missed</span><b class="o-num ${t('missed') ? 'down' : ''}">${esc(t('missed'))}</b></div>
      <div class="o-stat"><span>Live only</span><b class="o-num">${esc(t('extra'))}</b></div>
      <div class="o-stat"><span>Skipped</span><b class="o-num">${esc(t('skipped'))}</b></div>
    </div>
    <p class="mi-sim"><span class="o-badge est">simulation</span> The twin's result on the trades live missed: <b class="o-num">${esc(cents(Math.round(mt * 100) / 100, true))}</b> at the twin's size. Not money.</p>
    ${S.dropped ? `<p class="mi-drop">${esc(`${S.dropped} twin row${S.dropped === 1 ? '' : 's'} dated before an account existed: left out.`)}</p>` : ''}
    ${S.startsKnown ? '' : '<p class="mi-drop">The PC\'s report did not load: a row from before an account started may show as missed.</p>'}`;
  onTap(el, () => evidence('Live vs the twin', [['Twin trades', String(exp)], ['Taken live', String(t('matched'))], ['Missed', String(t('missed'))], ['Live only (extra)', String(t('extra'))],
    ['Skipped by design', String(t('skipped'))], ['Twin $ on the missed (simulation)', cents(Math.round(mt * 100) / 100, true)], ['Left out (before an account existed)', String(S.dropped)],
    ['File', 'nq/week_review.json']], 'Missed = the twin took it and the live account did not; live only = the live account traded where the twin did not (a size / fill difference, or the twin file is older than the trade).'));
}

function renderAcc() {
  const el = $('#acc');
  if (!S.accts.length) { waiting(el, 'nq/week_review.json did not load'); return; }
  el.innerHTML = S.accts.map((a, i) => {
    const exp = a.matched + a.missed;
    return `<div class="o-row mi-acc" data-i="${i}"><div class="t"><div>${esc(a.name)}</div><small>${esc(exp ? `${a.matched} of ${exp} taken · ${a.missed} missed` : 'no twin trade to match')}${a.extra ? esc(` · ${a.extra} live only`) : ''}${a.skipped ? esc(` · ${a.skipped} skipped`) : ''}</small></div>
      <b class="o-num ${a.missed ? 'down' : exp ? 'up' : 'dim'}">${esc(exp ? Math.round((a.matched / exp) * 100) + '%' : '—')}</b></div>`;
  }).join('');
  el.querySelectorAll('.mi-acc').forEach((n) => onTap(n, () => {
    const a = S.accts[+n.dataset.i];
    evidence(a.name, [['Taken', String(a.matched)], ['Missed', String(a.missed)], ['Live only', String(a.extra)], ['Skipped by design', String(a.skipped)],
      ['Twin $ on the missed (simulation)', cents(Math.round(a.missedTwin * 100) / 100, true)], ['Counted from', a.start ? etTime(a.start) : 'start not known'],
      ['Left out', a.dropped ? `${a.dropped} row(s) before ${etTime(a.start)}` : '']], 'The % is taken ÷ (taken + missed). Live-only trades are listed in the week below.');
  }));
}

function renderDays() {
  const el = $('#days'), wk = $('#weeks');
  if (!S.rows.length) { waiting(el, 'nq/week_review.json did not load or has no twin rows'); wk.innerHTML = ''; $('#dayN').textContent = ''; return; }
  wk.innerHTML = S.weeks.map(([k, label]) => `<button type="button" class="v-chip" data-k="${esc(k)}" aria-pressed="${k === S.week}">${esc(label)}<small>${esc(S.rows.filter((r) => r.week === k).length)}</small></button>`).join('');
  wk.querySelectorAll('button').forEach((b) => b.addEventListener('click', () => { S.week = b.dataset.k; renderDays(); }));
  const rows = S.rows.filter((r) => r.week === S.week).sort((a, b) => (a.day + a.hm < b.day + b.hm ? -1 : 1) || a.name.localeCompare(b.name));
  $('#dayN').textContent = `${rows.length} row${rows.length === 1 ? '' : 's'}`;
  const days = [...new Set(rows.map((r) => r.day))];
  el.innerHTML = days.map((d) => `<h3 class="mi-day">${esc(etTime(d))}</h3><div class="o-rows">${rows.filter((r) => r.day === d).map((r) => {
    const st = ST[r.status] || ['', ''], i = S.rows.indexOf(r);
    return `<div class="o-row mi-r" data-i="${i}"><div class="t"><div>${esc(r.hm)} · ${esc(r.side)}${r.bot ? ' · ' + esc(r.bot) : ''}</div><small>${esc(r.name)} <i class="o-badge ${st[1]}">${esc(st[0] || r.status || '')}</i></small></div>
      <div class="mi-two"><span class="mi-tw">${r.twinR != null ? 'twin ' + esc(rTxt(r.twinR)) : 'no twin'}</span><b class="o-num ${num(r.liveUsd) > 0 ? 'up' : num(r.liveUsd) < 0 ? 'down' : ''}">${r.status === 'missed' || r.status === 'skipped' ? '<em class="dim">no live trade</em>' : num(r.liveUsd) == null ? WAIT : 'live ' + esc(cents(r.liveUsd, true))}</b></div></div>`;
  }).join('')}</div>`).join('');
  el.querySelectorAll('.mi-r').forEach((n) => onTap(n, () => {
    const r = S.rows[+n.dataset.i];
    evidence(`${r.name} · ${etTime(r.day)} ${r.hm}`, [['Side', r.side], ['Bot', r.bot || 'not named'], ['Status', (ST[r.status] || [r.status])[0]],
      ['Twin (simulation)', r.twinR != null ? `${rTxt(r.twinR)} · ${cents(r.twinUsd, true)} at the twin's size, not money` : 'the twin took no trade here'],
      ['Live (real)', num(r.liveUsd) == null ? WAIT : cents(r.liveUsd, true)], ['The review says', r.text], ['File', 'nq/week_review.json · ' + r.label]],
    'Compare R with R: the twin trades its own size, so its dollars are not the account\'s.');
  }));
}

async function load() {
  const [wr, T] = await Promise.all([getJSON('nq/week_review.json'), getJSON('trading/trades.json')]);
  const lite = await pcPost(6000);
  const fr = $('#fresh');
  if (wr && num(wr.built_t)) {
    fresh(fr, wr.built_t, 24 * 3600, 'Week review');
    if (Date.now() / 1000 - wr.built_t > 72 * 3600) $('#app').setAttribute('data-stale', '1');
  } else { fr.textContent = 'Week review · ' + WAIT; }
  if (lite) { const p = $('#postFresh'); p.hidden = false; fresh(p, lite.t, 20 * 60, 'PC report'); }
  model(wr, lite, T);
  renderSum(); renderAcc(); renderDays();
}
load();
