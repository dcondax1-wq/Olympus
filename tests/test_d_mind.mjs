// THE MIND of Data (lane d-mind): node tests/test_d_mind.mjs   (no network, a fixed New York evening, a made-up phone and an empty one)
process.env.TZ = 'America/New_York';
import { existsSync, readFileSync, readdirSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import path from 'node:path';
import { demoPhone, storage } from './fixtures/d_mind_phone.mjs';
const ROOT = path.join(path.dirname(fileURLToPath(import.meta.url)), '..'), WEB = path.join(ROOT, 'tools/web_public'), INTEL = path.join(WEB, 'renaissance/intel'), NOW = Date.parse('2026-12-25T18:55:00-05:00');
const imp = (f) => import(path.join(INTEL, f)), M = await imp('mind.js'), J = await imp('judge.js'), B = await imp('briefs.js'), A = await imp('ask.js');
let bad = 0, n = 0; const ok = (x, name) => { n++; if (!x) { bad++; console.log('FAIL', name); } };
const asked = [], get = async (p) => { asked.push(p); const f = path.join(WEB, p); return existsSync(f) ? JSON.parse(readFileSync(f, 'utf8')) : null; };
globalThis.fetch = () => { throw new Error('no network in this test'); };
const world = (d) => M.gather({ storage: storage(d), now: NOW, fetchJSON: get }), full = await world(demoPhone(NOW)), empty = await world({}), broken = await M.gather({ storage: { getItem: () => '{not json' }, now: NOW, fetchJSON: async () => null });

/* links: the planted one is found once, the noise is not, and the words never claim a cause */
const C = M.connections(full); ok(C.steady === 1, `one planted link holds up (got ${C.steady})`); ok(C.checked > 100, 'every pair is counted'); ok(C.pairs.filter((p) => p.level === 'steady').every((p) => p.a.area === 'schedule' && p.b.area === 'planner'), 'only schedule and tasks');
ok(C.pairs.every((p) => p.n >= M.MIN_DAYS && /\d+ days \(\d+ against \d+\)/.test(M.linkWords(p).size)), 'every link shows its days'); ok(C.pairs.every((p) => !/because|causes?|makes you/i.test(M.linkWords(p).line)), 'no cause is claimed');
ok(!M.connections(empty).pairs.some((p) => p.a.private || p.b.private), 'an empty phone has no private link');
for (let s = 1; s <= 12; s++) { const r = M.rng(s), x = [...Array(60)].map(() => r()), y = [...Array(60)].map(() => r()), t = M.linkTest(x, y, x.map((_, i) => (i % 7 > 4 ? 1 : 0)), 600, s); ok(t.p > 0.0005, 'noise is not a link'); }

/* every opportunity and priority says why, needs, effort, unsure, and shows its evidence */
for (const [nm, W] of [['full', full], ['empty', empty], ['broken', broken]]) {
  for (const x of J.opportunities(W)) for (const k of ['title', 'why', 'needs', 'effort', 'unsure', 'benefit', 'next']) ok(x[k], `${nm} opportunity ${x.id} has ${k}`);
  for (const x of J.priorities(W)) { for (const k of ['title', 'why', 'needs', 'effort', 'unsure']) ok(x[k], `${nm} priority ${x.id} has ${k}`); ok(x.pinned || (x.score >= 0 && x.score <= 100 && Math.abs(x.parts.reduce((a, p) => a + p.pts, 0) - x.score) <= 1), `${nm} ${x.id}: the points add up`); }
  for (const f of [J.opportunities, J.priorities, J.bottlenecks]) for (const x of f(W)) ok(x.evidence && x.evidence.length && x.evidence.every((e) => e.label), `${nm} ${x.id} has evidence`);
  for (const k of ['morning', 'evening', 'week', 'month']) { const b = B.brief(k, W); ok(b.head && b.minutes <= 5, `${nm} ${k} briefing under 5 minutes`); ok(!/undefined|NaN|null|BLITZ/.test(JSON.stringify(b.sections) .replace(/:null/g, '')), `${nm} ${k} is clean`); }
  ok(J.executive(W, '30d').minutes <= 5, `${nm} executive read under 5 minutes`);
}
ok(broken.me.any === false || !J.priorities(broken).some((x) => x.private), 'a broken store reads as empty');
const top = J.priorities(full)[2], pinned = J.priorities(full, { pins: { [top.id]: 1 }, snooze: {}, weights: {} }); ok(pinned[0].id === top.id, 'a pin of his always wins'); ok(!J.priorities(full, { pins: {}, snooze: { [top.id]: '2026-12-26' }, weights: {} }).some((x) => x.id === top.id), 'not today hides it');
const off = B.brief('morning', full, { order: ['business'], off: ['trading'], long: false }); ok(off.sections[0].id === 'business' && !off.sections.some((s) => s.id === 'trading'), 'a briefing follows his order');

/* the ask bar: four banks, and what may leave for JARVIS */
let score = 0, all = 0; const sent = [];
for (const f of ['', '2', '3', '4']) { const Q = (await import(`./fixtures/d_mind_questions${f}.mjs`)).default; let g = 0;
  for (const [q, rx, kind] of Q) for (const W of [full, empty]) { const before = sent.length, a = await A.answer(q, W, { storage: storage({}), jarvis: async (x) => { sent.push(x); return null; } }), t = [a.text, ...a.lines.flatMap((l) => [l.text, l.sub]), a.note || '', ...a.links.map((l) => l.label)].join(' | ');
    ok(!/undefined|NaN|\bnull\b|BLITZ/.test(t), `clean words: ${q}`); if (kind === 'private') ok(sent.length === before, `never handed on: ${q}`); if (W === empty && kind === 'private') ok(!/Demo/.test(t), `an empty phone invents nothing: ${q}`); if (W === full) { all++; if (rx.test(t)) { score++; g++; } else console.log('  miss:', q, '=>', t.slice(0, 140)); } }
  console.log(`bank ${f || 1}: ${g} of ${Q.length}`); }
ok(score >= all - 2, `${score} of ${all} questions right`);
const names = ['Demo Bakery', 'how is Demo Shop 1', 'what about three demo clients']; for (const q of names) ok(A.isPrivate(q, full), `a name on the phone is private: ${q}`);
ok(!A.isPrivate('what did NQ do on friday', full), 'a market question is public');

/* workspaces */
const st = storage({}), w = A.planWorkspace('Build me a dashboard showing business profitability, trading research progress, and my available time for the next seven days', full, {}); ok(w.tiles.map((t) => t.id).join() === 'profit,research,free7', 'the brief\'s own dashboard'); const sv = A.workspaces.save(w, st); ok(A.workspaces.get(sv.id, st).tiles.length === 3, 'a workspace is saved'); A.workspaces.remove(sv.id, st); ok(!A.workspaces.list(st).length, 'and can go');

/* nothing leaves the phone: the only addresses are the site's own files; no AI, no outside host, no markup from data */
ok(asked.every((p) => Object.values(M.FILES).some((f) => f[0] === p)), 'only the listed site files are read');
for (const f of ['mind.js', 'judge.js', 'briefs.js', 'ask.js', 'mindui.js', ...readdirSync(path.join(INTEL, 'hubs')).filter((x) => /^(connections|opportunity-radar|anomalies|bottlenecks|priorities|executive|briefings|workspace)\.js$/.test(x)).map((x) => 'hubs/' + x)]) { const t = readFileSync(path.join(INTEL, f), 'utf8'); ok(!/innerHTML|insertAdjacentHTML|document\.write|eval\(|sendBeacon|XMLHttpRequest|WebSocket/.test(t), `${f}: no markup, no sending`); ok(!/https?:\/\/(?!www\.w3\.org)/.test(t), `${f}: no outside address`); ok((t.match(/fetch\(/g) || []).length <= (f === 'mind.js' ? 1 : 0), `${f}: no request of its own`); }
console.log(bad ? `${bad} of ${n} FAILED` : `ok: ${n} checks`); process.exit(bad ? 1 : 0);
