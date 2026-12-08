// ZENITH, the morning briefing (Omega, helper VAULT, 2026-12-08; directive §65). Read only; built ONLY from published files.
// Each section: up to a few lines, its file + time (a freshness chip), and an evidence sheet on tap. An empty section says so.
//   I accounts    home.json + the PC's 15-min status post (olympus/truth.js withPcFeed -> accountsOf + extraOf; the paper bot never shown)
//   II market     nq/brief.json (headline, where, VIX / VXN band, stale data notes) + edge.json (edge lights)
//   III money     money/truth.json (net = the file's net; paid; spent confirmed; drafts waiting apart; open = not money)
//   IV system     nq/updates.json (the watch's items; the unbought Rapid EOD 50K slot's lines left out)
//   V trades      trading/trades.json (src live = the PC's real MFFU trades on eval / sim accounts) + nq/brief.json prev_recap
//   VI research   clio/hub.json (leads = discoveries, rejected = failures, newest first)
//   VII calendar  nq/econ_calendar.json (next events, countdown, impact)
//   VIII unsure   drafts to confirm, files past their age limit (olympus/sla.json), brief stale notes, edge lights not green
//   IX priorities omega/data/backlog.json when published; else "waiting"
import { boot, getJSON, fmt, fresh, esc, tsec } from './kit.js';
import { accountsOf, extraOf, agesOf, withPcFeed } from '../olympus/truth.js';
import { etTime, evidence, hiddenSlot, clean, cents, hud, until, etEpoch, onTap, todayET, WAIT } from './vlib.js';

const $ = (s) => document.querySelector(s);
const num = (v) => (typeof v === 'number' && Number.isFinite(v) ? v : null);
const arr = (x) => (Array.isArray(x) ? x : []);
const slotLine = (s) => hiddenSlot(s) || /rapid\s*eod\s*50\s*k/i.test(String(s || ''));
const H = 3600;

boot({ art: 'bg-pantheon', nav: 'more', back: 'gateway.html', backLabel: 'More', motes: 'gold',
  glows: [[50, 6, 200, 'v'], [26, 33, 150, 'g', 1], [74, 33, 150, 'c', 2.5], [26, 56, 140, 'v', 4], [74, 56, 140, 'v', 1.5]] });

try { $('#day').textContent = 'Zenith · ' + new Date().toLocaleDateString('en-US', { timeZone: 'America/New_York', weekday: 'long', month: 'short', day: 'numeric' }); } catch (e) { /* keep */ }

const go = (id) => () => { const el = document.getElementById(id); if (el) el.scrollIntoView({ behavior: 'smooth', block: 'start' }); };
const HUD = hud({ w: 860, h: 1859, spacer: $('.bz-band'), bottom: 1190, labels: [
  { x: 205, y: 455, html: '<span>Money</span><b>…</b>', tap: go('s-money') },
  { x: 652, y: 455, html: '<span>Market</span><b>…</b>', tap: go('s-mkt') },
  { x: 196, y: 865, html: '<span>System</span><b>…</b>', tap: go('s-sys') },
  { x: 664, y: 865, html: '<span>Research</span><b>…</b>', tap: go('s-res') },
] });
const hudSet = (i, k, v) => HUD.set(i, `<span>${esc(k)}</span><b>${esc(v)}</b>`);

/** fill one section: lines (html strings), foot = [{ file, t, sla }], ev = () => evidence(...) */
function fill(id, o) {
  const s = document.getElementById(id), b = s.querySelector('.bz-b');
  const lines = arr(o.lines).filter(Boolean);
  b.innerHTML = (lines.length ? lines.map((l) => `<p class="bz-l">${l}</p>`).join('') : `<p class="bz-l bz-empty">${esc(o.empty || 'Nothing published for this yet.')}</p>`) +
    `<div class="bz-f">${arr(o.foot).map((f, i) => `<span class="o-fresh" data-i="${i}"></span><span class="bz-src">${esc(f.file)}</span>`).join('')}<span class="bz-ev">Evidence ›</span></div>`;
  arr(o.foot).forEach((f, i) => { const c = b.querySelector(`.o-fresh[data-i="${i}"]`); if (f.t == null && f.word) { c.textContent = f.word; c.classList.add('o-fresh'); } else fresh(c, f.t, f.sla || 12 * H); });
  if (o.ev && !s.dataset.tap) { s.dataset.tap = '1'; onTap(s, () => o.ev()); s.setAttribute('aria-label', s.querySelector('h2').textContent + ': open the evidence'); }
}
const waitSec = (id, file) => fill(id, { lines: [], empty: `${WAIT}: ${file} did not load`, foot: [{ file, t: null }], ev: () => evidence('Evidence', [['File', file], ['State', WAIT]]) });

