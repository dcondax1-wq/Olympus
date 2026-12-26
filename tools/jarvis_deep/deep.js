/* JARVIS Deep (2026-12-20, rebuilt 2026-12-25 for "Jarvis to its full potential"): JARVIS inside the Claude app, on the owner's own Claude plan
 * (no API key, no bill). Built by tools/jarvis_deep.py into one private page + data files beside it. This file is the screen and the wiring:
 *   desk.js   every dashboard as tools (list, read, search, compare, calc, pictures)      brain.js  the question loop, web, checks
 *   apps.js   Gmail / Notion / Google Calendar, each off until he allows it                 extras.js memory, photos, voice lines, pictures
 * Order for a question: memory order -> exact answers from the records (free, instant) -> Claude with tools. The page has no network: it reads the
 * copy taken at build time and says how old it is. "Send to Claude Code" starts the check-round task with his text after an in-page confirm.
 * Never trades, arms, sizes, spends, sends or deletes. Text from data, mail, the web or Claude is set as text, never as markup. */
import '../renaissance/ren-live.js';                      // sets window.REN (the build removes its network refresh loop)
import { answer, packet, searchKnow, readKnow, RULES } from '../jarvis/deep-brain.js';
import { CONNECT, FIXIT } from './mods.js';               // the Phase 2/3 modules when the build found them, else {}
import { createNow, safe } from '../jarvis/now.js';
import { createDesk } from './desk.js';
import { createBrain } from './brain.js';
import { createApps } from './apps.js';
import { createMemory, memoryOrder, shrinkPhoto, speechLines, draw, rich } from './extras.js';
import '../renaissance/jarvis-mini.js';                    // sets window.JARVIS_MINI: the small machine of the command room
import { createStage } from '../jarvis/anywhere-stage.js';
import BOTLIGHT from '../renaissance/botlight.js';         // the bot light's pure checks (its CommonJS face: no feed, no page code here)

const CFG = window.JARVIS_DEEP_CFG || {};                  // {session, trigger, site, built}: set by the build
const $ = (id) => document.getElementById(id);
const arr = (x) => (Array.isArray(x) ? x : []);
const R = () => window.REN;
const NAMES = { bot: 'Zlarior', agency: 'Mercury' };
const SERVER = 'Claude Code Remote', REFUSED = new Set();
const HIST_KEY = 'jarvis.deep.hist.v1';
const SET_KEY = 'jarvis.deep.set.v1';
let M = null, SNAP = null, KNOW = [], INDEX = null, HUBS = '', FIND = null;
let sample = null, tts = null, dict = null, mcp = null, connect = null, fixit = null, nowQ = null, desk = null, apps = null, mem = null;
let busy = false, ctl = null, lastQ = '', lastA = '', lastHow = '';
const turns = [];                                          // this visit's chat: [{role, content, private?}] (last 3 exchanges; private = about his mail, notes or calendar)
let photos = [];

/* ------------------------------------------------------------------ small helpers */
function text(el, s) { if (el) el.textContent = s == null ? '' : String(s); }
function ageWords(sec) { return R() ? R().ago(sec) : Math.round(sec / 60) + ' min ago'; }
function etWhen(t) { try { const e = R().et(t); return `${e.md} ${e.hm} ET`; } catch (e) { return ''; } }
function status(kind, words) { const s = $('st'); s.dataset.k = kind; text(s, words); }
/* ------------------------------------------------------------------ the command room over the question: one state for the machine and the headline */
const STAGE = (() => { try { const calm = matchMedia('(prefers-reduced-motion: reduce)').matches, wide = matchMedia('(min-width: 900px)').matches; const x = createStage($('stage'), { root: '', live: false, calm, size: wide ? 316 : 282, still: $('stage').dataset.still }); x.open(); return x; } catch (e) { return { set() {}, level() {} }; } })();
const TITLE = { idle: 'What do you want to know?', listen: 'I am listening.', think: 'Let me look.', hard: 'Thinking it through.', check: 'Checking the numbers.' };
let calmT = 0, talking = false;
/** idle | listen | think | hard | check | answer | speak | alert */
function look(s) {
  clearTimeout(calmT); document.documentElement.dataset.state = s; STAGE.set(s === 'check' ? 'think' : s); if (TITLE[s]) text($('title'), TITLE[s]);
  if (s === 'answer' || s === 'alert') calmT = setTimeout(() => look(talking ? 'speak' : 'idle'), s === 'alert' ? 4200 : 2600);
}
function snapAgeH() { return SNAP && SNAP.t ? (Date.now() / 1000 - SNAP.t) / 3600 : null; }

async function getJSON(path, label) {
  const line = $('load');
  try {
    const r = await fetch(path, { cache: 'no-store' });
    if (!r.ok || !r.body) throw new Error('http ' + r.status);
    const rd = r.body.getReader(), parts = []; let n = 0;
    for (;;) {
      const { done, value } = await rd.read();
      if (done) break;
      parts.push(value); n += value.length;
      text(line, `Loading ${label}… ${Math.round(n / 1024)} KB`);
    }
    const all = new Uint8Array(n); let o = 0; for (const p of parts) { all.set(p, o); o += p.length; }
    return JSON.parse(new TextDecoder().decode(all));
  } catch (e) { return null; }
}

