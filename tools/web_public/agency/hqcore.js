// AGENCY HQ core (ES module: no DOM, no network, no storage). What the owner's cockpit shows, from plain data only:
//   bot      = renaissance/agency_bot.json, the public file of the nightly agency bot (shops waiting for a yes or no, what it checked)
//   decisions / calls = his Approve / Skip and call results from the Agency tab (this phone)
//   deals    = what he entered here (this phone)      offers = the Offers page's clients (this phone)
//   data     = hq_data.json (python -m agency.hq_data): the price book, the call-rate estimates, which shops already have a preview site
// A number is only ever a published count or something he entered. The practice city never reaches this file.
// Tests: tests/test_w26_a_hq.py runs it in node.

export const GOAL = 5000;
export const DEALS_KEY = 'agency.hq.deals.v1', MOVES_KEY = 'agency.hq.moves.v1', WEEK_KEY = 'agency.hq.week.v1', PICK_KEY = 'agency.hq.pick.v1', LOG_KEY = 'agency.hq.log.v1';
export const STAGES = [
  { id: 'decide', label: 'To decide', empty: 'Every shop is decided. New ones come with the nightly run.' },
  { id: 'call', label: 'To call', empty: 'Say yes to a shop and it waits here.' },
  { id: 'talk', label: 'Talking', empty: 'Shops that want to hear more.' },
  { id: 'prop', label: 'Proposal sent', empty: 'Shops with your price in hand.' },
  { id: 'won', label: 'Clients', empty: 'Your first client lights the first window.' },
  { id: 'lost', label: 'Not now', empty: 'Nobody has said no.' },
];
const STAGE = Object.fromEntries(STAGES.map((s) => [s.id, s]));
export const OWN_STAGES = ['call', 'talk', 'prop', 'won', 'lost'];
const ID = /^[A-Za-z0-9._:-]{1,80}$/, YMD = /^\d{4}-\d{2}-\d{2}$/, HREF = /^(?!\/)(?!.*\.\.)[a-z0-9_./-]+$/i;
const isObj = (x) => !!x && typeof x === 'object' && !Array.isArray(x);
export const str = (v, n) => (typeof v === 'string' ? v.replace(/[\u0000-\u001f\u007f]/g, ' ').replace(/\s+/g, ' ').trim().slice(0, n || 200) : '');
export const num = (v) => { const x = typeof v === 'string' && v.trim() ? Number(v.replace(/[$,\s]/g, '')) : v; return typeof x === 'number' && Number.isFinite(x) ? x : null; };
const pos = (v, max) => { const x = num(v); return x == null || x < 0 || x > max ? null : Math.round(x); };
export const usd = (v) => '$' + Math.round(num(v) || 0).toLocaleString('en-US');
export const plural = (n, one, many) => Math.round(n).toLocaleString('en-US') + ' ' + (n === 1 ? one : many || one + 's');
export function addDays(ymd, n) { const [y, m, d] = ymd.split('-').map(Number); return new Date(Date.UTC(y, m - 1, d + n)).toISOString().slice(0, 10); }
export function daysBetween(a, b) { return Math.round((Date.parse(b + 'T00:00:00Z') - Date.parse(a + 'T00:00:00Z')) / 864e5); }

// ------------------------------------------------------------------------------------------------ the published files
export function normData(d) {
  d = isObj(d) ? d : {};
  const packages = (Array.isArray(d.packages) ? d.packages : []).filter(isObj).map((p) => ({ id: str(p.id, 20), name: str(p.name, 30), setup: pos(p.setup, 1e6), monthly: pos(p.monthly, 1e5), min_months: pos(p.min_months, 60) || 0 }))
    .filter((p) => ID.test(p.id) && p.name && p.setup != null && p.monthly);
  const r = isObj(d.rates) ? d.rates : {}, sites = {};
  if (isObj(d.sites)) for (const [k, v] of Object.entries(d.sites)) if (ID.test(k) && /^f\/[a-z0-9]+\/$/.test(v)) sites[k] = v;
  const churn = num(r.churn), dials = num(r.dials_per_client), days = num(r.working_days);
  return { packages, deposit_pct: pos(d.deposit_pct, 100) || 50, sites, site_count: pos(d.site_count, 1e6) || 0,
    rates: { churn: churn != null && churn >= 0 && churn < 1 ? churn : 0, dials: dials > 0 ? dials : 0, days: days > 0 ? days : 20 } };
}
export function pkg(data, id) { return data.packages.find((p) => p.id === id || p.name === id) || data.packages[0] || null; }