// ------------------------------------------------------------------ I accounts (the PC's report through the site's own data layer)
function accounts(home, T) {
  if (!home && !T) { waitSec('s-acct', 'home.json'); return null; }
  const A = home ? accountsOf(home) : {}, ages = home ? agesOf(home) : { pc: { t: null, words: '', short: '' }, cloud: { t: null } };
  const list = ['lit', 'atlas'].map((k) => A[k]).filter((a) => a && a.has)
    .concat(home ? extraOf(home).filter((a) => !hiddenSlot(`${a.name} ${a.id}`) && !(a.size === '50K' && /rapid/i.test(a.name))) : []);
  // the PC's other accounts the site feed did not carry this time: the money file's rows (the same PC report, at its own time)
  const key = (x) => String(x || '').toLowerCase().replace(/\b(mffu|builder)\b/g, '').replace(/[^a-z0-9]/g, '');
  const have = new Set(list.map((a) => key(a.name)));
  const O = T && T.open && T.open.state === 'ok' ? T.open : null;
  arr(O && O.items).filter((i) => !hiddenSlot(i.name) && !have.has(key(i.name))).forEach((i) => list.push({ key: 'm:' + i.name, name: i.name, size: '', has: true,
    kind: /funded/i.test(String(i.stage)) ? 'funded' : 'eval', profit: num(i.profit), balance: num(i.balance), room: null, toTarget: null, t: tsec(i.asof || O.asof), viaMoney: true }));
  const nm = (a) => (a.key === 'lit' || a.key === 'atlas' ? `${a.name} ${a.size}` : a.name);
  const line = (a) => {
    const bits = [a.kind];
    if (a.profit != null) bits.push(`${fmt.usd(a.profit, true)} open (sim)`);
    if (a.kind !== 'funded' && a.toTarget != null) bits.push(a.toTarget > 0 ? `${fmt.usd(a.toTarget)} to pass` : 'target reached');
    if (a.room != null) bits.push(`room ${fmt.usd(a.room)}`);
    if (a.viaMoney) bits.push('money file ' + etTime(a.t).replace(/^\w+ \d+, /, ''));
    return `<span class="bz-acc"><b>${esc(clean(nm(a)))}</b> <span>${esc(bits.join(' · '))}</span></span>`;
  };
  const nF = list.filter((a) => a.kind === 'funded').length;
  fill('s-acct', {
    lines: list.length ? [`<b class="o-num">${list.length}</b> real accounts · ${list.length - nF} eval, ${nF} funded`].concat(list.map(line)) : [],
    empty: 'No account numbers in home.json or the PC report yet.',
    foot: [{ file: 'PC report', t: ages.pc.t, sla: 20 * 60 }].concat(list.some((a) => a.viaMoney) ? [{ file: 'money/truth.json open', t: O && O.asof, sla: 6 * H }] : []),
    ev: () => evidence('Accounts · evidence', list.map((a) => [clean(nm(a)) + (a.viaMoney ? ' (money file)' : ''), [a.kind, a.profit != null ? fmt.usd(a.profit, true) + ' open (sim)' : '', a.balance != null ? 'balance ' + fmt.usd(a.balance) : '', a.room != null ? 'room ' + fmt.usd(a.room) : '', a.toTarget != null && a.kind !== 'funded' ? fmt.usd(a.toTarget) + ' to pass' : ''].filter(Boolean).join(' · ')])
      .concat([['Source', 'home.json + the PC status post (olympus/truth.js accountsOf / extraOf)'], ['PC report', ages.pc.t ? etTime(ages.pc.t) + ' (' + ages.pc.words + ' ago)' : 'none yet'], ['Cloud copy', ages.cloud.t ? etTime(ages.cloud.t) : '']]),
    'Balances are MFFU sim / eval numbers: not money until a payout reaches your bank.'),
  });
  return { n: list.length, pc: ages.pc };
}

