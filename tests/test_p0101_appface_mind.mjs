/* JARVIS Deep, the mind of today behind the seam (2027-01-01): tools/jarvis_deep/face/mind-now.js bundled the way the build does it and run in
 * node with a scripted Claude, connector and database. All names and numbers in the data are invented. No network, no browser.
 *   node tests/test_p0101_appface_mind.mjs        (~5 s; esbuild through npx) */
import { mkdtempSync, mkdirSync, readFileSync, writeFileSync, existsSync, rmSync } from 'node:fs';
import { execFileSync } from 'node:child_process';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
const ROOT = path.dirname(path.dirname(fileURLToPath(import.meta.url))), SRC = path.join(ROOT, 'tools/jarvis_deep'), WEB = path.join(ROOT, 'tools/web_public'), T = mkdtempSync(path.join(tmpdir(), 'jmind-'));
let n = 0, bad = 0; const ok = (name, c, got) => { n++; if (c) console.log('[PASS]', name); else { bad++; console.log('[FAIL]', name, got === undefined ? '' : JSON.stringify(got).slice(0, 700)); } };
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
async function until(f, ms) { const t = Date.now(); while (Date.now() - t < (ms || 4000)) { if (f()) return true; await wait(5); } return false; }
const end = () => { try { rmSync(T, { recursive: true, force: true }); } catch (e) { /* temp */ } console.log(`${n - bad}/${n} passed`); process.exit(bad ? 1 : 0); };
setTimeout(() => { ok('finished in time', false); end(); }, 55000).unref();
process.on('unhandledRejection', (e) => { ok('no promise is left to fail alone', false, String((e && (e.stack || e.code)) || e)); });