export function normBot(b) {
  if (!isObj(b) || b.kind !== 'agency-bot') return null;
  const seen = new Set(), pool = isObj(b.pool) ? b.pool : {}, ck = isObj(pool.checked_tonight) ? pool.checked_tonight : {};
  const queue = (Array.isArray(b.queue) ? b.queue : []).filter((q) => isObj(q) && ID.test(String(q.id)) && str(q.name) && !seen.has(q.id) && seen.add(q.id))
    .map((q) => ({ id: q.id, name: str(q.name, 80), town: str(q.town, 40), trade: str(q.trade, 40), site: str(q.site, 12), pkg: str(q.package, 40), channel: str(q.channel, 12), why: str(Array.isArray(q.why) ? q.why[0] : '', 160) }));
  return { made: str(b.made, 40), area: str(isObj(b.area) ? b.area.label : '', 60), queue, ready: b.sender_ready === true,
    found: pos(pool.found, 1e8) || 0, reach: pos(pool.eligible, 1e8) || 0, tried: pos(ck.tried, 1e6) || 0, down: pos(ck.down, 1e6) || 0, up: pos(ck.up, 1e6) || 0 };
}

export function normSections(d) {
  d = isObj(d) ? d : {};
  const all = isObj(d.sections) ? d.sections : {}, groups = (Array.isArray(d.groups) ? d.groups : []).filter((g) => isObj(g) && ID.test(String(g.id)) && str(g.title));
  const rows = Object.entries(all).filter(([id, s]) => ID.test(id) && isObj(s) && str(s.title)).map(([id, s]) => {
    const href = HREF.test(str(s.href, 80)) ? str(s.href, 80) : '';
    return { id, group: str(s.group, 20), title: str(s.title, 40), line: str(s.line, 90), href, live: s.live === true && !!href, summary: s.summary_file === true && /\/$/.test(href) };
  });
  const out = groups.map((g) => ({ id: g.id, title: str(g.title, 40), rows: rows.filter((r) => r.group === g.id) }));
  const rest = rows.filter((r) => !groups.some((g) => g.id === r.group));
  if (rest.length) out.push({ id: 'more', title: 'More', rows: rest });
  return out.filter((g) => g.rows.length);
}
export const findSection = (groups, id) => { for (const g of groups) for (const r of g.rows) if (r.id === id) return r; return null; };
export function normSummary(s) { return isObj(s) && str(s.label) ? { n: num(s.n) || 0, label: str(s.label, 60), next: str(s.next, 140), t: num(s.t) || 0 } : null; }

