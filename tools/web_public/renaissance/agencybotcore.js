// AGENCY BOT page model (ES module: no DOM, no network, no storage). The Agency tab (renaissance/agency.html) reads agency_bot.json,
// the PUBLIC file the nightly bot writes (agency/bot.py: counts, $ totals, offers, next steps, top leads by business name only), and
// keeps the owner's Approve / Skip taps in this browser only ('agency.bot.v1'). Pure, so tests/test_agency_dashboard.py runs it in node.
// Nothing here sends a message, places a call or spends money; nothing here invents a number: a missing field shows as missing.

export const STORE_KEY = 'agency.bot.v1';
export const STALE_HOURS = 36;
export const STAGE_ORDER = ['new', 'drafted', 'approved', 'sent', 'replied', 'call', 'won', 'lost', 'skipped', 'dnc'];
export const MAIN_STAGES = ['new', 'drafted', 'approved', 'sent', 'replied', 'call', 'won', 'lost'];
const STAGE_WORDS = { new: 'New', drafted: 'Draft ready', approved: 'Approved', sent: 'Sent', replied: 'Replied', call: 'Call booked',
  won: 'Won', lost: 'Lost', skipped: 'Skipped', dnc: 'Do not contact', pool: 'Not in the pipeline yet' };
const SITE_WORDS = { none: 'No website', down: 'Site down', weak: 'Weak site', dated: 'Dated site', ok: 'Site works', unknown: 'Not checked yet' };
const SITE_TONE = { none: 'blue', down: 'red', weak: 'orange', dated: 'orange', ok: 'gray', unknown: 'gray' };
const CHANNEL_WORDS = { email: 'Email', call: 'Call', none: 'No contact' };
const ID = /^[A-Za-z0-9._:-]{1,80}$/;
const isObj = (x) => !!x && typeof x === 'object' && !Array.isArray(x);

export function str(v, n = 200) {
  if (typeof v === 'number' && Number.isFinite(v)) v = String(v);
  return typeof v === 'string' ? v.replace(/[\u0000-\u001f\u007f]/g, ' ').replace(/\s+/g, ' ').trim().slice(0, n) : '';
}
export function num(v) {
  const x = typeof v === 'string' && v.trim() !== '' ? Number(v.replace(/[$,\s]/g, '')) : v;
  return typeof x === 'number' && Number.isFinite(x) ? x : null;
}
export function count(v) { const x = num(v); return x == null || x < 0 ? 0 : Math.round(x); }
export function money(v) {
  const x = num(v);
  if (x == null) return '\u2014';
  const a = Math.abs(Math.round(x));
  return (x < 0 && a !== 0 ? '-' : '') + '$' + a.toLocaleString('en-US');
}
export function plural(n, one, many) { return count(n).toLocaleString('en-US') + ' ' + (count(n) === 1 ? one : (many || one + 's')); }
export function stageWord(id) { return STAGE_WORDS[id] || 'Unknown'; }
export function siteWord(id) { return SITE_WORDS[id] || 'Not checked yet'; }
export function siteTone(id) { return SITE_TONE[id] || 'gray'; }
export function channelWord(id) { return CHANNEL_WORDS[id] || 'No contact'; }

