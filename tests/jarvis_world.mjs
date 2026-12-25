// The world the JARVIS bank runs in (tests/test_jarvis_bank.mjs): the REAL modules of tools/web_public/jarvis/ in node, with
//   - this repo's published files served as the site (a file can be missing, old or changed for one question)
//   - a phone's storage filled with made-up PRIVATE markers, so a leak is a plain text search
//   - a scripted fake AI (Groq / OpenRouter, Gemini, Anthropic formats, streamed or not) and a recorder of every outside request
//   - a fixed clock: 3 PM New York on the day the published plan was built. Nothing ever leaves the machine.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

export const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
export const WEB = path.join(ROOT, 'tools', 'web_public');
export const SITE = pathToFileURL(WEB + path.sep).href;
export const file = (p) => { try { return JSON.parse(fs.readFileSync(path.join(WEB, p), 'utf8')); } catch (_) { return null; } };

/* ---------------------------------------------------------------- the clock */
const RealDate = Date, realNow = Date.now.bind(Date);
const G0 = file('business/goals.json');
export const DAY = String((G0 && G0.updated) || '2026-12-25');
const utc15 = RealDate.parse(DAY + 'T15:00:00Z');
const etHour = (ms) => +new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', hour: '2-digit', hourCycle: 'h23' }).format(new RealDate(ms));
export const NOW = utc15 + (15 - etHour(utc15)) * 3600e3;
const T0 = realNow();
let skew = NOW - T0;
globalThis.Date = class Date extends RealDate {
  constructor(...a) { if (a.length) super(...a); else super(realNow() + skew); }
  static now() { return realNow() + skew; }
};
export const jump = (ms) => { skew += ms; };                 // the site files are kept for a minute or five: a changed file needs a later clock

/* ---------------------------------------------------------------- the phone's storage, with private markers */
const D = (n) => new RealDate(NOW + n * 864e5).toISOString().slice(0, 10);
export const SECRET = {                                       // none of these may ever appear in a request
  shift: 'Shiftplace Quillmarsh', bill: 'Billco Vantrell', billUsd: '187.43', date: 'Birthday of Oriel', note: 'Locker code 7741 Zephrane', event: 'Dentist Marlowick', spot: 'Blue tin Wexcombe', key: 'gsk_TESTKEYbank0000',
};
export function phone(over) {
  const personal = { v: 1, kind: 'olympus-personal', updated: NOW - 36e5,
    shifts: [{ id: 's1', kind: 'once', days: [], date: D(1), start: '09:00', end: '17:00', place: SECRET.shift }],
    bills: [{ id: 'b1', name: SECRET.bill, amount: +SECRET.billUsd, due: D(3), every: 'month', autopay: false }],
    dates: [{ id: 'd1', name: SECRET.date, date: D(5), kind: 'Birthday', yearly: true }],
    notes: [{ id: 'n1', text: SECRET.note, pin: true, at: NOW - 36e5 }], spots: [{ id: 'p1', what: 'Passport', where: SECRET.spot }] };
  const base = {
    'ren.personal.v1': personal,
    'ren.personal.google.events': { at: NOW - 6e5, events: [{ t: SECRET.event, s: D(1) + 'T14:00:00-05:00', e: D(1) + 'T15:00:00-05:00', ad: false }] },
    'ren.personal.google.counts': { at: NOW - 6e5, unread: 7 },
    'ren.planner.tasks': [{ id: 't1', text: 'Call the roofer lead', done: false, due: DAY }, { id: 't2', text: 'Send invoice to Harbor Cafe', done: false, due: D(1) }],
  };
  const m = new Map(Object.entries({ ...base, ...(over || {}) }).filter(([, v]) => v != null).map(([k, v]) => [k, typeof v === 'string' ? v : JSON.stringify(v)]));
  return { getItem: (k) => (m.has(k) ? m.get(k) : null), setItem: (k, v) => m.set(String(k), String(v)), removeItem: (k) => m.delete(k), clear: () => m.clear(), key: (i) => [...m.keys()][i] ?? null, get length() { return m.size; }, map: m };
}
export const useStorage = (s) => Object.defineProperty(globalThis, 'localStorage', { value: s, configurable: true, writable: true });