// ------------------------------------------------------------------ II market + session
function market(B, E) {
  if (!B && !E) { waitSec('s-mkt', 'nq/brief.json'); hudSet(1, 'Market', WAIT); return null; }
  const M = (B && B.market) || {}, vx = M.vix || {}, vn = M.vxn || {}, bots = (E && E.bots) || {};
  const band = (x, n) => (x && num(x.value) != null ? `${n} ${x.value} ${x.band || ''}`.trim() + (x.date ? ` (${etTime(x.date)})` : '') : '');
  const lights = ['lit', 'atlas'].filter((k) => bots[k]).map((k) => `${clean(bots[k].name)} ${bots[k].light}`);
  fill('s-mkt', {
    lines: [B && B.headline ? esc(clean(B.headline)) : '', M.where_text ? `<span class="dim">${esc(M.where_text)}</span>` : '',
      [band(vx, 'VIX'), band(vn, 'VXN')].filter(Boolean).length ? esc([band(vx, 'VIX'), band(vn, 'VXN')].filter(Boolean).join(' · ')) : '',
      lights.length ? 'Edge lights: ' + esc(lights.join(' · ')) : ''],
    foot: [{ file: 'nq/brief.json', t: B && B.built_at, sla: 12 * H }, { file: 'edge.json', t: E && (E.built || (E.eh && E.eh.t)), sla: 12 * H }],
    ev: () => evidence('Market · evidence', [['Headline', B && clean(B.headline)], ['Phase', B && B.phase], ['Last', M.last != null ? fmt.price(M.last) : ''],
      ['Prior day', M.prior_day ? `high ${fmt.price(M.prior_day.high)} · low ${fmt.price(M.prior_day.low)} · close ${fmt.price(M.prior_day.close)} (${M.prior_day.day})` : ''],
      ['VIX', band(vx, 'VIX')], ['VXN', band(vn, 'VXN')], ['Bias', B && B.bias ? `${B.bias.call} (${B.bias.why_none || B.bias.rule_id || ''})` : ''],
      ...arr(B && B.data && B.data.stale).map((s, i) => ['Data note ' + (i + 1), s]),
      ...['lit', 'atlas'].filter((k) => bots[k]).map((k) => [`Edge ${clean(bots[k].name)}`, `${bots[k].light} · PF ${bots[k].pf} · ${bots[k].tpw} trades/wk · ${fmt.usd(bots[k].usd_month)}/mo backtest (${bots[k].to})`]),
      ['Brief built', etTime(B && B.built_at)], ['Edge built', etTime(E && E.built)]], arr(B && B.notes).map(clean).join(' ')),
  });
  hudSet(1, 'Market', vn.band ? `VXN ${vn.band}` : vx.band ? `VIX ${vx.band}` : M.where || WAIT);
  return { band: vn.band || vx.band || '' };
}