// ------------------------------------------------------------------------------------------------ what he keeps on this phone
function cleanDeal(d) {
  if (!isObj(d) || !str(d.name) || !OWN_STAGES.includes(d.stage)) return null;
  const o = { name: str(d.name, 80), stage: d.stage, t: YMD.test(d.t) ? d.t : '', town: str(d.town, 40), trade: str(d.trade, 40), pkg: str(d.pkg, 20), setup: pos(d.setup, 1e6), monthly: pos(d.monthly, 1e5) };
  if (o.setup == null) o.setup = 0;
  if (o.monthly == null) o.monthly = 0;
  if (YMD.test(d.next)) o.next = d.next;
  if (YMD.test(d.won)) o.won = d.won;
  if (str(d.note)) o.note = str(d.note, 600);
  if (d.dep === true) o.dep = true;
  if (d.auto === true || d.auto === 'lead') o.auto = d.auto;
  if (pos(d.tries, 99)) o.tries = pos(d.tries, 99);
  return o;
}
export function normDeals(raw) {
  const out = { v: 1, deals: {} }, src = isObj(raw) && isObj(raw.deals) ? raw.deals : {};
  for (const [id, d] of Object.entries(src).slice(0, 2000)) { const c = ID.test(id) && cleanDeal(d); if (c) out.deals[id] = c; }
  return out;
}
export function setDeal(state, id, patch, today) {
  const s = normDeals(state), old = s.deals[id] || {}, next = { ...old, ...patch };
  delete next.auto;                                              // he touched it: from now on it is his
  if (patch.stage && patch.stage !== old.stage) { next.t = today; if (patch.stage === 'won') next.won = today; else delete next.won; }
  if (!next.t) next.t = today;
  const c = cleanDeal(next);
  if (c && ID.test(id)) s.deals[id] = c;
  return s;
}
export function dropDeal(state, id) { const s = normDeals(state); delete s.deals[id]; return s; }
export function parseCopy(text) {
  let d; try { d = JSON.parse(text); } catch (_) { return { ok: false, error: 'That file is not a saved copy. Nothing was changed.' }; }
  if (!isObj(d) || d.kind !== 'agency-hq') return { ok: false, error: 'That file is not a saved copy. Nothing was changed.' };
  const state = normDeals(d), n = Object.keys(state.deals).length;
  return n ? { ok: true, state, n } : { ok: false, error: 'That copy is empty. Nothing was changed.' };
}
export const copyOf = (state, today) => JSON.stringify({ kind: 'agency-hq', saved: today, ...normDeals(state) }, null, 1);

/** A yes on the Agency tab is copied here at once, so the shop stays when the nightly list moves on. Until he touches it, it follows the tab. */
export function follow(state, bot, decisions, calls, data, today) {
  const s = normDeals(state), D = isObj(decisions) ? decisions : {}, K = isObj(calls) ? calls : {};
  const at = (id) => (K[id] === 'yes' ? 'talk' : K[id] === 'no' ? 'lost' : 'call');
  for (const [id, d] of Object.entries(s.deals)) {
    if (d.auto !== true) continue;
    if (!isObj(D[id]) || D[id].s !== 'approve') delete s.deals[id];
    else if (at(id) !== d.stage) s.deals[id] = { ...d, stage: at(id), t: today };
  }
  for (const q of (bot ? bot.queue : [])) {
    if (s.deals[q.id] || !isObj(D[q.id]) || D[q.id].s !== 'approve') continue;
    const p = pkg(data, q.pkg);
    s.deals[q.id] = cleanDeal({ name: q.name, town: q.town, trade: q.trade, pkg: p ? p.id : '', setup: p ? p.setup : 0, monthly: p ? p.monthly : 0, stage: at(q.id), t: today, auto: true });
  }
  return s;
}

/** Interested or Won, marked on the Leads, Top 100 or Emails page ({id: {s, t}}), comes in too. The shop's name is in the published top 100. */
export const MARKED = { interested: 'talk', won: 'won' };
export function wantsNames(marks, state) { return Object.entries(isObj(marks) ? marks : {}).some(([id, m]) => isObj(m) && MARKED[m.s] && !normDeals(state).deals[id]); }
export function followLeads(state, marks, leads, data, today) {
  const s = normDeals(state), M = isObj(marks) ? marks : {};
  for (const [id, d] of Object.entries(s.deals)) {
    if (d.auto !== 'lead') continue;
    const to = isObj(M[id]) ? MARKED[M[id].s] : '';
    if (!to) delete s.deals[id]; else if (to !== d.stage) { s.deals[id] = { ...d, stage: to, t: today }; if (to === 'won') s.deals[id].won = today; else delete s.deals[id].won; }
  }
  for (const L of (isObj(leads) && Array.isArray(leads.leads) ? leads.leads : [])) {
    if (!isObj(L) || !ID.test(String(L.id)) || s.deals[L.id] || !isObj(M[L.id]) || !MARKED[M[L.id].s]) continue;
    const k = isObj(L.pkg) ? L.pkg : {}, to = MARKED[M[L.id].s], c = cleanDeal({ name: L.name, town: L.town, trade: L.trade, pkg: '', setup: k.setup, monthly: k.monthly, stage: to, t: today, auto: 'lead', ...(to === 'won' ? { won: today } : {}) });
    if (c) s.deals[L.id] = c;
  }
  return s;
}

