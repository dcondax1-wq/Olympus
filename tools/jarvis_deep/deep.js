/* JARVIS Deep (2026-12-20, owner: "finish Jarvis", Phase 4): JARVIS inside the Claude app, on the owner's own Claude plan (no API bill).
 * Built by tools/jarvis_deep.py into one private artifact page + 3 files beside it (this bundle, snapshot.json, know.json).
 * The artifact has no network: it reads the snapshot of the live Olympus data taken at build time (it says how old) and the
 * privacy-masked Olympus docs. Order for a question: fix-it checks (bot problems) -> the data hubs -> the records -> Claude (with tools
 * that search the docs and read the records). "Send to Claude Code" hands a request to the builder session through the owner's
 * Claude Code Remote connector (send_message; else fire_trigger on the check-round task; else Copy) after an in-page confirm.
 * Never trades, arms, sizes or spends. Text from data is set with textContent only. */
import '../renaissance/ren-live.js';                      // sets window.REN (the build removes its network refresh loop)
import { answer, packet, searchKnow, readKnow, RULES } from '../jarvis/deep-brain.js';
import { CONNECT, FIXIT } from './mods.js';               // the Phase 2/3 modules when the build found them, else {}
import BOTLIGHT from '../renaissance/botlight.js';         // the bot light's pure checks (its CommonJS face: no feed, no page code here)

const CFG = window.JARVIS_DEEP_CFG || {};                  // {session, trigger, site, built}: set by the build
const $ = (id) => document.getElementById(id);
const arr = (x) => (Array.isArray(x) ? x : []);
const R = () => window.REN;
const NAMES = { bot: 'Zlarior', agency: 'Mercury' };
const SERVER = 'Claude Code Remote', REFUSED = new Set();
const HIST_KEY = 'jarvis.deep.hist.v1';
let M = null, SNAP = null, KNOW = [], FILES = {}, HUBS = '';
let sample = null, tts = null, dict = null, mcp = null, connect = null, fixit = null;
let busy = false, ctl = null, lastQ = '', lastA = '', lastHow = '';
const turns = [];                                          // the chat sent to Claude: [{role, content}] (last 3 exchanges)

/* ------------------------------------------------------------------ small helpers */
function text(el, s) { if (el) el.textContent = s == null ? '' : String(s); }
function ageWords(sec) { return R() ? R().ago(sec) : Math.round(sec / 60) + ' min ago'; }
function etWhen(t) { try { const e = R().et(t); return `${e.md} ${e.hm} ET`; } catch (e) { return ''; } }
function status(kind, words) { const s = $('st'); s.dataset.k = kind; text(s, words); }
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

