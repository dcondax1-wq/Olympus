// OMEGA HOME, the Immersive view of Home (night-omega-home 2026-12-08; owner's directive §37: "are my systems working, what's the market doing,
// what's my real money, what needs me, what did Olympus find, where next" at a glance, on his HQ painting). Loaded by gate/index.html only in
// Immersive; Terminal = today's home, unchanged. ES module on the Omega kit. GET only: nothing here writes, trades or changes a bot.
// Every number comes from a published file; a missing one says "waiting for data", an old one says its age:
//   status    the bots (world/worlddata.js model: home.json + the PC's 15-min post), CME Globex hours (New York time, DST-correct), the PC report age
//   money     money/truth.json: Paid to you / Spent / Net realized / Open (sim, not money), never added; drafts = "+$X waiting for your OK"
//   places    one live line each: today $ (real accounts), the next payout (gate/home3.js model), bot thoughts / the brief's bias, research
//             on file, Kalshi K8 health (kalshi/k8.json), the brief (nq/brief.json), the backlog (omega/data/backlog.json), site freshness (olympus/sla.json)
//   market    NQ last = the PC's own price (its post, never the cloud's copy) + age; LIT / ATLAS edge lights (edge.json, a backtest: labelled)
//   briefing  max 4: what needs you (business/decisions.json), the health watch (nq/updates.json), the next econ event (nq/econ_calendar.json),
//             the newest research (research/hub.json, else clio/hub.json)
// Never shown: the hidden paper bot, the Rapid EOD 50K #3 slot (not bought), account ids, names, e-mails. window.OMEGA_HOME (tests).
import { boot, topbar, fmt, fresh, getJSON, esc, sheet, tsec, ROOT, setMode } from '../omega/kit.js?v=1';
import { model as worldModel, load as worldLoad } from '../world/worlddata.js?v=2';

const d = document, $ = (id) => d.getElementById(id);
const HIDE = /blitz|rapid\s*eod\s*50\s*k|rapid3|slot:empty/i;          // never on screen (see the header)
const isObj = (x) => !!x && typeof x === 'object' && !Array.isArray(x);
const num = (v) => { const x = typeof v === 'string' ? parseFloat(v.replace(/[$,\s]/g, '')) : v; return typeof x === 'number' && Number.isFinite(x) ? x : null; };
const WAIT = 'waiting for data';
/** $ with cents only when the amount has cents (the money file's own rule): 300.4 -> $300.40, 3896 -> $3,896 */
export function cents(v) { const x = num(v); if (x == null) return '—'; const a = Math.abs(x), w = Math.round(a * 100) % 100 === 0;
  return (x < 0 ? '−' : '') + '$' + a.toLocaleString('en-US', { minimumFractionDigits: w ? 0 : 2, maximumFractionDigits: w ? 0 : 2 }); }
const TZ = 'America/New_York';

/* ------------------------------------------------------------------------------------------------ pure parts (tests call them) */