/* one data file beside the page, once; null when it is not there */
const got = new Map();
function file(rel) {
  const m = INDEX && INDEX.files && INDEX.files[rel]; if (!m) return Promise.resolve(null);
  if (!got.has(rel)) got.set(rel, fetch(m.src).then((r) => (r.ok ? r.json() : null)).catch(() => null).then((j) => { if (j == null) got.delete(rel); return j; }));
  return got.get(rel);
}
const rows = () => (FIND || (FIND = fetch('data/find.json').then((r) => (r.ok ? r.json() : [])).catch(() => { FIND = null; return []; })));

/* ------------------------------------------------------------------ the data: snapshot -> the same model every Olympus screen uses */
async function boot() {
  const [snap, ix] = await Promise.all([getJSON('snapshot.json', 'your Olympus data'), getJSON('data/index.json', 'your dashboards')]);
  INDEX = ix;
  if (!snap || !snap.raw) { status('bad', 'No data'); text($('load'), 'The data file did not load. Ask Claude Code to rebuild JARVIS Deep.'); return; }
  SNAP = snap;
  try { M = R().model(snap.raw, snap.t); M.now = Date.now() / 1000; } catch (e) { M = null; }
  desk = createDesk({ index: INDEX || { t: snap.t, dashboards: [], files: {} }, get: file, find: rows, know: () => KNOW, live: async () => (M ? packet(M, R(), NAMES) : '') });
  const path = (p) => String(p || '').replace(/^\.?\/+/, '').replace(/\?.*$/, '').replace(/^(\.\.\/)+/, '');
  try { nowQ = createNow({ get: (p) => file(path(p)), live: async () => M, storage: null }); } catch (e) { nowQ = null; }
  if (CONNECT && typeof CONNECT.createConnect === 'function') {
    try {
      connect = CONNECT.createConnect({
        getJSON: (p) => file(path(p)),
        storage: (() => { try { return window.localStorage; } catch (e) { return null; } })(),
        now: () => Date.now(),
        model: () => (M ? { m: M, raw: SNAP.raw } : null),
        botName: NAMES.bot || '',
      });
      HUBS = String(await Promise.race([connect.facts(), new Promise((ok) => setTimeout(() => ok(''), 6000))]) || '').slice(0, 5000);   // never Personal / Google
    } catch (e) { connect = null; }
  }
  if (FIXIT && typeof FIXIT.createFixit === 'function') {
    // the checks run on the snapshot as it was taken (now = the snapshot's time): a stale snapshot never reads as "PC silent"
    try {
      fixit = FIXIT.createFixit({ model: () => (M ? { m: M, raw: SNAP.raw } : null), feed: () => null, botlight: BOTLIGHT && typeof BOTLIGHT.model === 'function' ? BOTLIGHT : null,
        now: () => (SNAP && SNAP.t ? SNAP.t : Date.now() / 1000), storage: null, fetch: () => Promise.reject(new Error('no network here')), inbox: null });
    } catch (e) { fixit = null; }
  }
  drawNow(); drawAge(); hist();
  text($('load'), '');
  const k = await getJSON('know.json', 'the Olympus docs');
  KNOW = Array.isArray(k) ? k : [];
  text($('load'), KNOW.length ? '' : 'The docs did not load: answers use your data only.');
  drawAge();
}

function drawAge() {
  const h = snapAgeH();
  if (h == null) return;
  const docs = KNOW.length ? ` · ${new Set(KNOW.map((x) => x.d)).size} docs` : '';
  text($('asof'), `Your data as of ${etWhen(SNAP.t)} (${ageWords(Date.now() / 1000 - SNAP.t)})${docs}. Answers use your Claude plan.`);
  $('stale').hidden = h < 12;
}

/* ------------------------------------------------------------------ "Your Olympus right now" */
function drawNow() {
  if (!M || !M.pc) { text($("botl"), "No PC report in this copy."); return; }
  const r = R(), bot = $('bot');
  bot.dataset.k = M.pc.state === 'down' && !M.pc.planned ? 'bad' : M.pc.nt === false ? 'off' : M.pc.state === 'flat' || M.pc.state === 'in' ? 'ok' : 'off';
  text($('botl'), M.pc.label); text($('bots'), [M.pc.sub, M.pc.heardT ? `PC heard ${etWhen(M.pc.heardT)}` : ''].filter(Boolean).join(' · '));
  text($('head'), M.headline || '');
  const tb = $('acc'); tb.replaceChildren();
  for (const a of arr(M.accounts)) {
    const tr = document.createElement('tr');
    const name = a.bot === 'lit' ? String(a.name).replace(/^Zlarior/, NAMES.bot) : String(a.name);
    const cells = [name, r.usd0(a.balance), a.room != null ? r.usd0(a.room) : '-', a.toGo != null ? `${r.usd0(a.toGo)} ${a.goalWord || ''}`.trim() : '-'];
    cells.forEach((c, i) => { const td = document.createElement('td'); td.textContent = c; if (i) td.className = 'n'; tr.append(td); });
    tb.append(tr);
  }
  $('accw').hidden = !tb.children.length;
  const ev = $('ev'); ev.replaceChildren();
  for (const e of arr(M.events).slice(0, 6)) {
    const li = document.createElement('li'), b = document.createElement('b'), s = document.createElement('span');
    b.textContent = `${e.dayWord || e.dayLc || ''} ${e.at || ''}`.trim(); s.textContent = String(e.title || '');
    if (e.kind === 'own') li.className = 'own';
    li.append(b, s); ev.append(li);
  }
  $('evw').hidden = !ev.children.length;
  const D = M.decisions || { n: 0 };
  text($('dec'), D.n ? `${D.n} ${D.n === 1 ? 'decision waits' : 'decisions wait'} for you on the Decisions page.` : 'No decisions are waiting for you.');
}

