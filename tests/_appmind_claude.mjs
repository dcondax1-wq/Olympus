// the pretend Claude of the mind's tests (the same one as in test_p0101_appbrain_mind.mjs), 2027-01-02. `load` = _appbrain_mount's loader
export async function pretend(load) {
const { createCore } = await load('mind/core.js'), { createThread } = await load('mind/thread.js'), { createKnown } = await load('mind/memory.js'), { createDesk } = await load('desk.js');
/* ---------------- 3. a pretend Claude */
function claude(script, lim) {
  const calls = []; let i = 0;
  const go = async (input, op, json) => {
    const c = { input, op, all: JSON.stringify(input), results: [] }; calls.push(c); if (op.webSearch && op.tools) throw { code: 'invalid_request' };
    const s = typeof script === 'function' ? await script(c, calls.length) : script[Math.min(i++, script.length - 1)]; if (s.fail) throw { code: s.fail, text: s.partial };
    for (const [name, x] of s.tools || []) { const t = (op.tools || []).find((y) => y.name === name); if (s.pre && op.onText) op.onText({ text: s.pre, delta: s.pre }); c.results.push(t ? await t.execute(x, {}).catch((e) => 'Error: ' + e.message) : 'NOT OFFERED'); }
    const text = (s.pre ? s.pre + '\n\n' : '') + s.text; if (json) return s.json; if (op.onText) for (let k = 7; ; k += 7) { op.onText({ text: text.slice(0, k), delta: '' }); if (k >= text.length) break; } return { text, truncated: !!s.truncated, modelTierApplied: op.modelTier || 'default', ...(op.webSearch ? { sources: s.sources || [] } : {}) };
  };
  const f = (a, b) => go(a, b || {}, false); f.json = (a, b) => go(a, b || {}, true); f.limits = async () => ({ modelTiers: ['default', 'complex', 'quick'], tools: { maxCount: 16 }, webSearch: { maxSearches: 5 }, images: { maxCount: 5 }, ...lim }); f.calls = calls; return f;
}
const NOW = Date.parse('2027-01-01T18:00:00Z'), FILE = { accounts: [{ key: 'atlas', name: 'ATLAS', room: 546.04, balance: 429 }, { key: 'zlarior', name: 'Zlarior', room: 1158.9, balance: 51238 }] };
const desk = createDesk({ index: { t: NOW / 1000 - 7200, files: { 'board/board.json': { src: 'x', t: NOW / 1000 - 7200 } }, dashboards: [{ id: 'mffu', room: 'trading', t: 'MFFU center', d: 'Every prop account', url: 'https://x.test/m', files: ['board/board.json'] }] }, get: async () => FILE, find: async () => [], know: () => [], now: () => NOW });
const fakeDb = () => { const D = {}; return { D, doc: (p) => ({ get: async () => ({ exists: p in D, data: () => D[p] }), set: async (v) => { D[p] = JSON.parse(JSON.stringify(v)); }, delete: async () => { delete D[p]; } }), collection: (p) => ({ get: async () => ({ docs: Object.keys(D).filter((k) => k.startsWith(p + '/')).map((k) => ({ id: k.split('/').pop(), exists: true, data: () => D[k] })) }), add: async (v) => { const id = 'n' + Object.keys(D).length + Math.random().toString(36).slice(2, 6); D[p + '/' + id] = v; return { id }; }, doc: (id) => ({ delete: async () => { delete D[p + '/' + id]; } }) }) }; };
async function mind(script, x) {
  x = x || {}; const s = claude(script, x.lim), thread = createThread({ now: () => NOW }), db = fakeDb(), known = createKnown({ db, uid: 'u1', now: () => NOW }); for (const t of x.knows || []) await known.add(t);
  const core = createCore({ sample: s, desk, thread, memory: known, records: async () => 'Account ATLAS (funded): profit $429, drawdown room $546.', ready: async () => '', age: () => '2 hours ago', now: () => NOW, tz: 'America/New_York', keep: x.keep, hands: () => x.hands || null, confirm: x.confirm, nestMs: x.nestMs || 300, web: x.web, webLink: x.webLink });
  const words = [], steps = []; return { s, core, thread, known, words, steps, ask: (q, op) => core.ask(q, { onWords: (t) => words.push(t), onStep: (t) => steps.push(t.text), ...(op || {}) }) };
}
return { mind, claude, NOW };
}