// ------------------------------------------------------------------ III money
function money(T) {
  if (!T) { waitSec('s-money', 'money/truth.json'); hudSet(0, 'Net cash', WAIT); return null; }
  const R = T.realized || {}, S = T.spent || {}, N = T.net || {}, O = T.open || {};
  const net = N.state === 'ok' ? num(N.usd) : null, paid = R.state === 'ok' ? num(R.total) : null, spent = S.state === 'ok' ? num(S.confirmed_total) : null;
  const drafts = arr(S.drafts).filter((d) => !hiddenSlot(d.what)), dT = drafts.reduce((a, d) => a + (num(d.usd) || 0), 0);
  const ent = arr(R.items).map((i) => ({ d: i.date, w: `${i.firm || 'Payout'} paid ${cents(i.received)}` }))
    .concat(arr(S.items).map((i) => ({ d: i.date, w: `${i.what} ${cents(i.usd)} · confirmed` })), drafts.map((i) => ({ d: i.date, w: `${i.what} ${cents(i.usd)} · waiting for your OK` })))
    .filter((e) => e.d).sort((a, b) => String(b.d).localeCompare(String(a.d)));
  const oItems = arr(O.items).filter((i) => !hiddenSlot(i.name)), oT = O.state === 'ok' ? num(O.total) - arr(O.items).filter((i) => hiddenSlot(i.name)).reduce((a, i) => a + (num(i.profit) || 0), 0) : null;
  fill('s-money', {
    lines: [`Net real money <b class="o-num ${net < 0 ? 'down' : net > 0 ? 'up' : ''}">${esc(cents(net))}</b> = paid ${esc(cents(paid))} − spent ${esc(cents(spent))}`,
      drafts.length ? `${drafts.length} purchase${drafts.length > 1 ? 's' : ''} (${esc(cents(Math.round(dT * 100) / 100))}) wait for your OK: not counted yet` : '',
      ent.length ? `<span class="dim">Newest entry ${esc(etTime(ent[0].d))}: ${esc(clean(ent[0].w))}</span>` : '',
      oT != null ? `<span class="dim">Open on sim / eval accounts ${esc(fmt.usd(Math.round(oT), true))}: not money</span>` : ''],
    foot: [{ file: 'money/truth.json', t: num(T.built) || T.asof, sla: 12 * H }],
    ev: () => evidence('Money · evidence', [['Net (file)', cents(net)], ['Paid to you', cents(paid)], ['Spent, confirmed', cents(spent)],
      ['Waiting for your OK', drafts.length ? `${drafts.length} · ${cents(Math.round(dT * 100) / 100)}` : 'none'], ...ent.slice(0, 6).map((e) => [e.d, clean(e.w)]),
      ['Open (sim, not money)', oT != null ? fmt.usd(Math.round(oT), true) + ` on ${oItems.length} accounts` : WAIT], ['File', 'money/truth.json'], ['Built', etTime(num(T.built) || T.asof)]],
    'The full vault is Midas (omega/midas.html). Boxes are never added together.'),
  });
  hudSet(0, 'Net cash', cents(net));
  const bt = num(T.built) || tsec(T.asof), age = bt != null ? Date.now() / 1000 - bt : null;
  return { net, drafts: drafts.length, dT, age, old: age != null && age > (num(T.stale_after_h) || 36) * H };
}

// ------------------------------------------------------------------ IV system
function system(U) {
  if (!U) { waitSec('s-sys', 'nq/updates.json'); hudSet(2, 'System', WAIT); return null; }
  const items = arr(U.items).filter((i) => i && !/rapid3|slot:/i.test(String(i.k || '')) && !slotLine(i.txt)).sort((a, b) => (num(b.t) || 0) - (num(a.t) || 0));
  const bad = items.filter((i) => /warn|bad|err|alert|crit/i.test(String(i.lvl || '')) && !/^fixed/i.test(String(i.k || '')));
  const fixed = items.filter((i) => /^fixed/i.test(String(i.k || '')) && Date.now() / 1000 - (num(i.t) || 0) < 24 * H);
  const watch = items.find((i) => i.k === 'watch'), pc = items.find((i) => i.k === 'pc');
  fill('s-sys', {
    lines: [bad.length ? `<b class="down">${bad.length} open issue${bad.length > 1 ? 's' : ''}</b>: ${esc(clean(bad[0].txt))}` : '<b class="up">No open issue</b> in the watch list',
      watch ? esc(clean(watch.txt)) : '', pc ? `<span class="dim">${esc(clean(pc.txt))}</span>` : '',
      fixed.length ? `<span class="dim">${fixed.length} fixed in the last 24 h</span>` : ''],
    foot: [{ file: 'nq/updates.json', t: U.t, sla: 2 * H }],
    ev: () => evidence('System · evidence', items.slice(0, 16).map((i) => [`${etTime(i.t)} · ${i.lvl || ''}`, clean(i.txt)]).concat([['File', 'nq/updates.json'], ['Written', etTime(U.t)]])),
  });
  const age = num(U.t) != null ? Date.now() / 1000 - U.t : null, old = age != null && age > 6 * H;
  hudSet(2, 'System', (bad.length ? `${bad.length} issue${bad.length > 1 ? 's' : ''}` : 'no open issue') + (old ? ` · ${fmt.ago(age)}` : ''));
  return { bad: bad.length, old, age };
}

