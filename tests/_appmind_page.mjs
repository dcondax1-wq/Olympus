// the pretend Claude app of the mind's tests (a pretend page, Claude, database, Gmail, Notion and builder); cut out of test_p0101_appbrain_index.mjs on 2027-01-02
import { readFileSync, existsSync } from 'node:fs'; import path from 'node:path'; import { ROOT } from './_appbrain_mount.mjs';
globalThis.window = globalThis; globalThis.document = { hidden: false, readyState: 'loading', documentElement: { hasAttribute: () => false }, addEventListener() {} };
globalThis.fetch = async () => { throw new Error('no network'); };
export const wait = (ms) => new Promise((r) => setTimeout(r, ms)), T = Math.floor(Date.now() / 1000) - 7200;
const site = (f) => { const p = path.join(ROOT, 'tools/web_public', f); return existsSync(p) ? JSON.parse(readFileSync(p, 'utf8')) : null; };
export const day = (k) => new Intl.DateTimeFormat('en-CA', { timeZone: 'America/New_York' }).format(new Date(Date.now() + k * 864e5));
const BOARD = { t: T, accounts: [{ key: 'zlarior', name: 'Zlarior 50K', balance: 50400, room: 1400, floor: 49000, src_t: T, pc: true, src: 'PC last report', stage: 'eval', status: 'active', to_pass: 2600 }, { key: 'atlas', name: 'ATLAS', balance: 25300, room: 700, src_t: T, pc: true, src: 'PC last report', stage: 'funded', status: 'active' }, { key: 'rapid1', name: 'Rapid EOD 25K', balance: 25010, room: 990, to_pass: 1240, src_t: T, src: 'PC last report', stage: 'eval', status: 'live' }], events: [] };
const FILES = {
  'snapshot.json': { t: T, raw: { home: null, lite: null, board: BOARD } }, 'know.json': [{ d: 'docs/A.md', h: 'Tested and rejected', x: 'The VWAP idea lost money in both halves.' }], 'data/find.json': [],
  'data/index.json': { t: T, dashboards: [{ id: 'mffu', room: 'trading', t: 'MFFU center', d: 'Every prop account', url: 'https://x.test/m', files: ['board/board.json'] }], files: { 'board/board.json': { src: 'data/b.json', t: T }, 'nq/hubs/events.json': { src: 'data/e.json', t: T }, 'kalshi/cloud_paper.json': { src: 'data/k.json', t: T }, 'business/decisions.json': { src: 'data/d.json', t: T } } },
  'data/b.json': BOARD, 'data/e.json': { events: [{ date: day(1), time: '08:30', title: 'CPI', impact: 'high', lines: [{ f: '0.3%', p: '0.2%' }] }, { date: day(-3), time: '08:30', title: 'Old' }] },
  'data/k.json': { live_legs: { net_usd: 12.5, risked_usd: 500, bets: 40 } }, 'data/d.json': { todo: [{ what: 'Look at the site', due: day(2) }] },
};
/* a pretend Claude app */
export function page(o) {
  o = o || {}; const D = {}, log = { asks: [], calls: [], panels: 0, status: [], said: [], sent: [] }, doc = (p) => ({ get: async () => ({ exists: p in D, data: () => D[p] }), set: async (v) => { D[p] = JSON.parse(JSON.stringify(v)); }, delete: async () => { delete D[p]; } });
  Object.assign(D, o.D || {}); const db = { doc, collection: (p) => ({ get: async () => ({ docs: Object.keys(D).filter((k) => k.startsWith(p + '/') && k.split('/').length === p.split('/').length + 1).map((k) => ({ id: k.split('/').pop(), exists: true, data: () => D[k] })) }), doc: (id) => doc(p + '/' + id), add: async (v) => { const id = 'a' + Object.keys(D).length; D[`${p}/${id}`] = v; return { id }; } }) };
  const go = async (input, op, json) => {
    const c = { input, op: op || {}, all: JSON.stringify(input) }; log.calls.push(c); if (op && op.signal) { if (op.signal.aborted) throw { code: 'cancelled' }; } const s = typeof o.claude === 'function' ? await o.claude(c, log.calls.length) : (o.claude || [{ text: 'Paris.' }])[Math.min(log.calls.length - 1, (o.claude || [1]).length - 1)];
    if (op && op.signal && op.signal.aborted) throw { code: 'cancelled' }; if (s.fail) throw { code: s.fail, reason: s.reason }; for (const [name, x] of s.tools || []) { const t = (c.op.tools || []).find((y) => y.name === name); (c.results = c.results || []).push(t ? await t.execute(x, {}).catch((e) => 'Error: ' + e.message) : 'NOT OFFERED ' + name); } if (json) return s.json; if (c.op.onText) c.op.onText({ text: s.text, delta: s.text }); return { text: s.text, truncated: false, modelTierApplied: 'default', sources: s.sources || [] };
  };
  const sample = (a, b) => go(a, b, false); sample.json = (a, b) => go(a, b, true); sample.limits = async () => ({ modelTiers: ['default', 'complex', 'quick'], tools: { maxCount: 16 }, webSearch: { maxSearches: 5 }, images: { maxCount: 5 } });
  const mcp = { listTools: async () => ({ servers: o.mail === false ? [] : [{ server: 'Gmail', authStatus: 'ok', tools: [{ name: 'search_threads' }, { name: 'get_thread' }, { name: 'create_draft' }] }] }), describeTool: async (s, t) => ({ inputSchema: { type: 'object', properties: t === 'create_draft' ? { to: { type: 'string' }, subject: { type: 'string' }, body: { type: 'string' } } : { query: { type: 'string' } } } }),
    callTool: async (s, t, x) => { log.sent.push([s, t, x]); if (o.door && t === 'fire_trigger') throw { code: o.door }; return t === 'search_threads' ? { content: [{ type: 'text', text: JSON.stringify({ threads: [{ id: '1', subject: 'Invoice 12', from: 'Nova_7' }] }) }], structuredContent: { threads: [{ id: '1', subject: 'Invoice 12', from: 'Nova_7' }] } } : { content: [{ type: 'text', text: 'ok' }] }; } };
  const caps = { sample: o.noClaude ? null : sample, db: o.noDb ? null : db, user: o.noDb ? null : { id: async () => 'u1' }, mcp: o.noMcp ? null : mcp };
  const env = { use: async (k) => caps[k] || null, cfg: { trigger: 'trig_test', built: T, site: 'https://x.test' }, getJSON: async (p) => (o.noData ? null : JSON.parse(JSON.stringify(FILES[p.replace(/^\.\//, '')] || null))), ui: { confirm: async (x) => { log.asks.push(x); return o.yes ? o.yes(x, log.asks.length) : false; }, status: (w) => log.status.push(w), panels: () => log.panels++, say: (t) => log.said.push(t) } };
  return { env, log, D };
}