// ------------------------------------------------------------------------------------------------ the pipeline
const year = (d) => d.setup + 12 * d.monthly;
/** The closing room's deals and the client desk's clients, as plain rows. A sample never counts. */
export function normDesk(raw, book) {
  const out = [], P = isObj(book) && Array.isArray(book.packages) ? book.packages : [];
  for (const p of (isObj(raw) && Array.isArray(raw.list) ? raw.list : [])) {
    if (!isObj(p) || !isObj(p.intake) || p.sample || p.intake.sample || !str(p.intake.name) || !ID.test(String(p.id))) continue;
    const k = P.find((x) => x.id === p.pkg) || P[0], up = p.pay === 'no_upfront' && isObj(book.no_upfront), done = isObj(p.done) ? p.done : {}; if (!k) continue;
    out.push({ id: 'desk-' + p.id, desk: String(p.id), name: str(p.intake.name, 80), town: str(p.intake.town, 40), trade: str(p.intake.trade, 40), pkg: k.id, setup: up ? 0 : k.setup, monthly: up ? book.no_upfront.monthly : k.monthly, stage: 'won',
      t: YMD.test(p.made) ? p.made : '', won: YMD.test(p.made) ? p.made : '', dep: YMD.test(done.deposit), paying: YMD.test(done.live) || (up && YMD.test(done.deposit)), from: 'desk' });
  }
  return out;
}
export function normClose(raw, data) {
  const out = [];
  for (const d of (isObj(raw) && Array.isArray(raw.deals) ? raw.deals : [])) {
    if (!isObj(d) || !isObj(d.data) || d.data.sample || !str(d.data.name) || !ID.test(String(d.id)) || d.status === 'yes') continue;
    const p = pkg(data, str(d.data.package, 20)); if (!p) continue;
    out.push({ id: 'close-' + d.id, name: str(d.data.name, 80), town: str(d.data.town, 40), trade: str(d.data.trade, 40), pkg: p.id, setup: p.setup, monthly: p.monthly, stage: d.status === 'no' ? 'lost' : YMD.test(d.sent) ? 'prop' : 'talk', t: YMD.test(d.sent) ? d.sent : '', from: 'close' });
  }
  return out;
}
/** the same business on two pages: the same name (dots, spaces and capitals do not matter), and no other town */
const flat = (s) => str(s, 80).toLowerCase().replace(/[^\p{L}\p{N}]+/gu, '');
export function sameShop(a, b) { const x = flat(a.town), y = flat(b.town); return !!flat(a.name) && flat(a.name) === flat(b.name) && (!x || !y || x.startsWith(y) || y.startsWith(x)); }
/** One business, one row, its dollars once. Who knows best comes first: the client desk, a client typed here, Offers, then the closing room or his own entry
    (whichever is further along), then the nightly list. Every page that knows clients joins here and nowhere else. */