// ------------------------------------------------------------------ V trades
function trades(TR, B) {
  const live = arr(TR && TR.trades).filter((t) => t && t.src === 'live').sort((a, b) => (num(b.t) || 0) - (num(a.t) || 0));
  const accts = (TR && TR.accts) || {}, rec = B && B.prev_recap;
  if (!TR && !rec) { waitSec('s-trades', 'trading/trades.json'); return; }
  const who = (t) => { const a = accts[String(t.id || '').split('.')[1]] || accts[t.acct], n = a && a.name && !/^account\s/i.test(a.name) ? a.name : ''; return clean(n || `${t.bot || ''} account`); };
  const row = (t) => `<span class="bz-tr"><span class="bz-td">${esc(etTime(t.day))}</span> ${esc(who(t))} · ${esc(t.side || '')} · <b class="o-num ${num(t.usd) > 0 ? 'up' : num(t.usd) < 0 ? 'down' : ''}">${esc(fmt.usd(t.usd, true))}</b> <span class="dim">${num(t.r) != null ? esc(t.r.toFixed(2)) + 'R' : ''} sim</span></span>`;
  const up = TR && TR.upto ? [TR.upto.live_lit, TR.upto.live_atlas].filter(Boolean).sort().pop() : null;
  fill('s-trades', {
    lines: (rec && rec.traded ? [`<span class="dim">${esc(etTime(rec.day))}: ${esc(clean(rec.traded))}</span>`] : []).concat(live.slice(0, 4).map(row)),
    empty: 'No real trade in the published trade list.',
    foot: [{ file: 'trading/trades.json', t: up, sla: 36 * H }].concat(rec ? [{ file: 'nq/brief.json recap', t: B.built_at, sla: 12 * H }] : []),
    ev: () => evidence('Recent trades · evidence', live.slice(0, 12).map((t) => [`${t.day} ${t.hm || ''}`, `${who(t)} · ${t.bot} ${t.side || ''} · ${fmt.usd(t.usd, true)} · ${num(t.r) != null ? t.r.toFixed(2) + 'R' : ''} · exit ${t.k || '?'}`])
      .concat([['Live trades in file', String(live.length)], ['Newest day', up || ''], ['File', 'trading/trades.json (src live = the PC\'s MFFU trades)']]),
    'These are trades on MFFU sim / eval accounts: their $ is account profit, not money in your bank.'),
  });
}

// ------------------------------------------------------------------ VI research
function research(C) {
  if (!C) { waitSec('s-res', 'clio/hub.json'); hudSet(3, 'Research', WAIT); return null; }
  const by = (x) => arr(x).slice().sort((a, b) => String(b.date || b.added || '').localeCompare(String(a.date || a.added || '')));
  const leads = by(C.leads), rej = by(C.rejected), cnt = C.counts || {};
  const short = (i) => clean(String(i.line || i.title || '').replace(/\s+/g, ' ')).slice(0, 150) + (String(i.line || '').length > 150 ? '…' : '');
  fill('s-res', {
    lines: [`<b class="o-num">${fmt.int(cnt.works)}</b> live · <b class="o-num">${fmt.int(cnt.leads)}</b> leads · <b class="o-num">${fmt.int(cnt.rejected)}</b> rejected · <b class="o-num">${fmt.int(cnt.decide)}</b> to decide`,
      leads[0] ? `<span class="bz-tag vio">Found</span> ${esc(clean(leads[0].title))}` : '',
      rej[0] ? `<span class="bz-tag red">Failed</span> ${esc(clean(rej[0].title))}` : ''],
    foot: [{ file: 'clio/hub.json', t: C.built, sla: 72 * H }],
    ev: () => evidence('Research · evidence', leads.slice(0, 4).map((i) => [`Lead · ${i.date || '?'}`, clean(i.title) + ' — ' + short(i)])
      .concat(rej.slice(0, 4).map((i) => [`Rejected · ${i.date || '?'}`, clean(i.title) + ' — ' + short(i)]), [['File', 'clio/hub.json'], ['Built', C.built], ['All of it', 'Athena (omega/athena.html) · Clio (clio/)']]),
    'Backtests are past trades, not a promise.'),
  });
  hudSet(3, 'Research', `${fmt.int(cnt.leads)} leads`);
  return {};
}