// only an https address from the data becomes a link; anything else is shown as plain text (or not at all)
export function httpsUrl(u) {
  const s = str(u, 300);
  return /^https:\/\/[A-Za-z0-9.-]+\.[A-Za-z]{2,}(?::\d{1,5})?(?:\/[^\s"'<>`]*)?$/.test(s) ? s : '';
}
export function domainOf(u) {
  const s = str(u, 300).toLowerCase().replace(/^[a-z]+:\/\//, '').split(/[/?#:]/)[0].replace(/^www\./, '');
  return /^[a-z0-9-]+(\.[a-z0-9-]+)+$/.test(s) ? s : '';
}

export function ageHours(iso, now = new Date()) {
  const t = Date.parse(str(iso, 40));
  return Number.isFinite(t) ? Math.max(0, (now.getTime() - t) / 3.6e6) : null;
}
export function whenText(iso) {
  const t = Date.parse(str(iso, 40));
  if (!Number.isFinite(t)) return 'unknown time';
  const d = new Date(t);
  return d.toLocaleString('en-US', { month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit' });
}
export function ageText(h) {
  if (h == null) return 'time unknown';
  if (h < 1) return 'less than an hour ago';
  if (h < 48) return Math.round(h) + (Math.round(h) === 1 ? ' hour ago' : ' hours ago');
  return Math.round(h / 24) + ' days ago';
}

function cleanItem(x, top) {
  if (!isObj(x)) return null;
  const id = str(x.id, 80), name = str(x.name, 100);
  if (!ID.test(id) || !name) return null;
  const site = Object.hasOwn(SITE_WORDS, x.site) ? x.site : 'unknown';
  const stage = Object.hasOwn(STAGE_WORDS, x.stage) ? x.stage : 'pool';
  const channel = Object.hasOwn(CHANNEL_WORDS, x.channel) ? x.channel : 'none';
  const it = { id, name, town: str(x.town, 40), trade: str(x.trade, 40), site, siteWord: siteWord(site), siteTone: siteTone(site),
    score: count(x.score), stage, stageWord: stageWord(stage), channel, channelWord: channelWord(channel), package: str(x.package, 40),
    next: str(x.next, 220) };
  it.why = (Array.isArray(x.why) ? x.why : []).map((w) => str(w, 160)).filter(Boolean).slice(0, top ? 4 : 3);
  it.domain = domainOf(x.website);
  it.href = httpsUrl(x.website);
  if (top) {
    it.setup = num(x.setup);
    it.monthly = num(x.monthly);
  } else {
    it.made = /^\d{4}-\d{2}-\d{2}$/.test(str(x.made, 10)) ? str(x.made, 10) : '';
    it.ready = x.ready === true;
  }
  return it;
}

export function buildModel(doc, now = new Date()) {
  if (!isObj(doc) || doc.kind !== 'agency-bot' || !Array.isArray(doc.pipeline?.stages)) {
    return { ok: false, status: 'empty', why: 'The agency bot has not published data yet.' };
  }
  const pipe = isObj(doc.pipeline) ? doc.pipeline : {};
  const byId = {};
  for (const s of pipe.stages) {
    if (isObj(s) && STAGE_ORDER.includes(s.id) && !byId[s.id]) byId[s.id] = { id: s.id, label: stageWord(s.id), n: count(s.n), usd: count(s.usd) };
  }
  const stages = STAGE_ORDER.map((id) => byId[id] || { id, label: stageWord(id), n: 0, usd: 0 });
  const main = stages.filter((s) => MAIN_STAGES.includes(s.id));
  const maxN = Math.max(1, ...main.map((s) => s.n));
  for (const s of main) s.pct = s.n ? Math.max(4, Math.round((s.n / maxN) * 100)) : 0;
  const ias = isObj(pipe.if_all_sign) ? pipe.if_all_sign : {};
  const m = isObj(doc.money) ? doc.money : {};
  const seen = new Set();
  const uniq = (it) => it && !seen.has(it.id) && seen.add(it.id);
  const top = (Array.isArray(doc.top) ? doc.top : []).map((x) => cleanItem(x, true)).filter(uniq).slice(0, 25);
  seen.clear();
  const queue = (Array.isArray(doc.queue) ? doc.queue : []).map((x) => cleanItem(x, false)).filter(uniq).slice(0, 60);
  const offers = (Array.isArray(doc.offers) ? doc.offers : []).filter(isObj).map((o) => ({
    id: str(o.id, 30), name: str(o.name, 50), setup: num(o.setup), monthly: num(o.monthly), minMonths: count(o.min_months),
    from: o.from === true, pitch: str(o.pitch, 260), bestFor: str(o.best_for, 120) })).filter((o) => o.name && o.setup != null).slice(0, 6);
  const steps = (Array.isArray(doc.first_dollar) ? doc.first_dollar : []).filter(isObj).map((s) => ({
    id: str(s.id, 30), text: str(s.text, 240), who: s.who === 'bot' ? 'Bot' : 'You', done: s.done === true, now: s.now === true }))
    .filter((s) => s.text).slice(0, 10);
  if (!steps.some((s) => s.now)) { const f = steps.find((s) => !s.done); if (f) f.now = true; }
  const pool = isObj(doc.pool) ? doc.pool : {};
  const site = isObj(pool.site) ? pool.site : {};
  const excluded = isObj(pool.excluded) ? Object.entries(pool.excluded).map(([k, v]) => ({ why: str(k, 60), n: count(v) })).filter((e) => e.why && e.n) : [];
  const ct = isObj(pool.checked_tonight) ? pool.checked_tonight : {};
  const sources = (Array.isArray(doc.sources) ? doc.sources : []).filter(isObj).map((s) => ({
    label: str(s.label, 120), rows: count(s.rows), asOf: str(s.as_of, 20), note: str(s.skipped || s.note, 160) })).filter((s) => s.label).slice(0, 8);
  const h = ageHours(doc.made, now);
  const made = str(doc.made, 40);
  return {
    ok: true, status: h != null && h > STALE_HOURS ? 'stale' : 'ok', made, madeText: whenText(made), ageH: h, ageText: ageText(h),
    day: str(doc.day, 10), area: { label: str(doc.area?.label, 80) || 'Your area', about: str(doc.area?.about, 240) },
    money: { collected: num(m.collected), mrr: num(m.mrr), clients: count(m.clients), thisMonth: num(m.this_month), source: str(m.source, 120) },
    goal: num(doc.goal_month),
    pipeline: { open: count(pipe.open), waiting: count(pipe.waiting), setup: num(ias.setup), monthly: num(ias.monthly), firstYear: num(ias.first_year),
      forecast: num(pipe.forecast_first_year), note: str(pipe.forecast_note, 240) },
    stages, main, skipped: byId.skipped ? byId.skipped.n : 0, dnc: byId.dnc ? byId.dnc.n : 0,
    top, queue, offers, steps, stepsDone: steps.filter((s) => s.done).length,
    pool: { found: count(pool.found), businesses: count(pool.businesses), duplicates: count(pool.duplicates), eligible: count(pool.eligible), excluded,
      site: ['none', 'down', 'weak', 'dated', 'ok', 'unknown'].map((k) => ({ id: k, label: siteWord(k), n: count(site[k]) })),
      checked: { tried: count(ct.tried), up: count(ct.up), down: count(ct.down), unclear: count(ct.unclear) } },
    sources, senderReady: doc.sender_ready === true, never: str(doc.never, 240), privateSheet: str(doc.private_sheet, 160), credit: str(doc.credit, 200),
  };
}

// ---- the owner's local decisions (this browser only; `python -m agency.bot import <file>` applies an export on the PC)
export function parseStore(raw) {
  let d = raw;
  if (typeof raw === 'string') { try { d = JSON.parse(raw); } catch (_) { d = null; } }
  const out = { v: 1, decisions: {} };
  if (isObj(d) && isObj(d.decisions)) {
    for (const [id, v] of Object.entries(d.decisions)) {
      if (ID.test(id) && isObj(v) && (v.s === 'approve' || v.s === 'skip')) out.decisions[id] = { s: v.s, t: str(v.t, 40) };
    }
  }
  return out;
}
export function decide(store, id, s, t) {
  const st = parseStore(store);
  if (!ID.test(String(id)) || (s !== 'approve' && s !== 'skip')) return st;
  st.decisions[id] = { s, t: str(t, 40) || new Date().toISOString() };
  return st;
}
export function undo(store, id) {
  const st = parseStore(store);
  delete st.decisions[id];
  return st;
}
export function decisionCounts(store, queue) {
  const st = parseStore(store), ids = new Set((queue || []).map((q) => q.id));
  let approve = 0, skip = 0;
  for (const [id, v] of Object.entries(st.decisions)) { if (!ids.has(id)) continue; if (v.s === 'approve') approve++; else skip++; }
  return { approve, skip, open: Math.max(0, ids.size - approve - skip) };
}
export function exportDoc(store, now = new Date()) {
  const st = parseStore(store);
  return { kind: 'agency-bot-decisions', v: 1, made: now.toISOString(), decisions: st.decisions };
}
export function exportName(day, now = new Date()) {
  const d = /^\d{4}-\d{2}-\d{2}$/.test(String(day || '')) ? day : now.toISOString().slice(0, 10);
  return 'agency-decisions-' + d + '.json';
}