/* ---------------------------------------------------------------- the network */
export const net = { over: {}, down: false, ai: null, req: [], miss: [] };
const AI = /api\.groq\.com|generativelanguage\.googleapis\.com|openrouter\.ai|api\.anthropic\.com/;
const resp = (status, body, type) => new Response(typeof body === 'string' ? body : JSON.stringify(body), { status, headers: { 'content-type': type || 'application/json' } });
const provider = (u) => (/groq/.test(u) ? 'groq' : /googleapis/.test(u) ? 'gemini' : /openrouter/.test(u) ? 'openrouter' : 'anthropic');
const lastUser = (b) => { const a = (b && (b.messages || b.contents)) || []; for (let i = a.length - 1; i >= 0; i--) if (a[i].role === 'user') { const c = a[i].content ?? a[i].parts; return typeof c === 'string' ? c : JSON.stringify(c); } return ''; };
/** one AI step ({ text } | { call: name, args } | { status }) in the provider's own format, streamed when the request asked for it */
function aiReply(p, url, body, step) {
  const s = step || { text: 'OK.' };
  if (s.status) return resp(s.status, { error: { message: s.status === 429 ? 'Rate limit reached' : 'error', type: 'x' } });
  if (s.raw != null) return resp(200, s.raw);
  const args = s.args || {}, stream = !!(body && body.stream) || /streamGenerateContent/.test(url);
  if (p === 'anthropic') {
    const content = s.call ? [{ type: 'tool_use', id: 'tu_' + net.req.length, name: s.call, input: args }] : [{ type: 'text', text: s.text }], stop = s.call ? 'tool_use' : 'end_turn';
    if (!stream) return resp(200, { id: 'm', type: 'message', role: 'assistant', content, stop_reason: stop, usage: { input_tokens: 900, output_tokens: 40 } });
    const ev = [{ type: 'message_start', message: { id: 'm', role: 'assistant', content: [], usage: { input_tokens: 900 } } }];
    ev.push({ type: 'content_block_start', index: 0, content_block: s.call ? { type: 'tool_use', id: content[0].id, name: s.call, input: {} } : { type: 'text', text: '' } });
    ev.push({ type: 'content_block_delta', index: 0, delta: s.call ? { type: 'input_json_delta', partial_json: JSON.stringify(args) } : { type: 'text_delta', text: s.text } });
    ev.push({ type: 'content_block_stop', index: 0 }, { type: 'message_delta', delta: { stop_reason: stop }, usage: { output_tokens: 40 } }, { type: 'message_stop' });
    return resp(200, ev.map((e) => `event: ${e.type}\ndata: ${JSON.stringify(e)}\n\n`).join(''), 'text/event-stream');
  }
  if (p === 'gemini') {
    const j = { candidates: [{ content: { role: 'model', parts: [s.call ? { functionCall: { name: s.call, args } } : { text: s.text }] }, finishReason: 'STOP' }], usageMetadata: { promptTokenCount: 900, candidatesTokenCount: 40, totalTokenCount: 940 } };
    return stream ? resp(200, `data: ${JSON.stringify(j)}\n\n`, 'text/event-stream') : resp(200, j);
  }
  const tc = s.call ? [{ index: 0, id: 'call_' + net.req.length, type: 'function', function: { name: s.call, arguments: JSON.stringify(args) } }] : undefined, fin = s.call ? 'tool_calls' : 'stop';
  if (!stream) return resp(200, { id: 'c', choices: [{ index: 0, message: { role: 'assistant', content: s.call ? null : s.text, tool_calls: tc }, finish_reason: fin }], usage: { prompt_tokens: 900, completion_tokens: 40, total_tokens: 940 } });
  const ch = [{ choices: [{ index: 0, delta: { role: 'assistant', content: s.call ? null : s.text, tool_calls: tc }, finish_reason: null }] }, { choices: [{ index: 0, delta: {}, finish_reason: fin }], usage: { prompt_tokens: 900, completion_tokens: 40, total_tokens: 940 } }];
  return resp(200, ch.map((c) => `data: ${JSON.stringify(c)}\n\n`).join('') + 'data: [DONE]\n\n', 'text/event-stream');
}
export async function fakeFetch(input, init) {
  const url = String(input && input.url ? input.url : input), o = init || {};
  if (net.down) { if (!url.startsWith('file:')) net.req.push({ url, down: true, body: String(o.body || '') }); throw new TypeError('Failed to fetch'); }
  if (AI.test(url)) {
    let body = null; try { body = JSON.parse(o.body); } catch (_) { body = null; }
    const p = provider(url), n = net.req.filter((r) => r.ai).length;
    net.req.push({ url, ai: p, body: String(o.body || ''), headers: JSON.stringify(o.headers || {}) });
    const f = net.ai, step = typeof f === 'function' ? f({ n, provider: p, body, last: lastUser(body) }) : Array.isArray(f) ? f[Math.min(n, f.length - 1)] : f;
    return aiReply(p, url, body, step);
  }
  let rel = null;
  if (url.startsWith(SITE)) rel = decodeURIComponent(url.slice(SITE.length).split(/[?#]/)[0]);
  else if (!/^[a-z]+:/i.test(url)) rel = path.posix.normalize('jarvis/' + url.split(/[?#]/)[0]).replace(/^(\.\.\/)+/, '');
  if (rel != null) {
    if (rel in net.over) { const v = net.over[rel]; return v == null ? resp(404, 'not found', 'text/plain') : resp(200, v); }
    const f = path.join(WEB, rel);
    if (f.startsWith(WEB) && fs.existsSync(f) && fs.statSync(f).isFile()) return resp(200, fs.readFileSync(f, 'utf8'));
    net.miss.push(rel); return resp(404, 'not found', 'text/plain');
  }
  net.req.push({ url, body: String(o.body || ''), headers: JSON.stringify(o.headers || {}) });     // another host: recorded, answered by a scripted page or 'no signal'
  if (net.web) { const w = net.web(url); if (w != null)
    return typeof w === 'string' ? resp(200, w, 'text/html') : resp(200, w); }
  if (/wikipedia\.org|wiktionary\.org/.test(url)) return resp(404, { type: 'not_found', title: 'Not found.' });
  throw new TypeError('Failed to fetch');
}
globalThis.fetch = fakeFetch;

/* ---------------------------------------------------------------- one JARVIS */
useStorage(phone());
export const C = await import(pathToFileURL(path.join(WEB, 'jarvis', 'chain.js')).href);
const load = (p) => import(pathToFileURL(path.join(WEB, p)).href).catch(() => null);
/* the page gives brain.js its published-file skills by itself in a browser (location + fetch); in node they are built the same way here */
async function pageSkills(storage) {
  const [K, JD] = await Promise.all([load('jarvis/skills.js'), load('jarvis/jdata.js')]);
  if (!K || !JD) return undefined;
  const lazy = (n) => { let p = null; return () => (p = p || Promise.resolve(file('jarvis/' + n)).catch(() => null)); };
  try {
    return K.createSkills({ getSources: async () => { const S = await JD.loadSources({ fetch: fakeFetch, now: () => Date.now(), base: SITE + 'jarvis/' }); try { Object.assign(S, JD.readLocal(storage)); } catch (_) { /* none */ } return S; },
      apps: () => [], storage, now: () => Date.now(), getIndex: lazy('search-index.json'), getFacts: lazy('strategy-facts.json'),
      env: { navigate: () => {}, copy: async () => true, download() {}, briefing: async () => ({ text: '' }) } });
  } catch (_) { return undefined; }
}
/* the page's own globals (renaissance/more.html loads these before JARVIS): the PC feed, the bot light, the names, the live model */
import { createRequire } from 'node:module';
const rq = createRequire(import.meta.url);
const BL = rq(path.join(WEB, 'renaissance', 'botlight.js'));
globalThis.window = { PC_FEED: rq(path.join(WEB, 'pc_feed.js')), BOTLIGHT: BL, OLYMPUS_NAMES: { bot: 'Zlarior', agency: 'Mercury', me: '' }, addEventListener() {}, removeEventListener() {}, dispatchEvent() { return true; } };
Object.defineProperty(globalThis.window, 'localStorage', { get: () => globalThis.localStorage });
{ const R = await import(pathToFileURL(path.join(WEB, 'renaissance', 'ren-live.js')).href + '?v=d16'); globalThis.window.REN = R; const raw = await R.load(); R.last.raw = raw; R.last.m = R.model(raw, Date.now() / 1000); }
/* the finder by meaning: with the model's files (tests/jarvis_model.mjs says where) the real model runs here, the same code as on the phone; else the word index */
import { modelHere } from './jarvis_model.mjs';
let MO = null; const meaningOpts = () => (MO = MO || modelHere().then((m) => (m ? { embed: m.embed } : {})));
export async function newJarvis(opt) {
  const x = opt || {}, st = phone(x.storage); useStorage(st);
  if (x.key) st.setItem('jarvis.smart', JSON.stringify({ on: true, provider: x.provider || 'groq', keys: { [x.provider || 'groq']: SECRET.key, ...(x.keys || {}) } }));
  const sk = x.skills === false ? undefined : await pageSkills(st);
  const J = C.createJarvis({ storage: st, meaningOpts: await meaningOpts(), onJudge: x.onJudge, fixitOpts: { botlight: BL }, brainOpts: sk ? { skills: sk } : {} });
  await J.ready; if (J.meaningReady) { const M = await J.meaningReady(); if (M) await M.fill(); }
  return { J, st };
}