/** New York wall clock of a Date: { wd: 'Mon', m: minutes past midnight, ymd: '2026-12-08' } */
export function nyParts(at) {
  const p = {};
  new Intl.DateTimeFormat('en-US', { timeZone: TZ, hourCycle: 'h23', weekday: 'short', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit' })
    .formatToParts(at).forEach((x) => { p[x.type] = x.value; });
  return { wd: p.weekday, m: (parseInt(p.hour, 10) % 24) * 60 + parseInt(p.minute, 10), ymd: `${p.year}-${p.month}-${p.day}` };
}

/** CME Globex NQ hours: Sunday 18:00 to Friday 17:00 New York time, with the daily 17:00-18:00 break (holiday hours not modelled).
 *  -> { open, word, next } */
export function market(at) {
  let P;
  try { P = nyParts(at || new Date()); } catch (e) { return { open: null, word: '', next: '' }; }
  const { wd, m } = P, H17 = 17 * 60, H18 = 18 * 60;
  if (wd === 'Sat' || (wd === 'Sun' && m < H18)) return { open: false, word: 'Market closed', next: 'opens Sunday 6:00 PM ET' };
  if (wd === 'Fri' && m >= H17) return { open: false, word: 'Market closed', next: 'opens Sunday 6:00 PM ET' };
  if (m >= H17 && m < H18) return { open: false, word: 'Market closed', next: 'daily break, opens 6:00 PM ET' };
  return { open: true, word: 'Market open', next: wd === 'Fri' || (wd === 'Thu' && m >= H18) ? 'closes Friday 5:00 PM ET' : 'daily break at 5:00 PM ET' };
}

/** the four money buckets from money/truth.json (the same rules as olympus/moneytruth.js line()) */
export function moneyOf(T, nowMs) {
  const have = isObj(T) && T.kind === 'olympus-money-truth';
  const ok = (b) => isObj(b) && b.state === 'ok';
  const R = have ? T.realized : null, S = have ? T.spent : null, O = have ? T.open : null, N = have ? T.net : null;
  const paid = ok(R) ? num(R.total) : null, spent = ok(S) ? num(S.confirmed_total) : null, net = isObj(N) && N.state === 'ok' ? num(N.usd) : null, open = ok(O) ? num(O.total) : null;
  const built = have ? num(T.built) : null, limit = (have && num(T.stale_after_h)) || 36, now = (num(nowMs) || Date.now()) / 1000;
  return { have, paid, spent, net, open, draft: S ? num(S.draft_total) : null, nDraft: S && Array.isArray(S.drafts) ? S.drafts.length : 0,
    payouts: ok(R) ? num(R.n) : null, built, stale: built != null && now - built > limit * 3600,
    nAcc: ok(O) && Array.isArray(O.items) ? O.items.filter((x) => isObj(x) && !HIDE.test(String(x.name || '') + ' ' + String(x.plan || ''))).length : 0 };
}

/** the bots in a few words, from the world model's level (the full sentence = bots.word, in the status sheet) */
export function botsShort(b) {
  const B = isObj(b) ? b : {};
  const open = Array.isArray(B.open) && B.open[0];
  switch (B.level) {
    case 'trade': return { text: 'In a trade · ' + (open ? open.name + ' ' + open.side : ''), tone: 'live' };
    case 'scan': return { text: 'Bots live · scanning', tone: 'up' };
    case 'idle': return { text: 'Bots on · flat', tone: 'up' };
    case 'quiet': return { text: 'Bots flat · PC quiet', tone: 'warn' };
    case 'silent': return { text: 'PC silent', tone: 'down' };
    case 'off': return { text: 'Bots stopped', tone: 'down' };
    default: return { text: 'No PC report yet', tone: 'wait' };
  }
}

/** the real accounts the Home counts: the world model's, minus anything never shown */
export function realAccounts(M) {
  return (M && Array.isArray(M.accounts) ? M.accounts : []).filter((a) => a && !HIDE.test(String(a.name || '')));
}

/** NQ last from the PC's own post (truth.js withPcFeed lays it on board.map with src 'pc'); the cloud copy's price is never shown as NQ */
export function nqOf(home, nowS) {
  const m = isObj(home) && isObj(home.board) && isObj(home.board.map) ? home.board.map : null;
  if (!m || m.src !== 'pc' || !(num(m.price) > 0)) return null;
  const t = num(m.t), now = num(nowS) != null ? num(nowS) : Date.now() / 1000;
  return { price: num(m.price), t, age: t != null ? Math.max(0, now - t) : null };
}

/** one bot's edge from edge.json */
export function edgeOf(E, key) {
  const b = isObj(E) && isObj(E.bots) && isObj(E.bots[key]) ? E.bots[key] : null;
  if (!b) return null;
  const light = String(b.light || '').toUpperCase();
  return { name: String(b.name || key), light: /^(GREEN|AMBER|RED)$/.test(light) ? light : '', pf: num(b.pf), n: num(b.n), tpw: num(b.tpw), win: num(b.win), usd: num(b.usd_month),
    sessions: num(b.sessions), to: String(b.to || ''), basis: String(b.basis || '') };
}

const MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
const DAY = (ymd) => { const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(String(ymd || '')); return m ? MON[+m[2] - 1] + ' ' + (+m[3]) : ''; };
function wdOf(ymd) { try { return new Date(ymd + 'T12:00:00Z').toLocaleDateString('en-US', { weekday: 'short', timeZone: 'UTC' }); } catch (e) { return ''; } }
function hm12(hhmm) { const m = /^(\d{1,2}):(\d{2})$/.exec(String(hhmm || '')); if (!m) return ''; const h = +m[1]; return (h % 12 || 12) + ':' + m[2] + (h < 12 ? ' AM' : ' PM'); }

/** the next economic event (New York time) on the published calendar; null when none is ahead */
export function nextEcon(C, at) {
  const ev = isObj(C) && Array.isArray(C.events) ? C.events : [];
  let P; try { P = nyParts(at || new Date()); } catch (e) { return null; }
  const nowKey = P.ymd + ' ' + String(Math.floor(P.m / 60)).padStart(2, '0') + ':' + String(P.m % 60).padStart(2, '0');
  const ahead = ev.filter((e) => isObj(e) && /^\d{4}-\d{2}-\d{2}$/.test(String(e.date)) && e.title && (String(e.date) + ' ' + String(e.time || '23:59').padStart(5, '0')) >= nowKey)
    .sort((a, b) => (a.date + (a.time || '')).localeCompare(b.date + (b.time || '')));
  if (!ahead.length) return null;
  const e = ahead[0], high = ahead.find((x) => x.impact === 'high' && x.date === e.date);
  const pick = high || e;
  return { title: String(pick.title), date: pick.date, when: `${wdOf(pick.date)} ${DAY(pick.date)}${pick.time ? ' · ' + hm12(pick.time) + ' ET' : ''}`, impact: String(pick.impact || '') };
}

/** the newest research on file: research/hub.json items (dated), else clio/hub.json write-ups; the hidden bot's studies are skipped */
export function newestResearch(hub, clio) {
  const rows = [];
  if (isObj(hub) && Array.isArray(hub.items)) hub.items.forEach((it) => { if (isObj(it) && it.title && /^\d{4}-\d{2}-\d{2}$/.test(String(it.date || ''))) rows.push({ title: it.title, date: it.date, status: it.status, href: String(it.url || '').replace(/^\.\.\//, ''), text: it.summary }); });
  if (!rows.length && isObj(clio) && Array.isArray(clio.writeups)) clio.writeups.forEach((w) => { if (isObj(w) && w.title && /^\d{4}-\d{2}-\d{2}$/.test(String(w.date || ''))) rows.push({ title: w.title, date: w.date, status: String(w.status || '').split(' ')[0], href: w.slug ? 'clio/?read=' + encodeURIComponent(w.slug) : 'clio/', text: w.summary }); });
  const ok = rows.filter((r) => !HIDE.test(String(r.title) + ' ' + String(r.text || '')));
  ok.sort((a, b) => String(b.date).localeCompare(String(a.date)));
  const total = isObj(hub) && Array.isArray(hub.items) ? hub.items.length : isObj(clio) && isObj(clio.counts) ? Object.values(clio.counts).reduce((s, v) => s + (num(v) || 0), 0) - (num(clio.counts.writeups) || 0) : rows.length;
  const live = isObj(hub) && isObj(hub.counts) ? num(hub.counts.live) : isObj(clio) && isObj(clio.counts) ? num(clio.counts.works) : null;
  return { top: ok[0] || null, total, live, built: String((hub && hub.built) || (clio && clio.built) || '') };
}

/** the health watch: the worst open (not fixed) warning, else the watch's own summary line */
export function healthOf(U) {
  const items = isObj(U) && Array.isArray(U.items) ? U.items.filter((x) => isObj(x) && x.txt && !HIDE.test(String(x.k || '') + ' ' + String(x.txt))) : [];
  const rank = { bad: 3, err: 3, error: 3, alert: 3, warn: 2, warning: 2 };
  const open = items.filter((x) => rank[String(x.lvl)] && !/^fixed:/.test(String(x.k || '')));
  open.sort((a, b) => rank[String(b.lvl)] - rank[String(a.lvl)] || (num(b.t) || 0) - (num(a.t) || 0));
  if (open.length) return { text: String(open[0].txt), t: num(open[0].t), lvl: rank[String(open[0].lvl)] >= 3 ? 'bad' : 'warn', more: open.length - 1 };
  const w = items.find((x) => x.k === 'watch') || null;
  return w ? { text: String(w.txt), t: num(w.t), lvl: 'ok', more: 0 } : null;
}

/** what needs the owner: the open Decide cards (business/decisions.json, the same rule as today's home: status open) */
export function decideOf(D) {
  const items = isObj(D) && Array.isArray(D.items) ? D.items.filter((x) => isObj(x) && x.id && x.question && String(x.status || 'open') === 'open') : [];
  const shown = items.filter((x) => !HIDE.test(String(x.question) + ' ' + String(x.why || '')));
  return items.length ? { n: items.length, first: shown[0] ? String(shown[0].question) : '' } : { n: 0, first: '' };
}

/** the briefing: at most 4 lines, none repeating the screen above */
export function briefing(src, at) {
  const S = src || {}, out = [], now = (at || new Date()).getTime() / 1000;
  const dc = decideOf(S.decisions);
  if (dc.n) out.push({ k: 'you', kind: 'Needs you', text: dc.first || `${dc.n} questions wait for your yes / no`, sub: `${dc.n} yes / no question${dc.n === 1 ? '' : 's'} waiting · Decide`, href: 'business/plan.html#decide' });
  const h = healthOf(S.updates);
  if (h) out.push({ k: 'health', kind: 'Health', lvl: h.lvl, text: h.text, sub: 'Health watch' + (h.t ? ' · ' + fmt.ago(now - h.t) : '') + (h.more > 0 ? ` · +${h.more} more` : ''), href: 'nq/index.html' });
  const e = nextEcon(S.econ, at);
  if (e) out.push({ k: 'econ', kind: 'Next event', text: e.title, sub: e.when + (e.impact ? ' · ' + e.impact + ' impact' : ''), href: 'omega/equinox.html' });
  const r = newestResearch(S.hub, S.clio);
  if (r.top) out.push({ k: 'research', kind: 'Research', text: r.top.title, sub: (r.top.status ? String(r.top.status).toLowerCase() + ' · ' : '') + DAY(r.top.date), href: r.top.href || 'clio/' });
  return out.slice(0, 4);
}

/** one live line per place */
export function tileLines(S) {
  const s = S || {}, M = s.world, L = {};
  const acc = realAccounts(M);
  if (M && M.bots && M.bots.has && acc.length) {
    const day = acc.reduce((a, x) => a + (num(String(x.today).replace(/[^0-9.+-]/g, '')) || 0), 0);   // the model's '+$186' / '-$40'
    const all = s.money && s.money.nAcc > acc.length ? s.money.nAcc : 0;     // the accounts on file (money/truth.json), when the PC post names fewer
    L.trading = { text: `Today ${fmt.usd(day, true)} · ${all ? acc.length + ' of ' + all + ' accounts reporting' : acc.length + ' account' + (acc.length === 1 ? '' : 's')}`, cls: day > 0.5 ? 'up' : day < -0.5 ? 'down' : '' };
  } else L.trading = { text: M && M.bots && M.bots.has ? 'waiting for account numbers' : WAIT, cls: 'wait' };
  if (s.pay && s.pay.v && s.pay.v !== '-') L.money = { text: s.pay.v === 'Ready' ? 'Payout ready: ask MFFU' : `Next payout ${s.pay.v.replace(' / ', ' of ')}`, cls: s.pay.v === 'Ready' ? 'up' : '' };
  else if (s.money && s.money.have) L.money = { text: s.money.payouts ? `${s.money.payouts} payout${s.money.payouts === 1 ? '' : 's'} received` : 'No payout received yet', cls: '' };
  else L.money = { text: WAIT, cls: 'wait' };
  const P = M && M.places && M.places.prometheus;
  if (P && !P.wait) L.brain = { text: `${P.v} bot thoughts · newest ${String(P.s).split('newest ')[1] || ''}`.trim(), cls: '' };
  else if (isObj(s.brief) && isObj(s.brief.bias) && s.brief.bias.call) L.brain = { text: `Bias today: ${String(s.brief.bias.call).toLowerCase() === 'none' ? 'no call' : String(s.brief.bias.call).toLowerCase()}`, cls: '' };
  else L.brain = { text: WAIT, cls: 'wait' };
  const R = s.research;
  L.cities = R && R.total ? { text: `${fmt.int(R.total)} ideas on file${R.live != null ? ' · ' + R.live + ' live' : ''}`, cls: '' } : { text: WAIT, cls: 'wait' };
  const K = isObj(s.k8) && isObj(s.k8.pool) ? s.k8.pool : null;
  if (K && num(K.rate) != null) {
    const thr = String(s.k8.through || ''), old = thr && (Date.parse(thr + 'T23:59:00-05:00') / 1000) < (Date.now() / 1000 - 7 * 86400);
    L.kalshi = { text: `K8 strategy ${Math.round(num(K.rate) * 100)}% wins${thr ? ' · data to ' + DAY(thr) : ''}`, cls: old ? 'warn' : '' };
  } else L.kalshi = { text: WAIT, cls: 'wait' };
  L.jarvis = isObj(s.brief) && s.brief.headline ? { text: 'Brief: ' + String(s.brief.headline).split('. ')[0].replace(/\.$/, '').slice(0, 60), cls: '' } : { text: 'Ask anything', cls: '' };
  const B = s.backlog;
  if (isObj(B) && Array.isArray(B.items)) {
    const it = B.items.filter((x) => isObj(x) && x.id && x.title && !HIDE.test([x.id, x.title, x.next, x.accept, x.value].join(' ')));   // the Development Center's own rule
    const h = it.reduce((a, x) => a + (num(x.effort_h) || 0), 0), done = it.filter((x) => String(x.status).trim().toLowerCase() === 'done').length;
    L.plan = { text: `${fmt.int(it.length)} items · ${fmt.int(h)} h (estimate)${done ? ' · ' + done + ' done' : ''}`, cls: '' };
  } else L.plan = { text: 'Backlog: waiting for data', cls: 'wait' };
  const F = isObj(s.sla) && isObj(s.sla.files) ? Object.values(s.sla.files).filter(isObj) : null;
  if (F && F.length) {
    const ok = F.filter((x) => x.status === 'fresh').length, late = F.filter((x) => x.status === 'stale').length;
    L.settings = { text: `Site data: ${ok} of ${F.length} files fresh`, cls: late > F.length / 3 ? 'warn' : '' };
  } else L.settings = { text: 'Look, the PC, help', cls: '' };
  return L;
}

/* ------------------------------------------------------------------------------------------------ the painting's light (tier full) */

const FX = {   // image fractions of the HQ painting (omega/art/bg-hq-*.webp): [x, y, w (of the width), kind]
  glows: [[0.51, 0.085, 0.30, 'v brain'], [0.87, 0.255, 0.17, 'v slow'], [0.175, 0.232, 0.2, 'g slow'], [0.52, 0.615, 0.34, 'v slow']],
  falls: [[0.495, 0.318, 0.047, 0.052], [0.556, 0.326, 0.016, 0.045], [0.645, 0.342, 0.016, 0.03], [0.717, 0.345, 0.022, 0.03], [0.172, 0.52, 0.056, 0.05], [0.238, 0.52, 0.024, 0.05]],
};
function lightLayer(scene) {
  if (!scene || scene.querySelector('.hx-fx')) return null;
  const fx = d.createElement('div'), geo = d.createElement('div');
  fx.className = 'hx-fx'; geo.className = 'hx-geo'; fx.appendChild(geo);
  const brain = [];
  FX.glows.forEach((g) => { const i = d.createElement('i'); i.className = 'hx-glow ' + g[3]; i.dataset.g = JSON.stringify(g); geo.appendChild(i); if (/brain/.test(g[3])) brain.push(i); });
  FX.falls.forEach((f) => { const i = d.createElement('i'); i.className = 'hx-fall'; i.style.cssText = `left:${f[0] * 100}%;top:${f[1] * 100}%;width:${f[2] * 100}%;height:${f[3] * 100}%`; geo.appendChild(i); });
  const sw = d.createElement('i'); sw.className = 'hx-sweep'; geo.appendChild(sw);
  const art = scene.querySelector('.o-art');
  scene.insertBefore(fx, art ? art.nextSibling : scene.firstChild);
  const fit = () => {
    const W = scene.clientWidth || innerWidth, H = (scene.clientHeight || innerHeight) * 1.18, nw = 430, nh = 929;
    const k = Math.max(W / nw, H / nh), dw = nw * k, dh = nh * k;
    geo.style.cssText = `left:${((W - dw) / 2).toFixed(1)}px;width:${dw.toFixed(1)}px;height:${dh.toFixed(1)}px`;
    geo.querySelectorAll('.hx-glow').forEach((i) => { const g = JSON.parse(i.dataset.g), s = g[2] * dw; i.style.cssText = `left:${(g[0] * dw - s / 2).toFixed(1)}px;top:${(g[1] * dh - s / 2).toFixed(1)}px;width:${s.toFixed(1)}px;height:${s.toFixed(1)}px`; });
  };
  fit(); addEventListener('resize', fit, { passive: true });
  return { level(v) { brain.forEach((i) => i.style.setProperty('--lv', String(Math.max(0.15, Math.min(1, v))))); } };
}

/* ------------------------------------------------------------------------------------------------ the page */

const BELL = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 16.5V11a6 6 0 0 1 12 0v5.5l1.6 1.8H4.4z" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round"/><path d="M10 20.3a2.1 2.1 0 0 0 4 0" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"/></svg>';
const CHEV = '<svg class="chev" viewBox="0 0 24 24" aria-hidden="true"><path d="M9 5l7 7-7 7" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>';
const S = { world: null, home: null, money: null, edge: null, nq: null, brief: null, k8: null, backlog: null, sla: null, research: null, pay: null, src: {}, ready: false };
let light = null;

function text(id, v, cls) { const e = $(id); if (!e) return; e.textContent = v; if (cls != null) e.className = cls; }
function etTime(t) { try { return new Date(t * 1000).toLocaleString('en-US', { timeZone: TZ, weekday: 'short', hour: 'numeric', minute: '2-digit' }) + ' ET'; } catch (e) { return ''; } }

function drawStatus() {
  const M = S.world, mk = market(new Date()), st = $('hxStatus');
  const b = M ? botsShort(M.bots) : { text: 'Checking the bots…', tone: 'wait' };
  text('hxBots', b.text);
  st.setAttribute('data-tone', b.tone);
  const mkt = $('hxMkt'); mkt.textContent = mk.word ? '· ' + mk.word : ''; mkt.setAttribute('data-open', mk.open ? '1' : '0');
  const pcT = M && M.bots && M.bots.has && M.bots.age != null ? Date.now() / 1000 - M.bots.age : null;
  if (M) { const c = $('hxPc'); fresh(c, S.pcT != null ? S.pcT : pcT, 1200, 'PC'); c.textContent = c.textContent.replace(/ ago\b/, ''); }
  st.setAttribute('aria-label', `System status: ${b.text}; ${mk.word || ''}; ${$('hxPc').textContent}. Tap for the details.`);
  if (light && M) light.level(M.activity != null ? M.activity * 1.4 : 0.4);
}

function drawMoney() {
  const m = S.money, box = $('hxMoney');
  const cell = (id, v, signed) => { const e = $(id); if (v == null) { e.textContent = WAIT; e.className = 'wait'; } else { e.textContent = (signed && v > 0.004 ? '+' : '') + cents(v); e.className = ''; } };
  if (!m || !m.have) {
    ['hxPaid', 'hxSpent', 'hxNet', 'hxOpen'].forEach((id) => { const e = $(id); e.textContent = WAIT; e.className = 'wait'; });
    text('hxDraft', S.src.money === false ? 'The money file is not built yet' : ' ');
    fresh($('hxMAge'), null, 1, 'Money');
    box.setAttribute('aria-label', 'Real money: waiting for data. Open the vault.');
    return;
  }
  cell('hxPaid', m.paid); cell('hxSpent', m.spent); cell('hxNet', m.net, false); cell('hxOpen', m.open, true);
  if (m.paid > 0) $('hxPaid').className = 'up';
  if (m.net != null) $('hxNet').className = m.net > 0.004 ? 'up' : m.net < -0.004 ? 'down' : '';
  text('hxDraft', m.draft > 0 ? `+${cents(m.draft)} waiting for your OK` : m.nDraft ? `${m.nDraft} purchases to confirm` : 'Paid · spent · net never mixed with sim');
  fresh($('hxMAge'), m.built, 36 * 3600, 'as of');
  if (m.stale) box.setAttribute('data-stale', '1'); else box.removeAttribute('data-stale');
  box.setAttribute('aria-label', `Real money. Paid to you ${fmt.usd(m.paid)}, spent ${fmt.usd(m.spent)}, net realized ${fmt.usd(m.net)}; open sim ${fmt.usd(m.open, true)} is not money${m.draft > 0 ? `; ${fmt.usd(m.draft)} in purchases waiting for your OK` : ''}. Open the vault.`);
}

function drawTiles() {
  const L = tileLines(S);
  Object.keys(L).forEach((k) => { const e = $('hxL-' + k); if (e) { e.textContent = L[k].text; e.className = 'ln' + (L[k].cls ? ' ' + L[k].cls : ''); } });
  return L;
}

function drawIntel() {
  const q = S.nq;
  if (q) { text('hxNqV', fmt.price(q.price), ''); text('hxNqS', 'PC post · ' + (fmt.ago(q.age) || 'just now')); }
  else { text('hxNqV', S.world ? 'waiting' : '…', 'wait'); text('hxNqS', S.world ? 'for the PC post' : ' '); }
  [['lit', 'hxLitV', 'hxLitS'], ['atlas', 'hxAtlasV', 'hxAtlasS']].forEach(([k, v, s]) => {
    const e = edgeOf(S.edge, k), el = $(v);
    if (!e) { el.textContent = S.src.edge === false ? 'waiting' : '…'; el.className = 'wait'; text(s, S.src.edge === false ? 'no edge file' : ' '); return; }
    el.textContent = e.light ? e.light.charAt(0) + e.light.slice(1).toLowerCase() : '—'; el.className = 'hx-light'; el.setAttribute('data-l', e.light);
    text(s, (e.pf != null ? 'PF ' + e.pf.toFixed(2) : '') + (e.tpw != null ? ' · ' + e.tpw + '/wk' : ''));
  });
  const eb = S.edge && tsec(S.edge.built);
  text('hxIntelAge', eb ? 'edge checked ' + fmt.ago(Date.now() / 1000 - eb) : '');
}

function drawBrief() {
  const rows = briefing(S.briefSrc || {}, new Date()), box = $('hxBrief');
  if (!rows.length) { box.innerHTML = `<div class="o-empty">${S.ready ? 'Nothing new in the published files.' : '…'}</div>`; return; }
  box.innerHTML = rows.map((r) => `<a class="o-row" href="${esc(ROOT + r.href)}" data-k="${esc(r.k)}"><span class="hx-kind" data-k="${esc(r.k)}"${r.lvl ? ` data-lvl="${esc(r.lvl)}"` : ''}>${esc(r.kind)}</span>`
    + `<span class="t"><div>${esc(r.text)}</div><small>${esc(r.sub)}</small></span>${CHEV}</a>`).join('');
}

function statusSheet() {
  const M = S.world, mk = market(new Date()), b = M && M.bots ? M.bots : null, now = Date.now() / 1000;
  const pcT = S.pcT != null ? S.pcT : b && b.age != null ? now - b.age : null;
  const acc = realAccounts(M);
  const kv = [
    ['Bots', b ? esc(b.word) : WAIT],
    ['Accounts with numbers', acc.length ? String(acc.length) : WAIT],
    ['PC report', pcT ? esc(etTime(pcT) + ' · ' + fmt.ago(now - pcT)) : 'none yet'],
    ['Market', esc(mk.word + (mk.next ? ' · ' + mk.next : ''))],
  ];
  sheet({ title: 'System status', html: `<div class="hx-sheet"><dl class="o-kv">${kv.map(([k, v]) => `<dt>${k}</dt><dd>${v}</dd>`).join('')}</dl>`
    + '<p class="o-note">Bots and accounts: the PC\'s own report (every 15 minutes), laid over the site copy. Market: CME Globex NQ hours, Sunday 6 PM to Friday 5 PM ET with a daily 5-6 PM break; holiday hours are not shown here.</p>'
    + `<div class="hx-go"><a class="o-btn" href="${ROOT}omega/titan.html">Trading floor</a><a class="o-btn v" href="${ROOT}nq/live.html">Live trades</a><a class="o-btn v" href="${ROOT}warroom/">War Room</a></div></div>` });
}

function edgeSheet(key) {
  const e = edgeOf(S.edge, key);
  if (!e) { sheet({ title: (key === 'lit' ? 'LIT' : 'ATLAS') + ' edge', html: `<p class="o-note">${WAIT}: edge.json was not found.</p>` }); return; }
  const kv = [['Light', esc(e.light || '—')], ['Profit factor', e.pf != null ? e.pf.toFixed(2) : '—'], ['Trades', e.n != null ? `${e.n} in ${e.sessions || '?'} sessions (${e.tpw}/week)` : '—'],
    ['Win rate', e.win != null ? e.win + '%' : '—'], ['$ a month', e.usd != null ? fmt.usd(e.usd) + ' <span class="o-badge est">backtest</span>' : '—'], ['Bars to', esc(DAY(e.to) || e.to || '—')]];
  sheet({ title: `${e.name} edge health`, html: `<div class="hx-sheet"><dl class="o-kv">${kv.map(([k, v]) => `<dt>${k}</dt><dd>${v}</dd>`).join('')}</dl><p class="o-note">${esc(e.basis)}. A backtest of past bars, not money and not a promise.</p>`
    + `<div class="hx-go"><a class="o-btn" href="${ROOT}omega/prometheus.html">Markets &amp; Brain</a></div></div>` });
}

async function loadAll() {
  const got = (k, j) => { S.src[k] = !!j; return j; };
  const pTruth = getJSON('money/truth.json').then((j) => got('money', j));
  const pEdge = getJSON('edge.json').then((j) => got('edge', j));
  const pUpd = getJSON('nq/updates.json').then((j) => got('updates', j));
  const pEcon = getJSON('nq/econ_calendar.json').then((j) => got('econ', j));
  const pDec = getJSON('business/decisions.json').then((j) => got('decisions', j));
  const pBrief = getJSON('nq/brief.json').then((j) => got('brief', j));
  const pK8 = getJSON('kalshi/k8.json').then((j) => got('k8', j));
  const pBack = getJSON('omega/data/backlog.json').then((j) => got('backlog', j));
  const pSla = getJSON('olympus/sla.json').then((j) => got('sla', j));
  const pWorld = worldLoad({ base: ROOT }).catch(() => null);

  pTruth.then((T) => { S.money = moneyOf(T); drawMoney(); drawTiles(); });
  pEdge.then((E) => { S.edge = E; drawIntel(); });
  Promise.all([pBrief, pK8, pBack, pSla]).then(([b, k, bl, sl]) => { S.brief = b; S.k8 = k; S.backlog = bl; S.sla = sl; drawTiles(); });
  const W = await pWorld;
  S.home = W && W.home; S.world = worldModel({ home: S.home, hub: W && W.hub });
  const map = S.home && S.home.board && S.home.board.map;
  S.pcT = map && map.src === 'pc' ? num(map.t) : null;
  S.nq = nqOf(S.home);
  let clio = null;
  if (!(W && W.hub)) clio = await getJSON('clio/hub.json');
  S.research = newestResearch(W && W.hub, clio);
  drawStatus(); drawTiles(); drawIntel();
  const [upd, econ, dec] = await Promise.all([pUpd, pEcon, pDec]);
  S.briefSrc = { updates: upd, econ, decisions: dec, hub: W && W.hub, clio };
  S.ready = true; drawBrief(); drawTiles();
  API.ready = true;
}

/** the next payout, from today's home model (gate/home3.js on gate.js's numbers: the same line Terminal shows), when it is ready */
function watchPay() {
  let n = 0;
  const t = setInterval(() => {
    const G = window.GATE, H = window.GATE_HOME3, A = window.GATE_ARENAS;
    n += 1;
    if (G && G.ready && G.ready() && H && H.model && G.state) {
      let pay = null;
      try { const when = A && A.nextPay && A.data ? A.nextPay(A.data().payday) : ''; const m = H.model(G.state.N, when); pay = m && m.pay; } catch (e) { pay = null; }
      const real = pay && pay.v && pay.v !== '-';
      if (real || !S.pay) { S.pay = pay; drawTiles(); }
      if (real) { clearInterval(t); return; }          // the PC's numbers can land after gate.js is ready: keep looking a while
    }
    if (n > 180) clearInterval(t);                     // 90 s, then the 30 s redraw keeps what it has
  }, 500);
}

function start() {
  boot({ art: 'bg-hq', nav: 'home', motes: 'gold', top: false });
  const mt = d.querySelector('meta[name="theme-color"]');      // the Omega black (today's home themes it for Terminal)
  if (mt) mt.setAttribute('content', '#07060B');
  topbar($('hxTop'), { back: false, right: `<a class="hx-bell" href="${ROOT}inbox/index.html" aria-label="Inbox: everything that needs a look">${BELL}</a>` });
  light = lightLayer(d.querySelector('.o-scene'));
  // a switch to Terminal shows today's home: reload without a ?mode= that would undo it
  addEventListener('omega:mode', (e) => {
    if (e.detail !== 'terminal') return;
    const u = new URL(location.href); u.searchParams.delete('mode'); location.replace(u.pathname + u.search + u.hash);
  });
  $('hxStatus').addEventListener('click', statusSheet);
  $('hxEdgeLit').addEventListener('click', () => edgeSheet('lit'));
  $('hxEdgeAtlas').addEventListener('click', () => edgeSheet('atlas'));
  // a world opened from Home joins the Gateway's "Recently opened" (the same key and shape; this phone only)
  const WORLD = { trading: 'w:titan', money: 'w:midas', brain: 'w:prometheus', cities: 'w:genesis', plan: 'w:omega' };
  d.querySelectorAll('.hx-tile[data-k]').forEach((a) => a.addEventListener('click', () => {
    const pid = WORLD[a.dataset.k];
    if (!pid) return;
    try { let r = JSON.parse(localStorage.getItem('omega.recent.v1') || '[]'); r = (Array.isArray(r) ? r : []).filter((x) => x && x.pid && x.pid !== pid);
      r.unshift({ pid, t: Math.round(Date.now() / 1000) }); localStorage.setItem('omega.recent.v1', JSON.stringify(r.slice(0, 8))); } catch (e) { /* private mode: nothing kept */ }
  }));
  drawStatus();
  loadAll().catch(() => { S.ready = true; drawBrief(); API.ready = true; });
  watchPay();
  setInterval(() => { if (!d.hidden) { drawStatus(); if (S.money) drawMoney(); } }, 30000);   // the clock and the ages move; the files are re-read on the next open
}

const API = { cents, market, moneyOf, botsShort, nqOf, edgeOf, nextEcon, newestResearch, healthOf, decideOf, briefing, tileLines, realAccounts, state: S, ready: false, setMode };
window.OMEGA_HOME = API;
start();