export function pipeline({ bot, decisions, deals, offers, data, desk, close }) {
  const D = isObj(decisions) ? decisions : {}, S = normDeals(deals).deals, by = Object.fromEntries(STAGES.map((s) => [s.id, []])), all = [];
  const add = (d) => { if (all.some((x) => sameShop(x, d))) return; all.push(d); by[d.stage].push(d); };
  const rank = { lost: 0, call: 1, talk: 2, prop: 3, won: 4 }, own = Object.entries(S).map(([id, d]) => ({ id, ...d })).sort((a, b) => rank[b.stage] - rank[a.stage]);
  (desk || []).forEach(add);
  own.filter((d) => d.stage === 'won').forEach(add);
  (isObj(offers) && Array.isArray(offers.clients) ? offers.clients : []).forEach((c, i) => {
    if (isObj(c) && c.active !== false && str(c.name)) add({ id: 'offers-' + i, name: str(c.name, 80), town: '', trade: '', pkg: '', setup: 0, monthly: pos(c.monthly, 1e5) || 0, stage: 'won', t: YMD.test(c.start) ? c.start : '', dep: true, from: 'offers' });
  });
  for (const c of close || []) {
    const o = own.find((d) => sameShop(d, c));
    if (o && c.stage !== 'lost' && rank[o.stage] >= rank[c.stage]) continue;                       // his own entry is as far: it stays
    add(o ? { ...c, setup: o.setup, monthly: o.monthly, pkg: o.pkg || c.pkg, next: o.next, note: o.note } : c);
  }
  own.forEach((d) => { if (d.stage !== 'won') add(d); });
  for (const q of (bot ? bot.queue : [])) {
    if (S[q.id] || (isObj(D[q.id]) && (D[q.id].s === 'approve' || D[q.id].s === 'skip'))) continue;
    const p = pkg(data, q.pkg);
    add({ ...q, stage: 'decide', setup: p ? p.setup : 0, monthly: p ? p.monthly : 0 });
  }
  const due = (a, b) => (a.next || '9999') < (b.next || '9999') ? -1 : (a.next || '9999') > (b.next || '9999') ? 1 : year(b) - year(a);
  for (const k of ['call', 'talk', 'prop']) by[k].sort(due);
  const rows = STAGES.map((s) => ({ ...s, items: by[s.id].map((d) => ({ ...d, year: year(d) })), n: by[s.id].length, usd: by[s.id].reduce((a, d) => a + year(d), 0) }));
  return { rows, by: Object.fromEntries(rows.map((r) => [r.id, r])) };
}
export function money(pipe, today) {
  const won = pipe.by.won.items, month = today.slice(0, 7), mrr = won.reduce((a, d) => a + d.monthly, 0);
  const setup = won.filter((d) => (d.won || '').slice(0, 7) === month).reduce((a, d) => a + d.setup, 0);
  const warm = pipe.by.talk.n + pipe.by.prop.n;
  const later = won.filter((d) => d.from === 'desk' && !d.paying).reduce((a, d) => a + d.monthly, 0);   // signed, not live yet: the client desk counts it from launch day
  return { mrr, ...(later ? { later } : {}), setup, clients: won.length, warm, open: pipe.by.call.usd + pipe.by.talk.usd + pipe.by.prop.usd };
}

// ------------------------------------------------------------------------------------------------ what he did (one line per call / proposal / client)
const WHAT = ['call', 'talk', 'prop', 'won'];
export function normLog(raw) { return (Array.isArray(raw) ? raw : []).filter((e) => isObj(e) && WHAT.includes(e.k) && YMD.test(e.d) && ID.test(String(e.id))).map((e) => ({ d: e.d, k: e.k, id: e.id })).slice(-3000); }
/** what moving a shop from one stage to the next means: leaving 'to call' (or trying again) = one call made */
export function logFor(id, from, to, tried, today) {
  const out = []; if (tried || (from === 'call' && to && to !== 'call')) out.push({ d: today, k: 'call', id });
  if (to !== from && (to === 'talk' || to === 'prop' || to === 'won')) out.push({ d: today, k: to, id });
  return out;
}
export function weekStart(ymd) { return addDays(ymd, -((new Date(ymd + 'T12:00:00Z').getUTCDay() + 6) % 7)); }
/** this week's counts, and his own calls-per-client once there are enough calls to mean something (30 calls and one client) */
export function score(log, today) {
  const L = normLog(log), from = weekStart(today), wk = Object.fromEntries(WHAT.map((k) => [k, L.filter((e) => e.k === k && e.d >= from && e.d <= today).length]));
  const calls = L.filter((e) => e.k === 'call').length, won = new Set(L.filter((e) => e.k === 'won').map((e) => e.id)).size;
  return { week: wk, calls, won, own: calls >= 30 && won ? Math.round(calls / won) : 0 };
}