// ------------------------------------------------------------------ VII calendar
function calendar(K) {
  if (!K) { waitSec('s-cal', 'nq/econ_calendar.json'); return null; }
  const now = Date.now() / 1000;
  const ev = arr(K.events).map((e) => ({ ...e, t: etEpoch(e.date, e.time) })).filter((e) => e.t != null && e.t > now - 1800).sort((a, b) => a.t - b.t);
  const built = /^\d{4}-\d{2}-\d{2} \d{2}:\d{2}/.test(String(K.built || '')) ? etEpoch(K.built.slice(0, 10), K.built.slice(11, 16)) : tsec(K.built);
  const row = (e) => `<span class="bz-ev2"><span class="bz-imp ${e.impact === 'high' ? 'hi' : e.impact === 'medium' ? 'md' : ''}">${esc(e.impact || '')}</span> ${esc(clean(e.title))} <span class="dim">${esc(etTime(e.t))} · in ${esc(until(e.t))}</span></span>`;
  fill('s-cal', {
    lines: ev.slice(0, 4).map(row).concat(K.to ? [`<span class="dim">The calendar file runs to ${esc(etTime(K.to))}.</span>`] : []),
    empty: `No upcoming event in the calendar file (it runs to ${K.to || '?'}).`,
    foot: [{ file: 'nq/econ_calendar.json', t: built, sla: 7 * 24 * H }],
    ev: () => evidence('Coming up · evidence', ev.slice(0, 12).map((e) => [`${e.date} ${e.time} ET`, `${clean(e.title)} · ${e.impact || ''} · ${clean(e.src || '')}`]).concat([['File', 'nq/econ_calendar.json'], ['Built', String(K.built || '')], ['Covers', `${K.from || '?'} to ${K.to || '?'}`]])),
  });
  return { next: ev.find((e) => e.impact === 'high') || ev[0] || null };
}

// ------------------------------------------------------------------ VIII uncertainties (only facts the files state)
function unsure(m, S, B, E, a) {
  const L = [], ev = [];
  if (m && m.drafts) { L.push(`${m.drafts} purchase${m.drafts > 1 ? 's' : ''} (${cents(Math.round(m.dT * 100) / 100)}) not confirmed: the spend could be higher`); ev.push(['Money drafts', `${m.drafts} · money/truth.json`]); }
  if (S && S.files) {
    const st = Object.entries(S.files).filter(([, v]) => v && v.status === 'stale').sort((x, y) => (y[1].age_h || 0) - (x[1].age_h || 0));
    if (st.length) { L.push(`${st.length} site file${st.length > 1 ? 's are' : ' is'} older than its limit (oldest: ${st[0][1].label || st[0][0]}, ${Math.round(st[0][1].age_h / 24)} d)`); st.slice(0, 10).forEach(([k, v]) => ev.push([k, `${v.label || ''} · ${Math.round(v.age_h)} h old (limit ${v.max_h} h)`])); }
  }
  arr(B && B.data && B.data.stale).forEach((s) => { L.push(clean(s)); ev.push(['Brief data note', clean(s)]); });
  const bots = (E && E.bots) || {};
  ['lit', 'atlas'].forEach((k) => { const b = bots[k]; if (b && b.light && b.light !== 'GREEN') { L.push(`${clean(b.name)}'s edge light is ${b.light} (${b.n} trades in ${b.sessions} sessions)`); ev.push([`Edge ${clean(b.name)}`, `${b.light} · ${clean(b.basis || '')}`]); } });
  if (a && a.pc && (a.pc.t == null || a.pc.age > 20 * 60)) { L.push(`The PC report is ${a.pc.t == null ? 'missing' : a.pc.words + ' old'}: account numbers may have moved`); ev.push(['PC report', a.pc.t ? etTime(a.pc.t) : 'none']); }
  fill('s-unc', {
    lines: L.slice(0, 4).map((x) => esc(x)),
    empty: 'The published files flag nothing uncertain right now.',
    foot: [{ file: 'olympus/sla.json', t: S && S.built, sla: 12 * H }],
    ev: () => evidence('Not sure yet · evidence', ev.concat([['Sources', 'money/truth.json · olympus/sla.json · nq/brief.json · edge.json · PC report']])),
  });
}