/* ------------------------------------------------------------------ the answer card */
function show(q, a, how, r) {
  r = r || {}; $('ans').hidden = false; document.documentElement.dataset.asked = '1'; $('newt').hidden = false;
  text($('aq'), q); rich($('aa'), a); lastHow = how; text($('ahow'), how);
  const s = $('asrc'); s.replaceChildren();
  const line = (label, parts) => { const d = document.createElement('div'), b = document.createElement('b'); b.textContent = label; d.append(b, ...parts); s.append(d); };
  if (arr(r.sources).length) line('From: ', [r.sources.map((x) => (typeof x === 'string' ? x : [x.page, x.as_of && `as of ${x.as_of}`.replace('as of read', 'read').replace('as of copied', 'copied'), x.age && x.age !== 'age unknown' && `(${x.age})`].filter(Boolean).join(' '))).slice(0, 8).join(' · ')]);
  if (arr(r.web).length) { line('From the web: ', []); for (const w of r.web) { const d = document.createElement('div'); d.append(link(w.url, w.title)); s.append(d); } }
  if (r.dropped) line('Number check: ', [`${r.dropped} left out, not in your data`]);
  s.hidden = !s.childNodes.length;
  const L = $('alinks'); L.replaceChildren(...arr(r.links).map((x) => link(x.href, 'Open ' + x.label))); L.hidden = !L.children.length;
  const V = $('viz'); V.replaceChildren(); if (r.visual) { try { V.append(draw(r.visual)); } catch (e) { V.replaceChildren(); } } V.hidden = !V.children.length;
  const F = $('follow'); F.replaceChildren(...arr(r.follow).map((t) => { const b = document.createElement('button'); b.type = 'button'; b.dataset.q = t; b.textContent = t; return b; })); F.hidden = !F.children.length;
  trail(r.steps, false);
  const priv = how === 'Private' || !!r.private;       // about Personal, mail, notes, calendar: never handed on, never kept
  $('speak').hidden = !tts || !a; $('deeper').hidden = !sample || !q || priv || !!r.hard || !!r.memory; $('copy').hidden = !a; $('send').hidden = !q || priv || !!r.memory;
  $('confirm').hidden = true;
}
/** a link he can see and tap; only a real web address */
function link(href, label) { const a = document.createElement(/^https?:\/\//.test(String(href)) ? 'a' : 'span'); a.textContent = label; if (a.tagName === 'A') { a.href = href; a.target = '_blank'; a.rel = 'noopener noreferrer'; } return a; }
function trail(steps, live) {
  const T = $('trail'), L = $('tlist'); L.replaceChildren(); for (const s of arr(steps)) trailAdd(s);
  T.hidden = !live && !L.children.length; T.open = !!live; text($('tsum'), live ? 'What I am doing' : `What I did (${L.children.length} steps)`);
}
function trailAdd(s) { const li = document.createElement('li'); li.dataset.k = s.kind || 'read'; li.textContent = s.text; $('tlist').append(li); $('trail').hidden = false; }
function thinking(on, words) {
  busy = on; document.documentElement.dataset.busy = on ? '1' : '0';
  $('stop').hidden = !on; $('ask').disabled = on;
  if (on) { status('busy', words || 'Thinking…'); look(/hard/.test(words || '') ? 'hard' : 'think'); } else status(sample ? 'ok' : 'off', sample ? 'Claude on your plan' : 'Records only');
}

/* ------------------------------------------------------------------ ask: a memory order -> exact answers from the records -> Claude with tools */
async function ask(q, opt) {
  q = String(q || '').trim(); if (!q || busy) return;
  opt = opt || {}; lastQ = q; stopVoice(); const pics = photos.map((p) => p.blob), hard = !!(opt.hard || $('hard').checked);
  $('q').value = ''; grow(); $('q').blur(); $('draft').hidden = true;
  const order = memoryOrder(q); if (order) return memoryAsk(q, order);
  const mine = apps ? apps.wants(q).length > 0 : false;
  const open = /\b(picture|chart|graph|draw|compare|search the web|online|google it)\b/i.test(q);       // these need the tools, not a ready line
  if (!hard && !opt.deep && !mine && !open && !pics.length) {
    busy = true; look('think'); let quick = null; try { quick = await quickAnswer(q); } finally { busy = false; }
    if (quick) {
      lastA = safe(quick.text); if (quick.how !== 'Private') { remember(q, lastA, quick.how); turns.push({ role: 'user', content: q }, { role: 'assistant', content: lastA }); while (turns.length > 6) turns.shift(); }
      show(q, lastA, quick.how, { sources: quick.sources, links: quick.links }); look('answer');
      if (opt.voice || $('auto').checked) speak(lastA);
      return;
    }
  }
  if (!sample) { lastA = ''; show(q, 'This one needs Claude, and Claude is not available in this view. Open JARVIS Deep in the Claude app (it answers on your Claude plan).', 'Records only', {}); look('alert'); return; }
  return think(q, { ...opt, hard, pics });
}
const SITE = String(CFG.site || '').replace(/\/$/, '');
function siteLink(h) { try { const u = new URL(String(h), SITE + '/renaissance/'); return u.protocol === 'https:' ? u.href : ''; } catch (e) { return ''; } }
async function quickAnswer(q) {
  try {
    const r = nowQ ? await nowQ.ask(q) : null;
    if (r && r.text) return { text: r.text, how: 'From your records', sources: [r.from ? String(r.from) : `the copy of ${etWhen(SNAP.t)}`], links: arr(r.links).map((l) => ({ href: siteLink(l.href), label: l.label })).filter((l) => l.href).slice(0, 3) };
  } catch (e) { /* next */ }
  try {
    if (fixit && typeof fixit.match === 'function' && fixit.match(q)) {
      const d = await fixit.diagnose(q);
      const t = d && (d.text || d.say);
      if (t) return { text: t, how: 'Fix-it check', sources: d.from ? [d.from + ' (at the time of this copy)'] : [] };
    }
  } catch (e) { /* next */ }
  try {
    const cid = connect && typeof connect.match === 'function' ? connect.match(q) : null;
    // Personal + Google on his phone are never in this page's data: say so here (Gmail and calendar can be allowed below; bills and dates cannot)
    if (cid && /^c_(gcal|gmail|work|bills|dates|personal)$/.test(cid)) {
      const app = /^c_(gcal|gmail)$/.test(cid) && apps && apps.list().length;
      return { text: app ? 'I cannot see that yet. Allow it under "Your apps" below, then ask again. It is read only when you ask, and never saved.'
        : 'Your Personal card and Google stay on your phone, so JARVIS Deep cannot see them (on purpose: they never leave your device). Ask JARVIS on the Olympus site on your phone instead.', how: 'Private', sources: [] };
    }
    if (cid) {
      const r = await connect.ask(q);
      if (r && r.text && !r.nodata) return { text: r.text, how: r.private ? 'From this device' : 'From your data hubs', sources: r.from ? [r.from + (r.private ? '' : ' (at the time of this copy)')] : [] };
    }
  } catch (e) { /* next */ }
  try {
    const a = M ? answer(q, M, R(), NAMES) : null;
    if (a && a.text) return { text: a.text, how: 'From your records', sources: a.sources };
  } catch (e) { /* Claude */ }
  return null;
}

function context() {
  const h = snapAgeH();
  return `${RULES}\n\nYou are answering inside JARVIS Deep, the owner's private page in the Claude app. It is ${etWhen(Date.now() / 1000)} now, ${new Date().getFullYear()}. The data is a COPY `
    + `${h == null ? '' : `taken ${h < 1 ? 'under an hour' : Math.round(h) + ' hours'} ago`}, not live: say so when the age matters. If he wants something fixed or built, `
    + 'tell him to tap "Send to Claude Code" under your answer (Claude Code is his builder; it handles fixes, and live-money, sizing or strategy changes still need his own yes).\n\n'
    + 'RECORDS:\n' + packet(M, R(), NAMES) + (HUBS ? '\n\nDATA HUBS:\n' + HUBS.slice(0, 4000) : '');
}
/** the bot checks as one more tool, only for questions about them */
function botTool(q) {
  if (!fixit || typeof fixit.diagnose !== 'function' || !/\b(bots?|pc|ninja|trad(e|ing)|armed|account|rapids?|atlas|zlarior|feed|down|offline|clock)\b/i.test(q)) return [];
  return [{ name: 'check_bots', description: 'The bot light\'s own checks at the time of this copy: PC heard, NinjaTrader open, accounts listed, the 7-day clocks. Returns findings and plain fix steps.', schema: { type: 'object', properties: {} },
    async run() { const d = await fixit.diagnose('check everything'); return { result: d ? String(d.text || JSON.stringify(d)).slice(0, 4000) : 'No result.', step: 'Ran the bot checks', sources: [{ page: 'Bot checks', file: '', url: '', as_of: etWhen(SNAP.t), age: '' }] }; } }];
}
const WHY = {
  not_granted: 'You have not allowed JARVIS Deep to use Claude. Answers from your records still work.',
  sampling_disabled: 'Claude is not available on this account.',
  rate_limited: 'Claude is busy or your plan has reached its limit. Your question is back in the box: try again in a few minutes.',
  session_expired: 'Sign in to Claude again, then ask again.',
  refused: 'Claude declined that one. Ask it another way.',
  empty_completion: 'Claude gave no answer. Ask for less at a time.',
  prompt_too_large: 'That is too much at once. Ask a shorter question.',
  tools_unavailable: 'Claude cannot read the dashboards in this view.',
  images_unavailable: 'Photos cannot be sent from this view.',
  image_rejected: 'Claude could not open that photo. Try a JPEG or PNG.',
  cancelled: 'Stopped.',
};
const BACK = new Set(['rate_limited', 'session_expired', 'upstream_error', 'cancelled', 'image_rejected']);      // his words go back in the box
async function think(q, opt) {
  const how = opt.hard ? 'Claude · think hard' : opt.deep ? 'Claude · deeper' : 'Claude';
  thinking(true, opt.hard ? 'Thinking hard…' : 'Thinking…');
  show(q, 'Thinking…', how, {}); trail([], true); for (const id of ['speak', 'copy', 'deeper', 'send']) $(id).hidden = true;
  ctl = new AbortController();
  try {
    const brain = createBrain({ sample, desk, context }), own = apps ? await apps.tools(q) : [];
    const r = await brain.ask(q, { deep: opt.deep, hard: opt.hard, web: $('web').checked, images: opt.pics, memory: mem ? mem.list().slice(0, 40).map((x) => x.text) : [], turns: turns.slice(-6), extra: [...own, ...botTool(q)], signal: ctl.signal,
      onStep: (x) => { trailAdd(x); text($('load'), x.text); }, onText: (t) => rich($('aa'), t), onCheck: () => { status('busy', 'Checking the numbers…'); look('check'); } });
    turns.push({ role: 'user', content: q, ...(r.private ? { private: true } : {}) }, { role: 'assistant', content: r.text, ...(r.private ? { private: true } : {}) });
    while (turns.length > 6) turns.shift();
    lastA = r.text; if (!r.private) remember(q, r.text, how);
    thinking(false); setPhotos([]);
    if (!r.sources.length && !r.web.length) r.sources = [`your records, copied ${SNAP ? etWhen(SNAP.t) : ''}`];
    show(q, r.text + (r.truncated ? '\n\n(Cut short: ask for less at a time.)' : ''), how + (r.tier === 'complex' && !opt.hard && !opt.deep ? ' · deeper' : ''), r); look('answer');
    if (opt.voice || $('auto').checked) speak(r.text);
  } catch (e) {
    const code = e && e.code;
    if (code === 'not_granted' || code === 'sampling_disabled') sample = null;
    thinking(false); lastA = '';
    if (BACK.has(code) && !$('q').value) $('q').value = q;
    /* a part of an answer has not been through the number check: it is not kept on the screen */
    show(q, WHY[code] || 'Claude could not answer that one. Try again.', how, {}); look(code === 'cancelled' ? 'idle' : 'alert'); $('send').hidden = true; $('copy').hidden = true; $('speak').hidden = true;
  } finally { ctl = null; text($('load'), ''); }
}

/* ------------------------------------------------------------------ memory: only what he says to remember */
function drawMem(msg) {
  const L = $('mem'); if (msg != null) text($('memmsg'), msg);
  L.replaceChildren(...(mem ? mem.list() : []).map((x) => { const li = document.createElement('li'), d = document.createElement('div'), s = document.createElement('b'), t = document.createElement('span'), b = document.createElement('button');
    s.textContent = x.text; t.textContent = x.t ? etWhen(x.t / 1000) : ''; d.append(s, t); b.type = 'button'; b.className = 'btn'; b.textContent = 'Forget'; b.setAttribute('aria-label', 'Forget: ' + x.text.slice(0, 60));
    b.onclick = async () => { b.disabled = true; try { await mem.remove(x.id); drawMem('Forgotten.'); } catch (e) { b.disabled = false; drawMem('That did not work. Try again in a minute.'); } }; li.append(d, b); return li; }));
  $('memall').hidden = !L.children.length;
}
async function memoryAsk(q, o) {
  let a;
  if (!mem || !mem.ok) a = 'I cannot keep memories in this view. Open JARVIS Deep in the Claude app, signed in.';
  else try {
    if (o.add) { const x = await mem.add(o.add); a = `I will remember: "${x.text}". You can see or delete it under "What I remember".`; }
    else if (o.show) a = mem.list().length ? mem.list().map((x) => '- ' + x.text).join('\n') : 'Nothing yet. Say "remember that ..." and I keep it.';
    else if (o.all) a = 'To forget everything, use the button under "What I remember".';
    else { const F = mem.match(o.drop); if (F.length === 1) { await mem.remove(F[0].id); a = `Forgotten: "${F[0].text}".`; } else a = F.length ? `${F.length} memories match. Delete the right one under "What I remember".` : 'I have no memory like that.'; }
  } catch (e) { a = e instanceof Error ? e.message : 'That did not work. Try again in a minute.'; }
  drawMem(''); lastA = a; show(q, a, 'Memory', { memory: true });
}
let allArmed = 0;
async function forgetAll() {
  const b = $('memall'); if (Date.now() - allArmed > 6000) { allArmed = Date.now(); text(b, 'Tap again to forget everything'); setTimeout(() => text(b, 'Forget everything'), 6000); return; }
  allArmed = 0; b.disabled = true; try { for (const x of mem.list().slice()) await mem.remove(x.id); drawMem('Everything is forgotten.'); } catch (e) { drawMem('Some are left. Try again in a minute.'); } b.disabled = false; text(b, 'Forget everything');
}

/* ------------------------------------------------------------------ his apps */
function drawApps(L) {
  $('appsw').hidden = !L.length;
  $('apps').replaceChildren(...L.map((a) => { const li = document.createElement('li'), d = document.createElement('div'), n = document.createElement('b'), t = document.createElement('span'), b = document.createElement('button');
    n.textContent = a.name + (a.on ? ': on' : ''); t.textContent = a.msg || a.what; d.append(n, t); b.type = 'button'; b.className = 'btn'; b.textContent = a.on ? 'Turn off' : 'Allow'; b.setAttribute('aria-label', `${a.on ? 'Turn off' : 'Allow'} ${a.name}`); b.disabled = a.msg === 'Asking…';
    b.onclick = () => (a.on ? apps.off(a.id) : apps.allow(a.id)); li.append(d, b); return li; }));
}
let draftOf = null;
function openDraft(d) { draftOf = d; $('ans').hidden = false; $('draft').hidden = false; $('dto').value = d.to; $('dsub').value = d.subject; $('dbody').value = d.body; $('dsave').disabled = false; text($('dmsg'), ''); }
async function saveDraft() {
  if (!apps || !draftOf) return; $('dsave').disabled = true; text($('dmsg'), 'Saving…');
  const r = await apps.saveDraft({ to: $('dto').value, subject: $('dsub').value, body: $('dbody').value, reply: draftOf.reply }); text($('dmsg'), r.msg); if (!r.ok && !/^Not sure/.test(r.msg)) $('dsave').disabled = false;
}

/* ------------------------------------------------------------------ photos */
function setPhotos(L) {
  for (const p of photos) if (!L.includes(p)) URL.revokeObjectURL(p.url); photos = L;
  $('pics').replaceChildren(...photos.map((p, i) => { const s = document.createElement('span'), m = document.createElement('img'), b = document.createElement('button'); m.src = p.url; m.alt = 'Photo ' + (i + 1); b.type = 'button'; b.setAttribute('aria-label', 'Remove photo ' + (i + 1)); b.onclick = () => setPhotos(photos.filter((x) => x !== p)); s.append(m, b); return s; }));
}
async function addPhotos(list) {
  const files = [...list].filter((f) => /^image\//.test(f.type || 'image/')); if (!files.length) return; let bad = 0; const L = photos.slice();
  for (const f of files) { if (L.length >= 3) break; try { const blob = await shrinkPhoto(f); L.push({ blob, url: URL.createObjectURL(blob) }); } catch (e) { bad++; } }
  setPhotos(L); text($('load'), bad ? 'A photo did not open. Try a JPEG or a screenshot.' : files.length + photos.length > 3 && photos.length === 3 ? 'Up to 3 photos. They go to Claude only with your question.' : 'Photos go to Claude only with your question, and are not kept.');
}

/* ------------------------------------------------------------------ voice: Claude's voice, a sentence at a time; dictation where the app has it */
function stopVoice() { try { if (tts) tts.stop().catch(() => {}); } catch (e) { /* ignore */ } }
async function speak(t) {
  const L = speechLines(t); if (!tts || !L.length) return;
  const voice = $('voice').value, o = { rate: +$('rate').value || 1, ...(voice ? { voice } : {}) };
  try { await tts.speak(L.map((x) => ({ text: x, ...(voice ? { voice } : {}) })), o); } catch (e) {
    const c = e && e.code; if (c === 'not_granted' || c === 'unavailable') { tts = null; $('speak').hidden = true; $('voicew').hidden = true; $('voiceno').hidden = false; }
    else if (c === 'rate_limited') text($('load'), 'The voice needs a short break. The answer is on the screen.');
  }
}
let dictOn = false, dictText = '';
function micClick() {
  if (!dict) return;
  if (dictOn) { dict.stop().catch(() => {}); return; }
  const p = dict.start();                                  // first, straight from his tap; the rest after
  stopVoice(); dictText = ''; dictOn = true; $('mic').setAttribute('aria-pressed', 'true'); status('busy', 'Listening…'); look('listen');
  p.catch((e) => {
    dictOn = false; $('mic').setAttribute('aria-pressed', 'false'); if (!busy) { thinking(false); look('idle'); }
    if (e && (e.code === 'not_granted' || e.code === 'unavailable')) { $('mic').hidden = true; $('micno').hidden = false; }
  });
}
function settings(save) {
  const ids = ['auto', 'web'], sel = ['voice', 'rate'];
  try { if (save) localStorage.setItem(SET_KEY, JSON.stringify(Object.fromEntries([...ids.map((i) => [i, $(i).checked]), ...sel.map((i) => [i, $(i).value])]))); else { const S = JSON.parse(localStorage.getItem(SET_KEY) || '{}'); for (const i of ids) if (typeof S[i] === 'boolean') $(i).checked = S[i]; for (const i of sel) if (S[i] != null && [...$(i).options].some((o) => o.value === String(S[i]))) $(i).value = S[i]; } } catch (e) { /* defaults */ }
}

/* ------------------------------------------------------------------ Send to Claude Code (the builder session), after a confirm */
function requestText() {
  const when = etWhen(Date.now() / 1000);
  return `JARVIS Deep request from the owner (Claude app, ${when}): ${lastQ}\n\n`
    + (lastA ? `What JARVIS answered (${lastHow}): ${String(lastA).slice(0, 1200)}\n\n` : '')
    + `Data snapshot: ${SNAP ? etWhen(SNAP.t) : 'none'}. Fixes only; live money, sizing, arming and strategy still need his yes in chat.`;
}
function openConfirm(preset) {
  $('ans').hidden = false; $('confirm').hidden = false; $('ctext').value = preset || requestText(); text($('cmsg'), '');
  $('csend').disabled = false; $('csend').onclick = send;
  text($('csend'), mcp ? 'Send to Claude Code' : 'Copy the request');
  text($('chow'), mcp ? 'Claude Code (your builder) gets this as a request. It does fixes; money, sizing and strategy still need your yes.'
    : 'Sending needs the Claude app with the Claude Code connector. Copy it and paste it into your Claude Code chat instead.');
  $('ctext').focus();
}
async function copyText(t, okWords) {
  try { await navigator.clipboard.writeText(t); text($('cmsg'), okWords || 'Copied.'); return true; } catch (e) { text($('cmsg'), 'Copy did not work here: select the text above and copy it.'); return false; }
}
const MCP_WHY = {
  needs_reauth: 'Reconnect Claude Code Remote in claude.ai Settings → Connectors, then try again.',
  server_not_connected: 'The Claude Code connector is not connected. Check claude.ai Settings → Connectors.',
  selection_required: 'Choose which Claude Code connector to use when the Claude app asks, then try again.',
  not_in_manifest: 'You turned the Claude Code connector off for this page.',
  approval_required: 'Sending needs your approval: tap Send again and allow it.',
  held_export: 'Connectors cannot run on this page for you.',
};
async function send() {
  const t = String($('ctext').value || '').trim();
  if (!t) { text($('cmsg'), 'Write the request first.'); return; }
  if (!mcp) { await copyText(t, 'Copied. Paste it into your Claude Code chat.'); return; }
  $('csend').disabled = true; text($('cmsg'), 'Sending…');
  /* the connector may offer this viewer only some of its tools: once it has been allowed, listTools says which; a refused tool is not called again */
  const L = await mcp.listTools(SERVER).catch(() => null);
  const srv = L && arr(L.servers).find((x) => x && x.server === SERVER);
  const listed = srv && srv.authStatus && srv.authStatus !== 'unknown' ? new Set(arr(srv.tools).map((x) => x && x.name)) : null;
  const can = (tool) => !REFUSED.has(tool) && (!listed || listed.has(tool));
  const tryTool = async (tool, input) => {
    if (!can(tool)) return { ok: false, code: 'not_set' };
    try { await mcp.callTool(SERVER, tool, input); return { ok: true }; } catch (e) {
      const code = e && e.code; if (code === 'blocked_by_policy' || code === 'not_in_manifest') REFUSED.add(tool);
      return { ok: false, code, msg: e && e.message };
    }
  };
  /* a page is only ever given the task starter, no way to message a chat directly; an unclear outcome is not resent */
  const r = CFG.trigger ? await tryTool('fire_trigger', { trigger_id: CFG.trigger, text: t.slice(0, 60000) }) : { ok: false, code: 'not_set' };
  if (r.ok) { text($('cmsg'), 'Sent: the check round started now with your request. Claude Code answers in its chat.'); return; }
  $('csend').disabled = false;
  if (r.code === 'server_unavailable' || r.code === 'upstream_error' || r.code === 'cancelled') {
    text($('cmsg'), 'Not sure it arrived (the connector did not answer in time). Check your Claude Code chat before sending again.'); return;
  }
  text($('cmsg'), (MCP_WHY[r.code] || 'Sending did not work here.') + ' Copy instead:');
  text($('csend'), 'Copy the request');
  $('csend').onclick = () => copyText(t, 'Copied. Paste it into your Claude Code chat.');
}

/* ------------------------------------------------------------------ history on this device */
function hist() {
  let H = []; try { H = JSON.parse(localStorage.getItem(HIST_KEY) || '[]'); if (!Array.isArray(H)) H = []; } catch (e) { H = []; }
  const L = $('hist'); L.replaceChildren();
  for (const h of H.slice(0, 8)) {
    if (!h || typeof h.q !== 'string') continue;
    const li = document.createElement('li'), b = document.createElement('button'), s = document.createElement('span');
    b.type = 'button'; b.textContent = h.q; s.textContent = `${h.how || ''} · ${String(h.a || '').replace(/\*\*/g, '').replace(/^\s*[-#]+\s+/gm, '').replace(/\s+/g, ' ').slice(0, 160)}`;
    b.onclick = () => { if (busy) return; lastQ = h.q; lastA = h.a; show(h.q, h.a, h.how || 'Earlier', {}); $('ans').scrollIntoView({ block: 'nearest' }); };
    li.append(b, s); L.append(li);
  }
  $('histw').hidden = !L.children.length;
  return H;
}
function remember(q, a, how) {
  try { const H = hist(); H.unshift({ q: String(q).slice(0, 300), a: String(a).slice(0, 1500), how, t: Math.floor(Date.now() / 1000) }); localStorage.setItem(HIST_KEY, JSON.stringify(H.slice(0, 20))); } catch (e) { /* not kept */ }
  hist();
}

/* ------------------------------------------------------------------ controls */
/** the ask field grows with his words */
function grow() { const q = $('q'); q.style.height = '48px'; if (q.value) q.style.height = Math.min(148, q.scrollHeight) + 'px'; }
$('q').addEventListener('input', grow);
$('f').addEventListener('submit', (e) => { e.preventDefault(); ask($('q').value); });
$('q').addEventListener('keydown', (e) => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); ask($('q').value); } });
$('chips').addEventListener('click', (e) => { const b = e.target.closest('button[data-q]'); if (b) ask(b.dataset.q, { hard: b.dataset.hard === '1' }); });
$('follow').addEventListener('click', (e) => { const b = e.target.closest('button[data-q]'); if (b) ask(b.dataset.q); });
$('stop').onclick = () => { try { if (ctl) ctl.abort(); } catch (e) { /* ignore */ } };
$('speak').onclick = () => ($('speak').dataset.on ? stopVoice() : speak(lastA));
$('deeper').onclick = () => ask(lastQ, { deep: true });
$('copy').onclick = async () => { try { await navigator.clipboard.writeText(lastA); text($('ahow'), 'Copied'); } catch (e) { /* not allowed */ } };
$('send').onclick = () => openConfirm();
$('refresh').onclick = () => openConfirm(`Refresh JARVIS Deep: rebuild its data snapshot (python tools/jarvis_deep.py) and republish it to the same artifact. Sent from JARVIS Deep, ${etWhen(Date.now() / 1000)}.`);
$('csend').onclick = send;
$('ccancel').onclick = () => { $('confirm').hidden = true; };
$('mic').onclick = micClick;
$('forget').onclick = () => { try { localStorage.removeItem(HIST_KEY); } catch (e) { /* ignore */ } hist(); };
$('newt').onclick = () => { if (busy) return; turns.length = 0; setPhotos([]); draftOf = null; $('draft').hidden = true; $('ans').hidden = true; delete document.documentElement.dataset.asked; $('newt').hidden = true; look('idle'); $('q').focus(); };
$('photo').onclick = () => $('file').click();
$('file').onchange = async () => { await addPhotos($('file').files); $('file').value = ''; };
$('q').addEventListener('paste', (e) => { const F = e.clipboardData && e.clipboardData.files; if (F && F.length && !$('photo').hidden) { e.preventDefault(); addPhotos(F); } });
$('dsave').onclick = saveDraft; $('dno').onclick = () => { draftOf = null; $('draft').hidden = true; };
$('dcopy').onclick = async () => { try { await navigator.clipboard.writeText(`${$('dsub').value}\n\n${$('dbody').value}`); text($('dmsg'), 'Copied.'); } catch (e) { text($('dmsg'), 'Select the text above and copy it.'); } };
$('memall').onclick = forgetAll;
for (const i of ['auto', 'web', 'voice', 'rate']) $(i).addEventListener('change', () => { settings(true); if (i === 'rate' && tts && tts.setRate) tts.setRate(+$('rate').value).catch(() => {}); });