// ------------------------------------------------------------------------------------------------ the road to $5,000
export function toGo(goal, mrr, p) { return p && p.monthly ? Math.max(0, Math.ceil((goal - mrr) / p.monthly)) : 0; }
/** month by month: monthly plans (a share cancels each month) + the setup fees of that month's new clients. Same maths as agency/money.py */
export function road({ mrr, perMonth, p, churn, goal, months }) {
  const keep = 1 - churn, rows = [];
  let plans = mrr, total = 0, alone = 0;
  for (let m = 1; m <= 60; m++) {
    plans = m === 1 ? mrr * keep + perMonth * p.monthly : plans * keep + perMonth * p.monthly;
    const all = plans + perMonth * p.setup;
    if (m <= (months || 12)) rows.push({ m, plans: Math.round(plans), setup: Math.round(perMonth * p.setup), all: Math.round(all) });
    if (!total && all >= goal) total = m;
    if (!alone && plans >= goal) alone = m;
  }
  return { rows, total, alone };
}

// ------------------------------------------------------------------------------------------------ today's 3 moves
/** weekday 9 to 5 on his clock is when a shop picks up */
export function canCall(dow, hour) { return dow >= 1 && dow <= 5 && hour < 17; }
const nextCallDay = (dow, hour) => (dow === 5 && hour >= 17) || dow === 6 || dow === 0 ? 'Monday' : 'tomorrow';