/* ------------------------------------------------------------------ the data: snapshot -> the same model every Olympus screen uses */
async function boot() {
  const snap = await getJSON('snapshot.json', 'your Olympus data');
  if (!snap || !snap.raw) { status('bad', 'No data'); text($('load'), 'The data file did not load. Ask Claude Code to rebuild JARVIS Deep.'); return; }
  SNAP = snap; FILES = snap.files && typeof snap.files === 'object' ? snap.files : {};
  try { M = R().model(snap.raw, snap.t); M.now = Date.now() / 1000; } catch (e) { M = null; }
  if (CONNECT && typeof CONNECT.createConnect === 'function') {
    try {
      connect = CONNECT.createConnect({
        getJSON: async (p) => { const k = String(p || '').replace(/^\.?\/+/, '').replace(/\?.*$/, '').replace(/^(\.\.\/)+/, ''); return k in FILES ? FILES[k] : null; },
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
  if (!M || !M.pc) { text($('bot'), 'No PC report in this snapshot.'); return; }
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
  text($('dec'), D.n ? `${D.n} decision${D.n === 1 ? '' : 's'} wait for you on the Decisions page.` : 'No decisions are waiting for you.');
}

/* ------------------------------------------------------------------ the answer card */
function show(q, a, how, sources) {
  $('ans').hidden = false;
  text($('aq'), q); text($('aa'), a); lastHow = how;
  text($('ahow'), how);
  const s = $('asrc'); s.replaceChildren();
  if (sources && sources.length) { const b = document.createElement('b'); b.textContent = 'From: '; s.append(b, sources.join(' · ')); }
  s.hidden = !s.childNodes.length;
  const priv = how === 'Private';                          // Personal / Google: nothing goes to Claude from here
  $('speak').hidden = !tts || !a; $('deeper').hidden = !sample || !q || priv; $('copy').hidden = !a; $('send').hidden = !q || priv;
  $('confirm').hidden = true;
}
function thinking(on, words) {
  busy = on; document.documentElement.dataset.busy = on ? '1' : '0';
  $('stop').hidden = !on; $('ask').disabled = on;
  if (on) { status('busy', words || 'Thinking…'); } else status(sample ? 'ok' : 'off', sample ? 'Claude on your plan' : 'Records only');
}

/* ------------------------------------------------------------------ ask: fix-it -> data hubs -> records -> Claude */
async function ask(q, opt) {
  q = String(q || '').trim(); if (!q || busy) return;
  opt = opt || {}; lastQ = q; stopVoice();
  $('q').value = '';
  if (!opt.deep) {
    const quick = await quickAnswer(q);
    if (quick) {
      lastA = quick.text; remember(q, quick.text, quick.how);
      show(q, quick.text, quick.how, quick.sources);
      if (opt.voice) speak(quick.text);
      return;
    }
  }
  if (!sample) { show(q, 'This one needs Claude, and Claude is not available in this view. Open JARVIS Deep in the Claude app (it answers on your Claude plan).', 'Records only', []); return; }
  return think(q, opt);
}
async function quickAnswer(q) {
  try {
    if (fixit && typeof fixit.match === 'function' && fixit.match(q)) {
      const d = await fixit.diagnose(q);
      const t = d && (d.text || d.say);
      if (t) return { text: t, how: 'Fix-it check', sources: d.from ? [d.from + ' (as of this snapshot)'] : [] };
    }
  } catch (e) { /* next */ }
  try {
    const cid = connect && typeof connect.match === 'function' ? connect.match(q) : null;
    // Personal + Google live only on his phone (never in this page's data, never sent to Claude): say so here
    if (cid && /^c_(gcal|gmail|work|bills|dates|personal)$/.test(cid)) {
      return { text: 'Your Personal card and Google stay on your phone, so JARVIS Deep cannot see them (on purpose: they never leave your device). Ask JARVIS on the Olympus site on your phone instead.', how: 'Private', sources: [] };
    }
    if (cid) {
      const r = await connect.ask(q);
      if (r && r.text && !r.nodata) return { text: r.text, how: r.private ? 'From this device' : 'From your data hubs', sources: r.from ? [r.from + (r.private ? '' : ' (in this snapshot)')] : [] };
    }
  } catch (e) { /* next */ }
  try {
    const a = M ? answer(q, M, R(), NAMES) : null;
    if (a && a.text) return { text: a.text, how: 'From your records', sources: a.sources };
  } catch (e) { /* Claude */ }
  return null;
}

function hubFacts(max) { return HUBS.slice(0, max || 5000); }
function context() {
  const h = snapAgeH();
  return `${RULES}\n\nYou are answering inside JARVIS Deep, the owner's Claude-app page, for big questions and strategy. The data below is a SNAPSHOT `
    + `${h == null ? '' : `taken ${h < 1 ? 'under an hour' : Math.round(h) + ' hours'} ago`}: say so when the age matters. If he wants something fixed or built, `
    + 'tell him to tap "Send to Claude Code" under your answer (Claude Code is his builder; it handles fixes, and live-money, sizing or strategy changes still need his own yes).\n\n'
    + packet(M, R(), NAMES) + (hubFacts(5000) ? '\n\nData hubs:\n' + hubFacts(5000) : '');
}
function tools() {
  const T = [
    { name: 'olympus_records', description: 'The latest Olympus facts in this snapshot: bots, accounts, trades, money, the week, decisions, with sources and age.', execute: () => packet(M, R(), NAMES) },
    { name: 'records_answer', description: 'Answer a narrow question (bot status, payouts, accounts, money, calendar, decisions, what needs attention) straight from the records.',
      inputSchema: { type: 'object', properties: { question: { type: 'string' } }, required: ['question'] },
      execute: (i) => { const r = M ? answer(String(i && i.question || ''), M, R(), NAMES) : null; return r ? r.text + ' (sources: ' + r.sources.join('; ') + ')' : 'The records do not answer that directly.'; } },
  ];
  if (KNOW.length) {
    T.push({ name: 'search_olympus_docs', description: `Search the owner's Olympus docs (${new Set(KNOW.map((k) => k.d)).size} docs: live state, strategy, tested-and-rejected ideas, account and payout rules, plans, the agency, how each screen works). Returns doc path, heading and a snippet.`,
      inputSchema: { type: 'object', properties: { query: { type: 'string', description: 'keywords, e.g. "payout 25K minimum"' } }, required: ['query'] },
      execute: (i) => { const r = searchKnow(String(i && i.query || ''), KNOW, 6); return r.length ? r : 'Nothing in the docs matches; try other words.'; } });
    T.push({ name: 'read_olympus_doc', description: 'Read one doc section in full (up to 6,000 characters). Pass a doc path from search_olympus_docs and optionally part of a heading.',
      inputSchema: { type: 'object', properties: { doc: { type: 'string' }, heading: { type: 'string' } }, required: ['doc'] },
      execute: (i) => readKnow(String(i && i.doc || ''), String(i && i.heading || ''), KNOW) });
  }
  if (fixit && typeof fixit.diagnose === 'function') {
    T.push({ name: 'check_bots', description: 'Run the same checks as the bot light: is the PC heard, NinjaTrader open, every account listed and armed, the 7-day clocks. Returns findings and plain fix steps.',
      execute: async () => { const d = await fixit.diagnose('check everything'); return d ? String(d.text || JSON.stringify(d)).slice(0, 4000) : 'No result.'; } });
  }
  if (connect && typeof connect.ask === 'function') {
    T.push({ name: 'data_hub', description: 'Ask the Olympus data hubs one short question (gamma, liquidity, order flow, intermarket, twin days, edge, news, earnings, rates, before the bell, the Scout crawler memory, the money plan, the 7-day clocks).',
      inputSchema: { type: 'object', properties: { question: { type: 'string' } }, required: ['question'] },
      execute: async (i) => { const r = await connect.ask(String(i && i.question || '')); return r && r.text && !r.private ? r.text + (r.from ? ' (from ' + r.from + ')' : '') : 'No hub answers that.'; } });
  }
  return T;
}
const WHY = {
  not_granted: 'You have not allowed JARVIS Deep to use Claude. Answers from your records still work.',
  sampling_disabled: 'Claude is not available on this account.',
  rate_limited: 'Claude is busy or your plan has reached its limit. Try again in a few minutes.',
  session_expired: 'Sign in to Claude again, then ask again.',
  refused: 'Claude declined that one. Ask it another way.',
  empty_completion: 'Claude gave no answer. Ask for less at a time.',
  prompt_too_large: 'That is too much at once. Ask a shorter question.',
  tools_unavailable: 'Claude cannot use the docs search in this view.',
  cancelled: 'Stopped.',
};
async function think(q, opt) {
  thinking(true, opt.deep ? 'Thinking deeply…' : 'Thinking…');
  show(q, 'Thinking…', opt.deep ? 'Claude · deep' : 'Claude', []);
  $('speak').hidden = true; $('copy').hidden = true; $('deeper').hidden = true;
  ctl = new AbortController();
  try {
    const lim = await sample.limits().catch(() => null);
    const tiers = lim && Array.isArray(lim.modelTiers) ? lim.modelTiers : ['default', 'complex', 'quick'];
    const o = { signal: ctl.signal, onText: ({ text: t }) => text($('aa'), t) };
    if (opt.deep && tiers.includes('complex')) o.modelTier = 'complex';
    if (lim && lim.tools) o.tools = tools().slice(0, (lim.tools && lim.tools.maxCount) || 6);
    else o.cache = false;
    const input = [{ role: 'user', content: context() }, ...turns.slice(-6), { role: 'user', content: q }];
    const { text: t, truncated } = await sample(input, o);
    turns.push({ role: 'user', content: q }, { role: 'assistant', content: t });
    while (turns.length > 6) turns.shift();
    lastA = t; remember(q, t, opt.deep ? 'Claude · deep' : 'Claude');
    thinking(false);
    show(q, t + (truncated ? '\n\n(Cut short: ask for less at a time.)' : ''), opt.deep ? 'Claude · deep' : 'Claude',
      [`Claude, from your Olympus snapshot${KNOW.length ? ' and docs' : ''}`, SNAP ? etWhen(SNAP.t) : '']);
    if (opt.voice) speak(t);
  } catch (e) {
    thinking(false);
    const code = e && e.code;
    if (code === 'not_granted' || code === 'sampling_disabled') { sample = null; thinking(false); }
    const keep = code !== 'refused' && e && e.text ? e.text + '\n\n' : '';
    show(q, keep + (WHY[code] || 'Claude could not answer that one. Try again.'), 'Claude', []);
  }
}

/* ------------------------------------------------------------------ voice: Claude's voice and dictation (Claude app only) */
function stopVoice() { try { if (tts) tts.stop(); } catch (e) { /* ignore */ } }
async function speak(t) {
  if (!tts || !t) return;
  try { await tts.speak(String(t).slice(0, 2000)); } catch (e) { if (e && e.code === 'not_granted') { tts = null; $('speak').hidden = true; } }
}
let dictOn = false, dictText = '';
function micClick() {
  if (!dict) return;
  if (dictOn) { dict.stop().catch(() => {}); return; }
  stopVoice(); dictText = ''; dictOn = true; $('mic').setAttribute('aria-pressed', 'true'); status('busy', 'Listening…');
  dict.start().catch((e) => {
    dictOn = false; $('mic').setAttribute('aria-pressed', 'false'); thinking(false);
    if (e && (e.code === 'not_granted' || e.code === 'unavailable')) { $('mic').hidden = true; }
  });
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
  let r = { ok: false, code: 'not_set' };
  if (CFG.session) r = await tryTool('send_message', { session_id: CFG.session, message: t.slice(0, 60000) });
  /* a refused send (policy, not offered, the session gone) never ran: the check-round task is the second road; an unclear outcome is not resent */
  if (!r.ok && CFG.trigger && ['not_set', 'blocked_by_policy', 'tool_error', 'bad_request', 'server_not_found'].includes(r.code)) {
    r = await tryTool('fire_trigger', { trigger_id: CFG.trigger, text: t.slice(0, 60000) });
    if (r.ok) { text($('cmsg'), 'Sent: the check round started now with your request. Claude Code answers in its chat.'); return; }
  } else if (r.ok) { text($('cmsg'), 'Sent to your Claude Code session. It picks it up at its next turn and answers there.'); return; }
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
    b.type = 'button'; b.textContent = h.q; s.textContent = `${h.how || ''} · ${String(h.a || '').slice(0, 160)}`;
    b.onclick = () => { lastQ = h.q; lastA = h.a; show(h.q, h.a, h.how || 'Earlier', []); $('ans').scrollIntoView({ block: 'nearest' }); };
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
$('f').addEventListener('submit', (e) => { e.preventDefault(); ask($('q').value); });
$('q').addEventListener('keydown', (e) => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); ask($('q').value); } });
$('chips').addEventListener('click', (e) => { const b = e.target.closest('button[data-q]'); if (b) ask(b.dataset.q, { deep: b.dataset.deep === '1' }); });
$('stop').onclick = () => { try { if (ctl) ctl.abort(); } catch (e) { /* ignore */ } };
$('speak').onclick = () => speak(lastA);
$('deeper').onclick = () => ask(lastQ, { deep: true });
$('copy').onclick = async () => { try { await navigator.clipboard.writeText(lastA); text($('ahow'), 'Copied'); } catch (e) { /* not allowed */ } };
$('send').onclick = () => openConfirm();
$('refresh').onclick = () => openConfirm(`Refresh JARVIS Deep: rebuild its data snapshot (python tools/jarvis_deep.py) and republish it to the same artifact. Sent from JARVIS Deep, ${etWhen(Date.now() / 1000)}.`);
$('csend').onclick = send;
$('ccancel').onclick = () => { $('confirm').hidden = true; };
$('mic').onclick = micClick;
$('forget').onclick = () => { try { localStorage.removeItem(HIST_KEY); } catch (e) { /* ignore */ } hist(); };
$('newt').onclick = () => { turns.length = 0; $('ans').hidden = true; $('q').focus(); };

/* ------------------------------------------------------------------ the Claude app's capabilities (absent in a plain browser) */
status('busy', 'Starting…');
boot().then(() => thinking(false));
const use = (n) => (window.claude && typeof window.claude.use === 'function' ? window.claude.use(n).catch(() => null) : Promise.resolve(null));
use('sample').then((s) => { sample = s; if (!busy) thinking(false); });
use('tts').then((t) => { tts = t; if (t && lastA) $('speak').hidden = false; });
use('dictation').then((d) => {
  if (!d) return; dict = d; $('mic').hidden = false;
  d.onPartial(({ text: t }) => { if (dictOn) $('q').value = (dictText + ' ' + t).trim(); });
  d.onFinal(({ text: t }) => { if (dictOn) { dictText = (dictText + ' ' + t).trim(); $('q').value = dictText; } });
  d.onState(({ state }) => {
    if (state !== 'idle' || !dictOn) return;
    dictOn = false; $('mic').setAttribute('aria-pressed', 'false'); thinking(false);
    if (dictText) ask(dictText, { voice: true });
  });
});
use('mcp').then((m) => { mcp = m; });
setInterval(drawAge, 60000);
window.JARVIS_DEEP = { ask, get model() { return M; }, get know() { return KNOW.length; } };