/* ---------------- the modules as the build lays them out: <root>/deep/** beside the site's own folders, ?v= tags off */
const seen = new Set();
function copy(rel, text) {
  if (seen.has(rel)) return; seen.add(rel);
  let t = text != null ? text : readFileSync(rel.startsWith('deep/') ? path.join(SRC, rel.slice(5)) : path.join(WEB, rel), 'utf8');
  t = t.replace(/((?:from\s*|import\s*\(\s*|import\s+)['"][^'"?]+)\?v=[^'"]*(['"])/g, '$1$2');
  if (rel === 'renaissance/ren-live.js') t = t.replace(/ {2}run\(\); setInterval\([\s\S]*?\n {2}document\.addEventListener\('visibilitychange'[^\n]*\n/, '');
  mkdirSync(path.dirname(path.join(T, rel)), { recursive: true }); writeFileSync(path.join(T, rel), t);
  for (const m of t.matchAll(/(?:\bfrom\s*|\bimport\s*\(\s*|\bimport\s+)(['"])(\.{1,2}\/[^'"]+?)\1/g)) { const d = path.posix.normalize(path.posix.join(path.posix.dirname(rel), m[2].split('?')[0])); if (d !== 'deep/mods.js' && existsSync(d.startsWith('deep/') ? path.join(SRC, d.slice(5)) : path.join(WEB, d))) copy(d); }
}
copy('deep/mods.js', "import * as C_ from '../jarvis/connect.js';\nexport const CONNECT = C_;\nimport * as F_ from '../jarvis/fixit.js';\nexport const FIXIT = F_;\n");
copy('deep/face/mind-now.js');
execFileSync('npx', ['--yes', 'esbuild@0.24.0', path.join(T, 'deep/face/mind-now.js'), '--bundle', '--format=esm', '--target=es2020', `--outfile=${path.join(T, 'mind.mjs')}`, '--log-level=warning'], { cwd: T, stdio: ['ignore', 'inherit', 'inherit'] });
const kept = {}, LS = { getItem: (k) => (k in kept ? kept[k] : null), setItem: (k, v) => { kept[k] = String(v); }, removeItem: (k) => { delete kept[k]; } };
globalThis.window = globalThis; Object.defineProperty(globalThis, 'localStorage', { value: LS, configurable: true });
globalThis.document = { hidden: true, documentElement: { hasAttribute: () => false }, addEventListener() {}, querySelectorAll: () => [] };
let net = 0; globalThis.fetch = async () => { net++; throw new Error('no network'); };
const { createMind, about, codeOrder, week } = await import(pathToFileURL(path.join(T, 'mind.mjs')).href);

/* ---------------- invented data */
const now = Math.floor(Date.now() / 1000), et = (ms) => new Intl.DateTimeFormat('en-CA', { timeZone: 'America/New_York' }).format(new Date(ms)), TODAY = et(Date.now()), SOON = et(Date.now() + 2 * 864e5);
const board = { kind: 'olympus-board', accounts: [{ key: 'zlarior', name: 'Zlarior', plan: 'Builder 50K', stage: 'eval', status: 'active', balance: 50777, room: 1234.5, floor: 49542.5, to_pass: 2223, src: 'PC last report', src_t: now - 7200 },
  { key: 'atlas', name: 'ATLAS', plan: '25K', stage: 'funded', status: 'active', balance: 25333, room: 456.7, floor: 24876.3, to_pass: 0, src: 'PC last report', src_t: now - 7200 }] };
const NEWS = { events: [{ date: SOON, time: '08:30', title: 'Invented jobs report', impact: 'high', country: 'USD' }] };
const FILES = () => ({
  'snapshot.json': { t: now - 3600, raw: { home: null, lite: null, money: null, dec: { items: [{ id: 'd1', question: 'Paint the shed blue?', status: 'open' }] }, news: NEWS, off: null, board, bars: [] } },
  'data/index.json': { t: now - 3600, dashboards: [{ id: 'mffu', room: 'trading', t: 'MFFU center', d: 'Every prop account', url: 'https://x.test/renaissance/mffu.html', files: ['board/board.json'], live: true }],
    files: { 'board/board.json': { src: 'data/board.json', t: now - 2 * 86400 }, 'nq/hubs/events.json': { src: 'data/events.json', t: now }, 'nq/news_week.json': { src: 'data/news.json', t: now }, 'kalshi/cloud_paper.json': { src: 'data/kx.json', t: now } } },
  'data/board.json': board, 'data/news.json': NEWS,
  'data/events.json': { events: [{ date: SOON, time: '10:00', title: 'x', impact: 'medium', lines: [{ t: 'Invented index', f: '51', p: '49' }] }, { date: SOON, time: '11:00', title: 'small', impact: 'low' }, { date: '2001-01-01', time: '11:00', title: 'old', impact: 'high' }] },
  'data/kx.json': { live_legs: { bets: 8, net_usd: 2.5, risked_usd: 10 }, rows: [{ day: '2001-01-01', live_leg: true, pnl: 2.5, risk: 10 }] },
  'know.json': [{ d: 'docs/RULES.md', h: 'Payouts', x: 'An invented rule.' }], 'data/find.json': [{ d: 'board/board.json', h: 'accounts[1]', x: 'name: ATLAS; room: 456.7' }] });
/* a scripted Claude: every turn { tools, text, fail, hang } */
function claude(script, lim) {
  const calls = []; let i = 0;
  const go = async (input, o, json) => {
    o = o || {}; const c = { input, o, all: JSON.stringify(input) }; calls.push(c); const S = script[Math.min(i++, script.length - 1)] || { text: 'ok' };
    if (S.hang) await new Promise((_, no) => { if (o.signal) o.signal.addEventListener('abort', () => no({ code: 'cancelled' })); });
    if (S.deaf) await wait(150);                                       // a call that does not hear the stop
    if (S.fail) throw { code: S.fail, message: 'x' };
    for (const [name, inp] of S.tools || []) { const t = (o.tools || []).find((x) => x.name === name); if (t) await t.execute(inp, {}).catch(() => {}); }
    if (json) return S.json; if (o.onText) { o.onText({ text: S.text.slice(0, 12) }); o.onText({ text: S.text }); }
    return { text: S.text, truncated: !!S.cut, modelTierApplied: 'default', ...(o.webSearch ? { sources: S.sources || [] } : {}) };
  };
  const f = (a, o) => go(a, o, false); f.json = (a, o) => go(a, o, true); f.limits = async () => ({ modelTiers: ['default', 'complex', 'quick'], tools: { maxCount: 16 }, webSearch: { maxSearches: 5 }, images: { maxCount: 3 }, ...lim }); f.calls = calls; return f;
}
function database() {
  const D = new Map(); let k = 0; const at = [];
  return { D, at, collection: (p) => { at.push(p); return { get: async () => ({ docs: [...D].map(([id, d]) => ({ id, exists: true, data: () => Object.freeze({ ...d }) })) }), add: async (d) => { const id = 'm' + k++; D.set(id, d); return { id }; }, doc: (id) => ({ delete: async () => { D.delete(id); }, update: async (d) => { D.set(id, { ...D.get(id), ...d }); } }) }; } };
}
function connector(o) {
  o = o || {}; const log = [], S = [{ server: 'Claude Code Remote', authStatus: 'connected', tools: ['fire_trigger'] }, { server: 'Gmail', authStatus: 'connected', tools: ['search_threads', 'get_thread', 'create_draft'] }].map((x) => ({ ...x, tools: x.tools.map((name) => ({ name })) }));
  return { log, listTools: async (s) => ({ servers: S.filter((x) => !s || x.server === s) }), describeTool: async (s, t) => ({ name: t, inputSchema: t === 'create_draft' ? { type: 'object', properties: { to: { type: 'array' }, subject: { type: 'string' }, body: { type: 'string' } } } : { type: 'object', properties: { query: { type: 'string' } } } }),
    callTool: async (s, t, i) => { log.push([s, t, i]); if (o.fail && t === 'fire_trigger') throw { code: o.fail }; return { content: [{ type: 'text', text: 'Mail from the invented baker.' }] }; } };
}
async function mind(o) {
  o = o || {}; const files = o.files || FILES(), L = { panels: 0, asked: [], said: [], status: [] }, caps = { sample: o.sample || null, mcp: o.mcp || null, db: o.db || null, user: o.db ? { id: async () => 'u1' } : null };
  const m = await createMind({ use: async (k) => caps[k] || null, cfg: { trigger: 'trig_test', built: now, site: 'https://x.test' }, getJSON: o.getJSON || (async (p) => files[p] || null),
    ui: { confirm: async (c) => { L.asked.push(c); return typeof o.yes === 'function' ? o.yes(c) : o.yes ? c.text : false; }, status: (w) => L.status.push(w), panels: () => { L.panels++; }, say: (t) => L.said.push(t) } });
  m.L = L; return m;
}
const clear = () => { for (const k of Object.keys(kept)) delete kept[k]; };

/* ---------------- a. whose question is it */
const HIS = ['brief me', 'how did we do yesterday', 'so how are we', 'how are my accounts', 'how much room has atlas', 'are the bots on', 'is the pc on', 'what needs me today', 'what should I do today', 'when is the first payout', 'any news this week', "what's on the calendar", 'what is NQ at', 'when is the next Fed meeting', 'how is gamma today',
  'did we trade today', 'how much have I spent', 'when do I work tomorrow', 'any unread emails', "what's wrong with the bots", 'is everything ok', 'arm atlas', 'what are the odds zlarior passes', 'which account is closest to passing', 'what did the spiders find', 'How much room is left?', 'accounts', 'where do I stand with my payouts'];
const NEVER_ALONE = ['How much does the 50K need to pass?', 'how much did I make today', 'when did the pc last report', 'how far to pass', 'is trading paused?', 'why is the light amber', 'how does lit work', 'how many micros fit on a Builder 25K', 'how much left to pass the 25k', 'what are the agents working on', 'how many losses can the 50k take', 'how much can I withdraw', 'what is the 10 year at'],
  WORLD = ['what is the capital of Australia', 'how do I boil an egg', 'who won the 1998 world cup', 'how do I learn Spanish', "how many legs does a horse have", 'how can I lower the risk of heart disease', 'what was the medieval period', 'how does a washing machine work', 'what did the president do today',
  "what's the weather today", 'who was atlas in greek mythology', 'how big is the moon', 'what are gamma rays', 'which is the worst movie ever', 'brief history of Rome', 'what percent of the earth is water', 'how much does a nurse make', 'why is the sky blue', 'what is the population of Costa Rica', 'tell me a joke', 'Translate good morning into French', 'what is the problem with plastic', 'and how many people live in Peru', 'how much money does a nurse make', 'how do I write a birthday card', 'can you raise the size of the text'];
ok('a. his own questions are his', HIS.every((q) => about(q) === 'his'), HIS.filter((q) => about(q) !== 'his'));
ok('a. questions about the world are not', WORLD.every((q) => about(q) === 'world'), WORLD.filter((q) => about(q) !== 'world').map((q) => [q, about(q)]));
const OPEN = ['what should the agency offer dentists', 'how do prop firms make money', 'explain our payout rules', 'what does a funded account cost', 'should the strategy change', 'how did the lakers do yesterday', 'any news about Apple', 'what should I say to my boss about my shift', 'help me decide on a name'];
ok('a. in between: Claude with everything, never a ready line', OPEN.every((q) => about(q) === 'open'), OPEN.map((q) => [q, about(q)]));
ok('a. his own questions in other words are never taken for the world', NEVER_ALONE.every((q) => about(q) !== 'world'), NEVER_ALONE.filter((q) => about(q) === 'world'));
ok('a. the order for Claude Code is read right', codeOrder('Send this to Claude Code').last && codeOrder('please send it to claude.').last && codeOrder('refresh your data').refresh && codeOrder('Jarvis, tell Claude Code to fix the chart').text === 'fix the chart' && codeOrder('ask Claude Code to add a page.').text === 'add a page' && !codeOrder('what did Claude Code change') && !codeOrder('send an email to Claude'), ['Jarvis, tell Claude Code to fix the chart'].map(codeOrder));

/* ---------------- b. the shape of an answer with web sources; the world goes straight to Claude */
let S = claude([{ text: 'Canberra is the capital. About 41% of people do not know.', sources: [{ url: 'https://fact.test/a', title: 'Facts' }, { url: 'javascript:alert(1)', title: 'bad' }] }]), m = await mind({ sample: S }), words = [], steps = [];
let r = await m.ask('What is the capital of Australia?', { onWords: (t) => words.push(t), onStep: (s) => steps.push(s) });
ok('b. world: one call, web on, no tools, nothing of his in it', S.calls.length === 1 && S.calls[0].o.webSearch === true && !S.calls[0].o.tools && !/50,?777|ATLAS|Zlarior|RECORDS|MFFU/.test(S.calls[0].all), S.calls.map((c) => c.all.slice(0, 300)));
ok('b. the Reply shape: text, web source with https only, from, no error', r.text.startsWith('Canberra') && /41%/.test(r.text) && r.sources.length === 2 && r.sources[0].title === 'Facts' && r.sources[0].url === 'https://fact.test/a' && r.sources[1].url === '' && r.from === 'Web' && r.private === false && !r.error && Array.isArray(r.links) && Array.isArray(r.follow) && r.follow.length <= 2, r);
ok('b. onWords gets the whole answer so far; the steps and the small word arrive', words.length === 2 && words[1].startsWith(words[0]) && steps.some((x) => x.kind === 'web') && m.L.status.includes('Searching the web') && m.L.status.at(-1) === '', [words, steps, m.L.status]);
S.calls.length = 0; await m.ask('And how many people live there?'); await m.ask('What about New Zealand?'); ok('b. and the next one', S.calls.length === 2 && S.calls[1].o.webSearch && S.calls[1].input.length === 5 && !/50,?777/.test(S.calls[1].all), S.calls[1] && S.calls[1].all); S.calls.length = 1; ok('b. a second world question keeps the thread, still without his data', S.calls.length === 1 && S.calls[0].input.length === 3 && /Canberra/.test(S.calls[0].all) && !/50,?777/.test(S.calls[0].all), S.calls[0] && S.calls[0].all);
S = claude([{ tools: [['ask_web', { question: 'invented index release time' }]], text: 'WAITING' }, { text: 'It comes at ten.', sources: [{ url: 'https://news.test/x', title: 'News' }] }, { text: 'It comes at ten, and ATLAS is flat.' }]); m = await mind({ sample: S });
r = await m.ask('compare the invented index with my strategy'); ok('b. through the brain: web sources first, links only https, at most two next questions', r.from === 'Web' && r.sources[0].url === 'https://news.test/x' && r.follow.length <= 2 && r.links.every((l) => l.href.startsWith('https://')) && S.calls.length === 3, r);
S = claude([{ tools: [['read_dashboard', { dashboard: 'mffu' }]], text: 'ATLAS has $456.70 of room. You will win $9,999.' }, { text: 'ATLAS has $456.70 of room.' }]); m = await mind({ sample: S });
r = await m.ask('draw a chart of the room of atlas'); ok('b. numbers from nowhere are still checked; the source has its page, link and age', r.text === 'ATLAS has $456.70 of room.' && r.from === 'Claude' && r.sources[0].title === 'MFFU center' && r.sources[0].url === 'https://x.test/renaissance/mffu.html' && /2 days ago|48 h ago/.test(r.sources[0].age), r);

/* ---------------- c. his records, without Claude */
S = claude([{ text: 'FROM CLAUDE' }]); m = await mind({ sample: S }); clear();
r = await m.ask('how are my accounts'); ok('c. a question about his records is answered without Claude, with its source', S.calls.length === 0 && /50,777/.test(r.text) && r.from === 'Records' && r.sources.length > 0 && typeof r.sources[0].title === 'string', r);
ok('c. it is in the history as { q, a, from, t }', m.history().length === 1 && m.history()[0].q === 'how are my accounts' && m.history()[0].from === 'Records' && Math.abs(Date.now() - m.history()[0].t) < 60000);
let leak = []; for (const q of [...WORLD, ...OPEN, "when is Obama's birthday", 'how many legs do spiders have']) { const x = await m.ask(q); if (x.from === 'Records' || x.from === 'Fix-it' || !/FROM CLAUDE/.test(x.text)) leak.push([q, x.from, x.text || x.error]); } ok(`c. ${WORLD.length + OPEN.length + 2} other questions: none gets a records answer`, !leak.length, leak);
m.forgetHistory(); ok('c. the history can be forgotten', m.history().length === 0);
m = await mind({}); r = await m.ask('what should I do today'); const r0 = await m.ask('what is the capital of Australia'); ok('c. no Claude in this view: the records still answer, the world says why not', r.text && !r.error && m.ready === 'records' && r0.text === '' && r0.error.code === 'no_claude', [r, r0]);
S = claude([{ text: 'First.' }, { text: 'Second.' }]); m = await mind({ sample: S }); await m.ask('how are my accounts'); await m.ask('why is that'); ok('c. a question that points back at his records gets them, not the web', S.calls.length === 1 && /RECORDS/.test(S.calls[0].all) && /50,777/.test(S.calls[0].all) && !S.calls[0].o.webSearch);
m.newTopic(); await m.ask('should the strategy change'); ok('c. a new topic forgets the thread', !/how are my accounts/.test(S.calls.at(-1).all), S.calls.at(-1).all.slice(-400));

/* ---------------- d. failures, and the stop */
const bads = []; for (const [code, re] of [['rate_limited', /plan has reached its limit/], ['not_granted', /not allowed/], ['session_expired', /Sign in/], ['refused', /declined/], ['strange', /could not answer/]]) { const x = await (await mind({ sample: claude([{ fail: code }]) })).ask('should the strategy change'); if (!(x.text === '' && x.error.code === code && re.test(x.error.text))) bads.push([code, x]); }
ok('d. every failure comes back as { text: "", error: { code, text } }', !bads.length, bads);
m = await mind({ sample: claude([{ fail: 'not_granted' }]) }); await wait(5); const before = m.ready; await m.ask('why is the sky blue'); ok('d. Claude refused for good: ready falls back to the records', before === 'claude' && m.ready === 'records', [before, m.ready]);
S = claude([{ fail: 'web_search_unavailable' }, { text: 'Blue light scatters.' }]); m = await mind({ sample: S }); r = await m.ask('why is the sky blue'); ok('d. no web search in this view: asked once more without it', r.text === 'Blue light scatters.' && r.from === 'Claude' && !S.calls[1].o.webSearch && S.calls.length === 2, r);
S = claude([{ hang: true }]); m = await mind({ sample: S }); clear(); let ctl = new AbortController(), p = m.ask('why is the sky blue', { signal: ctl.signal }); await until(() => S.calls.length); ctl.abort(); r = await p; ok('d. the stop: error "cancelled", nothing kept', r.error.code === 'cancelled' && r.text === '' && !m.history().some((h) => /sky/.test(h.q)), r);
S = claude([{ deaf: true, text: 'late answer' }, { text: 'second answer' }]); m = await mind({ sample: S }); clear(); const late = []; p = m.ask('why is the sky blue', { onWords: (t) => late.push(t) }); await until(() => S.calls.length); const p2 = m.ask('why is the sea blue'), [x1, x2] = await Promise.all([p, p2]); await wait(220);
ok('d. a new question stops the running one; the late words of the first go nowhere', x1.error && x1.error.code === 'cancelled' && x2.text === 'second answer' && !late.length && m.history().length === 1, [x1, x2, late, m.history()]);
r = await m.ask('  '); ok('d. an empty question is no crash', r.error.code === 'empty');
const net0 = net; const m0 = await createMind({}); r = await m0.ask('how are my accounts'); ok('d. a face that gives nothing at all: still an answer that says so', r.error && !!r.error.text, r); net = net0;

/* ---------------- e. asked before the data is there */
let open; const gate = new Promise((ok2) => { open = ok2; }), F = FILES(), asked = []; let know = 0;
const t0 = Date.now(); m = await mind({ sample: claude([{ text: 'FROM CLAUDE' }]), getJSON: async (f) => { asked.push(f); if (f === 'know.json') { know++; return new Promise(() => {}); } await gate; return F[f] || null; } });
ok('e. createMind is back before any data', Date.now() - t0 < 500 && m.ready !== 'records' && m.panels().accounts === undefined); p = m.ask('how are my accounts'); await wait(60); let early = await Promise.race([p.then(() => 1), wait(10).then(() => 0)]); open(); r = await p;
ok('e. the question waits for the numbers and gets them, not for the docs', early === 0 && /50,777/.test(r.text) && know === 1, [early, r]);

/* ---------------- f. memory and to-dos */
let db = database(); S = claude([{ text: 'Noted.' }]); m = await mind({ sample: S, db }); clear(); r = await m.ask('Remember that I like invented tea');
ok('f. memory: kept under his own private path, no Claude, not in the history', r.from === 'Memory' && /invented tea/.test(r.text) && db.at.every((x) => x === 'data/users/u1') && m.memory.ok && m.memory.list()[0].text === 'I like invented tea' && S.calls.length === 0 && !m.history().length, r);
r = await m.ask('what do you remember'); ok('f. memory: shown', r.text === '- I like invented tea'); await m.ask('should the strategy change'); ok('f. memory: goes along with a question about him', /invented tea/.test(S.calls.at(-1).all)); await m.ask('why is the sky blue'); ok('f. memory: never into a web question', !/invented tea/.test(S.calls.at(-1).all));
r = await m.ask('my password is hunter2, remember that'); r = await m.ask('remember that my password is hunter2'); ok('f. memory: a password is refused', /do not keep/.test(r.text) && m.memory.list().length === 1, r);
let item = await m.panels().addTodo('Call the invented baker', { due: '2027-01-09', pri: 'A' }), P = m.panels(); ok('f. to-do: added, listed, and the memories do not show it', item.text === 'Call the invented baker' && P.todo.length === 1 && P.todo[0].due === '2027-01-09' && P.todo[0].pri === 'A' && P.todo[0].done === false && m.memory.list().length === 1 && [...db.D.values()].filter((d) => d.todo === 1).every((d) => !('text' in d)), [...db.D.values()]);
await wait(5); let told = m.L.panels; const two = await m.addTodo('Second one'), early2 = m.L.panels - told; await until(() => m.L.panels > told, 200); ok('f. to-do: the face is told only after it has the id (told earlier, it makes a second task)', two.id && early2 === 0 && m.L.panels > told, [early2, told, m.L.panels]); db.D.delete(two.id);
await P.todo[0].set(true); const m2 = await mind({ db }); await until(() => m2.panels().todo.length); ok('f. to-do: done is saved and comes back on the next visit; still no memory', m2.panels().todo[0].done === true && m2.memory.list().length === 1 && m2.memory.list()[0].text === 'I like invented tea', m2.panels().todo);
r = await m.ask('forget that I like invented tea'); ok('f. memory: forgotten on his order, the to-do stays', /Forgotten/.test(r.text) && m.memory.list().length === 0 && db.D.size === 1, r);
await m.ask('remember that one'); await m.memory.add('memory two'); r = await m.ask('forget everything'); ok('f. "forget everything" asks first; no = nothing is deleted', /Nothing was deleted/.test(r.text) && m.L.asked.length === 1 && /memory two/.test(m.L.asked[0].text) && m.memory.list().length === 2, [r, m.L.asked]); await m.memory.clear(); ok('f. the sheet: a refused memory is said, not thrown', (await m.memory.add('my password is hunter2')) === null && /do not keep/.test(m.L.said.join()) && (await m.memory.add('remember that tea is good')).text === 'tea is good'); await m.memory.clear(); ok('f. memory.clear leaves the to-dos', m.memory.list().length === 0 && db.D.size === 1);
let late2; m = await mind({ db, yes: () => new Promise((y) => { late2 = y; }) }); await m.memory.add('keep me'); let ct = new AbortController(), pf = m.ask('forget everything', { signal: ct.signal }); await until(() => late2); ct.abort(); await pf; late2('yes'); await wait(20); ok('f. stopped while he was asked: a late yes forgets nothing', m.memory.list().length === 1, m.memory.list()); await m.memory.clear();
m = await mind({}); item = await m.panels().addTodo('On this device'); await item.set(true); ok('f. no database: the to-dos stay on this device', JSON.parse(kept['jdeep.todo.list'])[0].title === 'On this device' && (await mind({})).panels().todo[0].done === true && !m.memory.ok, kept['jdeep.todo.list']); clear();

/* ---------------- g. Claude Code: his yes first */
let C = connector(); S = claude([{ text: 'Plain answer.' }]); m = await mind({ sample: S, mcp: C, yes: false }); await m.ask('should the strategy change'); r = await m.ask('send this to Claude Code');
ok('g. he sees the exact text first; "no" sends nothing', m.L.asked.length === 1 && /should the strategy change/.test(m.L.asked[0].text) && /Plain answer/.test(m.L.asked[0].text) && m.L.asked[0].edit === true && !C.log.length && r.text === 'Not sent.', [m.L.asked, C.log]);
C = connector(); m = await mind({ mcp: C, yes: (c) => c.text + ' EDITED' }); r = await m.ask('tell Claude Code to fix the chart'); ok('g. "yes" starts the check round once with the text he said yes to', C.log.length === 1 && C.log[0][1] === 'fire_trigger' && C.log[0][2].trigger_id === 'trig_test' && /fix the chart/.test(C.log[0][2].text) && /EDITED$/.test(C.log[0][2].text) && /^Sent/.test(r.text), [C.log, r]);
await m.request('refresh your data'); ok('g. the button does the same', C.log.length === 2 && /Refresh JARVIS Deep/.test(C.log[1][2].text) && m.L.asked.length === 2); r = await m.request(); ok('g. nothing asked yet: nothing to send', /nothing to send/.test(r.text) && C.log.length === 2);
for (const [code, re, copies] of [['server_unavailable', /Not sure it arrived/, false], ['needs_reauth', /Reconnect/, true]]) { C = connector({ fail: code }); m = await mind({ mcp: C, yes: true }); r = await m.ask('tell Claude Code to fix the chart'); ok(`g. ${code}: said as it is, one try`, re.test(r.text) && C.log.length === 1 && /fix the chart/.test(r.text) === copies, r); }
m = await mind({}); r = await m.ask('ask Claude Code to fix the chart'); ok('g. no connector: says so and gives the text to copy, nothing asked', /Copy this/.test(r.text) && /```[\s\S]*fix the chart[\s\S]*```/.test(r.text) && !m.L.asked.length, r);
C = connector(); let say; m = await mind({ mcp: C, yes: () => new Promise((y) => { say = y; }) }); ctl = new AbortController(); p = m.ask('tell Claude Code to fix the chart', { signal: ctl.signal }); await until(() => say); ctl.abort(); r = await p; say('fix the chart'); await wait(20); ok('g. stopped while he was asked: a late yes sends nothing', r.error.code === 'cancelled' && !C.log.length, C.log);

/* ---------------- h. his apps and a mail draft */
C = connector(); S = claude([{ tools: [['mail_search', { query: 'baker' }], ['mail_draft', { to: 'baker@x.test', subject: 'Bread', body: 'Two loaves.' }]], text: 'I wrote a draft for you to check.' }]); m = await mind({ sample: S, mcp: C, yes: (c) => c.text.replace('Two', 'Three') }); clear(); await until(() => m.apps().length);
ok('h. his apps are off until he allows them', m.apps().map((a) => [a.id, a.on].join()).join() === 'gmail,false' && !C.log.length); await m.apps()[0].toggle(); ok('h. toggle allows, and again turns off', m.apps()[0].on && (m.apps()[0].toggle(), !m.apps()[0].on)); await m.apps()[0].toggle(); C.log.length = 0;
r = await m.ask('write a reply to the mail of the baker'); ok('h. an answer about his mail is private and not in the history', r.private === true && !m.history().length && r.sources.some((x) => x.title === 'Gmail') && !r.follow.length, r);
await until(() => C.log.some((x) => x[1] === 'create_draft')); const D = C.log.find((x) => x[1] === 'create_draft'); ok('h. the draft: he sees To, Subject and the words; his own changes are what is saved; nothing is sent', m.L.asked.length === 1 && /^To: baker@x\.test\nSubject: Bread\n\nTwo loaves\.$/.test(m.L.asked[0].text) && m.L.asked[0].yes === 'Save as Gmail draft' && D && D[2].body === 'Three loaves.' && D[2].to[0] === 'baker@x.test' && D[2].subject === 'Bread' && !C.log.some((x) => /send/.test(x[1])) && /Nothing was sent/.test(m.L.said.join()), [m.L, C.log]);
r = await m.ask('send this to Claude Code'); ok('h. an answer about his mail is not handed on', /private/.test(r.text) && !C.log.some((x) => x[1] === 'fire_trigger'), r); S.calls.length = 0; await m.ask('should the strategy change'); ok('h. nor does it sit in the next question', !/baker/.test(S.calls[0].all));
S = claude([{ tools: [['mail_draft', { to: 'a@x.test', subject: 's', body: 'b' }]], text: 'ok' }]); kept['jarvis.deep.apps.v1'] = '{"gmail":true}'; C = connector(); m = await mind({ sample: S, mcp: C, yes: false }); await until(() => m.apps().length); await m.ask('draft a mail to a@x.test'); await until(() => m.L.asked.length); await wait(20); ok('h. "no" to the draft saves nothing', m.L.asked.length === 1 && !C.log.length, C.log); clear();

/* ---------------- i. the side panels */
m = await mind({ sample: claude([{ text: 'x' }]) }); await until(() => m.panels().kalshi && m.panels().docs); P = m.panels();
ok('i. accounts, the line, the age, the decisions', P.accounts.length === 2 && P.accounts[0].balance === '$50,777' && P.accounts[0].room === '$1,235' && /2,223 to pass/.test(P.accounts[0].goal) && P.accounts[1].balance === '$333' && typeof P.line === 'string' && P.line.length > 5 && /ET$/.test(P.asof) && P.stale === false && P.decisions.n === 1, P);
ok('i. no order for his hands in the line', !/START_BOT|phrase/i.test(P.line), P.line);
ok('i. news in the shape of the October screen: high and medium, in order, of this week', P.news.length === 2 && JSON.stringify(P.news[1]) === JSON.stringify({ date: SOON, time: '10:00', title: 'Invented index', impact: 'medium', f: '51', p: '49' }) && P.news[0].impact === 'high' && week({ events: [{ date: TODAY, time: '09:00', title: 'Speech: A. Invented, somewhere', impact: 'high' }] }, null, TODAY)[0].title === 'FOMC Member Invented Speaks', P.news);
ok('i. Kalshi is always said as paper', /paper/i.test(P.kalshi.label) && P.kalshi.value === '+25.00%' && /practice money/.test(P.kalshi.note) && P.kalshi.tone === 'ok', P.kalshi);
ok('i. nothing waits for his yes here; the face is told to draw: first the numbers, then the rest', Array.isArray(P.approvals) && !P.approvals.length && m.L.panels >= 2);
const old = FILES(); old['snapshot.json'].t = now - 2 * 86400; old['snapshot.json'].raw.board = { ...board, accounts: board.accounts.map((a) => ({ ...a, src_t: now - 2 * 86400 - 600 })) }; m = await mind({ files: old }); await until(() => m.panels().asof); P = m.panels(); ok('i. an old copy: says it is old, and the words for a day are of the day it is now', P.stale === true && /Invented jobs report (on|tomorrow|today)/.test(P.line) && !/Invented jobs report on \w+ at 8:30 AM\..*Invented jobs report/.test(P.line) && P.accounts.length === 2, P.line);
m = await mind({ files: {} }); await until(() => m.panels().line); ok('i. no data file: the line says so, nothing is invented', /did not load/.test(m.panels().line) && !m.panels().accounts && m.ready === 'off', m.panels());

/* ---------------- j. the file itself */
const code = readFileSync(path.join(SRC, 'face/mind-now.js'), 'utf8').replace(/\/\*[\s\S]*?\*\//g, '').replace(/^\s*\/\/.*$/gm, '');
ok('j. no page, no markup, no network of its own, no way to send mail or message a chat', !/\bdocument\b|innerHTML|getElementById|createElement|XMLHttpRequest|send_message/.test(code) && net === 0 && (code.match(/fetch\(/g) || []).length === 1, [net, code.match(/\bdocument\b.{0,60}/)]);
end();