/** opens the closing room on this very business (after the #: it never leaves the phone) */
export const closeTail = (d) => (d.from === 'close' ? '#open=' + encodeURIComponent(d.id.slice(6)) : '#from=' + encodeURIComponent(JSON.stringify({ name: d.name, city: d.town || '', trade: String(d.trade || '').replace(/_/g, ' '), package: d.pkg || '' })));
export function moves({ pipe, bot, data, sections, offersSummary, today, dow, hour }) {
  const out = [], add = (score, kind, m) => out.push({ score, kind, mins: 10, ...m }), B = pipe.by, open = canCall(dow, hour);
  const link = (id) => { const s = findSection(sections, id); return s && s.live ? s.href : ''; };
  const worth = (d) => (d.year ? `Worth ${usd(d.year)} in the first year if they say yes.` : 'You have no price on it yet.');
  for (const k of ['prop', 'talk', 'call']) for (const d of B[k].items) {
    if (!d.next || d.next > today) continue;
    const late = daysBetween(d.next, today);
    add(100 - (open ? 0 : k === 'prop' ? 5 : 45), 'due-' + d.id, { id: 'due-' + d.id, text: (k === 'prop' ? 'Follow up with ' : 'Call back ') + d.name, why: (late ? `You planned it ${plural(late, 'day')} ago. ` : 'You planned it for today. ') + worth(d), go: 'Open it', deal: d.id });
  }
  for (const d of B.won.items) if (!d.dep && d.setup) add(96, 'dep', { id: 'dep-' + d.id, text: `Collect the deposit from ${d.name}`, why: `${usd(d.setup * data.deposit_pct / 100)}, ${data.deposit_pct}% of the setup fee, before any work starts.`, go: 'Open it', deal: d.id });
  if (offersSummary && offersSummary.next && /^Chase|open invoices/.test(offersSummary.next)) add(94, 'invoice', { id: 'invoice', text: offersSummary.next, why: 'From your Offers page.', go: 'Open Offers', href: link('offers') });
  for (const d of B.prop.items) if (!d.next && d.t && daysBetween(d.t, today) >= 2) add(86, 'prop', { id: 'prop-' + d.id, text: `Follow up with ${d.name}`, why: `Your price has been with them ${plural(daysBetween(d.t, today), 'day')}. ` + worth(d), go: 'Open it', deal: d.id });
  for (const d of B.talk.items) if (!d.next) add(82, 'talk', { id: 'talk-' + d.id, text: `Send ${d.name} a proposal`, why: worth(d), mins: 15, go: link('close') ? 'Write the proposal' : 'Open it', href: link('close') ? link('close') + closeTail(d) : '', deal: d.id });
  B.call.items.filter((d) => !d.next).slice(0, 2).forEach((d, i) => add((open ? 78 : 38) - i, 'call' + i, { id: 'call-' + d.id, text: `Call ${d.name}`, why: open ? worth(d) : `Shops pick up on weekdays: call ${nextCallDay(dow, hour)}. ` + worth(d), mins: 5, go: 'Open it', deal: d.id }));
  if (B.decide.n) {
    const n = Math.min(5, B.decide.n), one = B.decide.items[0];
    add(open ? 70 : 80, 'decide', { id: 'decide', text: `Say yes or no to ${plural(n, 'shop')}`, why: `${plural(B.decide.n, 'shop')} waiting. A yes puts ${one.name} on your call list, worth ${usd(one.setup + 12 * one.monthly)} in the first year if they sign.`, mins: n, go: 'Start deciding', href: '../renaissance/agency.html' });
  }
  const ready = [...B.call.items, ...B.decide.items].find((d) => data.sites[d.id]);
  if (ready) add(56, 'preview', { id: 'preview-' + ready.id, text: `Look at the site made for ${ready.name}`, why: 'It is already built. Showing them their own site is the easiest way in.', mins: 3, go: 'See the site', href: data.sites[ready.id] });
  if (!B.talk.n && !B.prop.n && !B.won.n && link('call')) add(open ? 54 : 58, 'script', { id: 'script', text: 'Read the call script out loud, twice', why: `So the first real call is not the first time you say it.${open ? '' : ' The next good time to call is ' + nextCallDay(dow, hour) + '.'}`, go: 'Open the script', href: link('call') });
  if (bot && !bot.ready) add(44, 'sender', { id: 'sender', text: 'Put your name and address on the emails', why: 'The law asks for both on every sales email. On the PC, in agency/config.json. Calls work without it.', mins: 5 });
  const week = { 1: ['leads', 'Find 10 new shops', 'Good reviews and no website, or a slow one.', 20, 'Open Leads'], 2: ['audit', 'Check 3 shops\u2019 websites', 'What is broken is your reason to call.', 20, 'Open Website check'],
    3: ['demos', 'Show one demo site to someone', 'Say what it is out loud, on your own phone.', 10, 'Open the demos'], 4: ['outreach', 'Prepare 5 emails', 'Copy each one, read it, send it yourself.', 20, 'Open the drafts'],
    5: ['offers', 'Make one practice proposal', 'So the real one takes 2 minutes.', 15, 'Open Offers'], 6: ['melt', 'Try the before and after on one shop', 'Type their name and drag. This is what you show.', 5, 'Open it'], 0: ['leads', 'Pick the 5 shops for this week', 'Ten minutes now, five calls on Monday.', 10, 'Open Leads'] };
  for (const i of [dow, (dow + 1) % 7, (dow + 3) % 7]) { const w = week[i]; if (link(w[0])) add(i === dow ? 30 : 20, 'week' + i, { id: 'week-' + i, text: w[1], why: w[2], mins: w[3], go: w[4], href: link(w[0]) }); }
  const seen = new Set();
  return out.sort((a, b) => b.score - a.score).filter((m) => !seen.has(m.kind) && seen.add(m.kind));
}