// ------------------------------------------------------------------ IX priorities
function priorities(P) {
  const list = P ? arr(Array.isArray(P) ? P : P.items || P.backlog || P.priorities) : [];
  const title = (i) => clean(typeof i === 'string' ? i : i.title || i.name || i.what || '');
  const open = list.filter((i) => title(i) && !/^(done|closed|shipped)$/i.test(String(i.status || '')));
  fill('s-pri', {
    lines: open.slice(0, 3).map((i, k) => `<span class="bz-pri"><b>${k + 1}</b> ${esc(title(i))}${i.status ? ` <span class="dim">· ${esc(clean(i.status))}</span>` : ''}</span>`),
    empty: P ? 'The backlog file has no open item.' : `${WAIT}: no priority list is published yet (omega/data/backlog.json).`,
    foot: [{ file: 'omega/data/backlog.json', t: P && (P.built || P.asof || P.t), word: P ? '' : 'not published', sla: 24 * H }],
    ev: () => evidence('Top priorities · evidence', open.slice(0, 12).map((i, k) => [String(k + 1), title(i) + (i.status ? ' · ' + clean(i.status) : '')]).concat([['File', 'omega/data/backlog.json'], ['State', P ? 'published' : 'not published yet']])),
  });
}

(async () => {
  const g = (f) => getJSON(f);
  const [home0, B, E, T, U, TR, C, K, S, P] = await Promise.all(['home.json', 'nq/brief.json', 'edge.json', 'money/truth.json', 'nq/updates.json',
    'trading/trades.json', 'clio/hub.json', 'nq/econ_calendar.json', 'olympus/sla.json', 'omega/data/backlog.json'].map(g));
  const Tm = T && T.kind === 'olympus-money-truth' ? T : null;
  const m = money(Tm), mk = market(B, E), sy = system(U);
  trades(TR, B); research(C);
  const cal = calendar(K);
  priorities(P);
  const home = home0 ? await withPcFeed(home0) : null;
  const a = accounts(home, Tm);
  unsure(m, S, B, E, a);
  // the one line: only facts from the sections above
  const parts = [];
  if (m) parts.push(`Net real money ${cents(m.net)}` + (m.old ? ` (money file ${fmt.ago(m.age)})` : ''));
  if (a) parts.push(`${a.n} real accounts${a.pc && a.pc.t ? `, PC report ${a.pc.short}` : ''}`);
  if (cal && cal.next) parts.push(`next: ${clean(cal.next.title)} in ${until(cal.next.t)}`);
  if (sy) parts.push((sy.bad ? `${sy.bad} open system issue${sy.bad > 1 ? 's' : ''}` : 'no open system issue') + (sy.old ? ` (watch file ${fmt.ago(sy.age)})` : ''));
  $('#leadLine').textContent = parts.length ? parts.join(' · ') + '.' : WAIT;
  const ch = $('#leadChips'); ch.innerHTML = '';
  if (mk && mk.band) { const c = document.createElement('span'); c.className = 'o-badge'; c.textContent = 'volatility ' + mk.band; ch.appendChild(c); }
  const d = document.createElement('span'); d.className = 'o-badge gold'; d.textContent = todayET(); ch.appendChild(d);
  HUD.place();
})();