/* ------------------------------------------------------------------ the Claude app's capabilities (absent in a plain browser) */
status('busy', 'Starting…'); settings(false);
const booted = boot().catch(() => { text($('load'), 'Something in the data did not load. Ask Claude Code to rebuild JARVIS Deep.'); }).then(() => { if (!busy) thinking(false); });
const use = (n) => (window.claude && typeof window.claude.use === 'function' ? window.claude.use(n).catch(() => null) : Promise.resolve(null));
use('sample').then(async (s) => {
  sample = s; if (!busy) booted.then(() => { if (!busy) thinking(false); });
  const lim = s ? await s.limits().catch(() => null) : null; $('webl').hidden = !(lim && lim.webSearch); $('photo').hidden = !(lim && lim.images);
});
use('tts').then(async (t) => {
  tts = t; if (!t) return; $('voicew').hidden = false; $('voiceno').hidden = true; if (lastA) $('speak').hidden = false;
  t.onState(({ state }) => { talking = state !== 'idle'; if (!busy && !dictOn) look(talking ? 'speak' : 'idle'); text($('speak'), state === 'idle' ? 'Read aloud' : 'Stop reading'); $('speak').dataset.on = state === 'idle' ? '' : '1'; });
  if (t.soundButton) { $('sound').hidden = false; $('sound').hidden = !(await t.soundButton($('sound')).catch(() => false)); }   // iPhone, Safari: the app draws its own sound button there
});
use('mcp').then((m) => { mcp = m; if (!m) return; let st = null; try { st = window.localStorage; } catch (e) { /* none */ } apps = createApps({ mcp: m, storage: st || { getItem: () => null, setItem() {} }, onChange: drawApps, onDraft: openDraft }); return apps.look(); });
Promise.all([use('db'), use('user')]).then(async ([db, user]) => {
  const uid = db && user ? await user.id().catch(() => null) : null; mem = createMemory({ db, uid });
  if (!mem.ok) { text($('memhint'), 'Memory is not available in this view.'); return; }
  try { await mem.load(); drawMem(''); } catch (e) { drawMem('Your memories did not load. They are safe: open the page again later.'); }
});
/* a new version of the page keeps the words he was typing */
const hot = window.claude && window.claude.hot;
if (hot && hot.snapshot) hot.snapshot(() => ({ q: $('q').value }));
if (hot && hot.ready) hot.ready((d) => { if (d && typeof d.q === 'string' && !$('q').value) $('q').value = d.q; });
use('dictation').then((d) => {
  if (!d) return; dict = d; $('mic').hidden = false; $('micno').hidden = true;
  d.onPartial(({ text: t }) => { if (dictOn) { $('q').value = (dictText + ' ' + t).trim(); STAGE.level(1); grow(); } });
  d.onFinal(({ text: t }) => { if (dictOn) { dictText = (dictText + ' ' + t).trim(); $('q').value = dictText; } });
  d.onState(({ state }) => {
    if (state !== 'idle' || !dictOn) return;
    dictOn = false; $('mic').setAttribute('aria-pressed', 'false'); if (!busy) { thinking(false); look('idle'); }
    if (dictText) ask(dictText, { voice: true });
  });
});
setInterval(drawAge, 60000);
window.JARVIS_DEEP = { ask, get model() { return M; }, get know() { return KNOW.length; } };