// ------------------------------------------------------------------------------------------------ the team
export function team({ bot, data, sections, sums, pipe }) {
  const s = (id) => findSection(sections, id), row = (id, title, line, state, sec, ask) => { const x = sec && s(sec); return { id, title, line, state, href: x && x.live ? x.href : '', at: '', ask }; };
  const best = [...pipe.by.talk.items, ...pipe.by.call.items, ...pipe.by.decide.items][0], shop = best ? best.name + (best.town ? ' in ' + best.town : '') : 'a shop near Frederick', out = [];
  const ran = bot ? 'ran' : 'off';
  const f = row('finder', 'Finder', bot ? `${bot.reach.toLocaleString('en-US')} shops it can reach near ${bot.area.replace(/ area$/, '')}` : 'Its last file did not load', ran, 'leads', 'Agency: run the lead finder for a new town and show me the 10 best shops.');
  const c = row('checker', 'Website checker', bot ? (bot.tried ? `Tried ${plural(bot.tried, 'website')}: ${bot.up} opened, ${bot.down} did not` : 'Nothing to check on its last run') : 'Its last file did not load', ran, 'audit', `Agency: check the website of ${shop} and tell me the 3 things that cost them customers.`);
  const w = row('writer', 'Writer', pipe.by.decide.n ? `${plural(pipe.by.decide.n, 'first message')} ready for your yes or no` : bot ? 'No first message is waiting' : 'Its last file did not load', pipe.by.decide.n ? 'waits' : ran, 'outreach', `Agency: write a short first email to ${shop}. I send it myself.`);
  if (bot) f.at = c.at = w.at = bot.made;
  out.push(f, c, w);
  out.push(row('builder', 'Site builder', data.site_count ? `${plural(data.site_count, 'preview site')} built for shops around you` : 'Builds a site from a brief', 'ready', 'factory', `Agency: build a preview site for ${shop}.`));
  out.push(row('seller', 'Proposal maker', sums.offers ? sums.offers.label : 'A proposal from your price list', 'ready', 'offers', `Agency: make a proposal for ${shop}, from the price book.`));
  for (const [id, title, line, ask] of [['seo', 'Search helper', 'Gets a client found on Google', `Agency: make the Google search plan for ${shop}.`], ['social', 'Post maker', 'A month of posts for a client', `Agency: make a month of posts for ${shop}.`],
    ['ads', 'Ad maker', 'Ad sets with a break-even', `Agency: make an ad set for ${shop}, with the break-even.`], ['reviews', 'Review helper', 'Cards and reply drafts', `Agency: make the review cards for ${shop}.`], ['ops', 'Delivery manager', 'Turns one client form into every file', 'Agency: make every file for my newest client from the intake form.']]) {
    const x = s(id); out.push(row(id, title, x && sums[id] ? sums[id].label : line, x && x.live ? 'ready' : 'soon', id, ask));
  }
  return out;
}
export const STATE_WORD = { ran: 'Worked', waits: 'Waits for you', ready: 'Ready', soon: 'Not ready yet', off: 'No news' };

export function agoWord(iso, nowMs) {
  const t = Date.parse(iso); if (!Number.isFinite(t)) return '';
  const h = (nowMs - t) / 36e5;
  return h < 1 ? 'just now' : h < 36 ? Math.round(h) + ' h ago' : Math.round(h / 24) + ' days ago';
}
export function isoWeek(d) {   // 'YYYY-Www' of a Date, local time
  const t = new Date(d.getFullYear(), d.getMonth(), d.getDate()), day = (t.getDay() + 6) % 7;
  t.setDate(t.getDate() - day + 3); const y = t.getFullYear(), first = new Date(y, 0, 4);
  const w = 1 + Math.round(((t - first) / 864e5 - 3 + ((first.getDay() + 6) % 7)) / 7);
  return y + '-W' + (w < 10 ? '0' : '') + w;
}
