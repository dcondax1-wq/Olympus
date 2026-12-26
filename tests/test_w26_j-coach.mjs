// Wave 12-26, lane j-coach: the coach pack (jarvis/coach/). No network, a few seconds:  node tests/test_w26_j-coach.mjs
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
const HERE = path.dirname(fileURLToPath(import.meta.url)), W = path.join(HERE, '../tools/web_public/'), J = 'file://' + W + 'jarvis/';
const { createCoachPack, job, lessonOf, pastDay, COURSE, KEY, DEFS } = await import(J + 'coach/coach.js'), { LESSONS, TRACKS } = await import(J + 'coach/lessons.js'), { safe } = await import(J + 'now.js'), V = await import(J + 'visuals.js');
let bad = 0, n = 0; const ok = (v, m) => { n++; if (!v) { bad++; console.log('FAIL ' + m); } }, HID = new RegExp('bl' + 'itz', 'i'), ORDER = /\b(size (up|down)|re-?arm|go (long|short) now|you should (buy|sell|short|trade)|buy \d|sell \d)\b/i;
const file = (p) => { try { return JSON.parse(fs.readFileSync(W + p, 'utf8')); } catch (_) { return null; } };
const mk = (down) => { const m = new Map(), c = { t: Date.parse('2026-12-26T18:00:00-05:00') }, st = { getItem: (k) => (m.has(k) ? m.get(k) : null), setItem: (k, v) => m.set(k, v) }; return { c, m, p: createCoachPack({ storage: st, now: () => c.t, getJSON: async (p) => (down ? null : file(p)) }) }; };

/* the lessons */
const A = file('archive/index.json'), slugs = new Set(A.writeups.map((w) => w.slug)), ids = new Set();
for (const l of LESSONS) {
  ok(!ids.has(l.id) && TRACKS[l.tr], 'id/track ' + l.id); ids.add(l.id); ok(l.b.length === 2 && l.q.length === 2, 'shape ' + l.id); if (l.ok && l.ok.ref) ok(slugs.has(l.ok.ref), 'archive ref ' + l.ok.ref);
  for (const t of [l.t, l.d, l.bot || '', ...l.b, l.ok ? l.ok.s : '', ...l.q.flatMap((q) => [q.q, q.a, ...q.w, q.x])]) { ok(safe(t) === t, 'safe() changes: ' + t); ok(!HID.test(t) && !ORDER.test(t) && !/[—]/.test(t), 'words: ' + t); }
  for (const q of l.q) ok(new Set([q.a, ...q.w]).size === 4, 'options ' + q.q);
}
ok(COURSE.length === LESSONS.length && new Set(COURSE).size === COURSE.length, 'the course holds every lesson once');
/* the rules the lessons quote are the live rules (read only) */
const live = JSON.parse(fs.readFileSync(path.join(HERE, '../live_model_lit.json'), 'utf8')), flat = JSON.stringify(live), all = JSON.stringify(LESSONS);
ok(/0\.5 ATR|half an ATR/i.test(all) && /"depth[^"]*":\s*0\.5/.test(flat), 'sweep depth 0.5 ATR'); ok(/0\.8 ATR/.test(all) && /"disp[^"]*":\s*0\.8/.test(flat), 'displacement 0.8 ATR');

/* whose question is it */
const HIS = ['teach me something about trading', 'quiz me', "today's lesson", 'explain my last trade', 'what is gamma', 'explain december 21', 'explain the level 28283', 'what does not work', 'does rsi work', 'does lit really work', 'what is slippage', 'teach me about sweeps', 'how am i doing in my lessons', 'what should i learn next', 'quiz me on the vix', 'why does the bot use breakeven', 'explain the week', 'why did my last trade lose'];
const NOT = ['how did the bots do monday', 'what happened december 9', 'whats the vix', 'is lit any good', 'does lit work', 'how are my accounts', 'whats the gamma', 'gamma today', 'what is the weather', 'teach me about options', 'explain', 'what happened today', 'arm lit', 'remind me to learn about gamma', 'open the quiz page', 'a', 'yes', 'stop', 'simpler', 'why did we lose this week', 'how much did we make on monday', 'is atlas on', 'what is love', 'explain my electric bill', 'does the website work'];
for (const q of HIS) ok(mk().p.match(q), 'his: ' + q); for (const q of NOT) ok(!mk().p.match(q), 'not his: ' + q);
/* he takes almost nothing from the question banks */
const F = fs.readdirSync(HERE).filter((f) => /^jarvis_bank[2-7]?\.json$/.test(f)), taken = []; for (const f of F) for (const e of JSON.parse(fs.readFileSync(path.join(HERE, f), 'utf8')).questions) for (const q of [].concat(e.q)) if (job(q)) taken.push(q);
ok(taken.length <= 8, 'takes too many bank questions: ' + taken.join(' | '));
ok(pastDay('explain friday', '2026-12-26') === '2026-12-25' && pastDay('dec 27', '2026-12-26') === '2025-12-27' && pastDay('on 12/9', '2026-12-26') === '2026-12-09', 'past days');
ok(job('explain the levels').k === 'levels' && job('teach me about levels').k === 'lesson1' && job('is trend following any good').k === 'idea', 'levels, ideas'); ok(/holiday/.test((await mk().p.ask('explain friday')).text) && /files end/.test((await mk().p.ask('explain dec 24')).text), 'a holiday and a day after the files end are said');
for (const w of ['rsi', 'vwap', 'a poc', 'a backtest', 'slippage', 'atr', 'liquidity', 'r', 'gamma', 'win rate']) { const t = (await mk().p.ask('what is ' + w)).text; ok(t.split('\n').length <= 2 && t.length < 330 && /\d/.test(t), 'short, with a number: ' + t); }
ok(lessonOf('the vix').id === 'vix' && lessonOf('order blocks').id === 'orderblock' && !lessonOf('my girlfriend'), 'names');

/* every answer: words that may be shown, a source, no key, and with every file down never a crash or a made-up number */
for (const down of [false, true]) for (const q of [...HIS, ...LESSONS.map((l) => 'teach me about ' + l.say[0]), 'explain friday', 'explain march 4', 'explain 27000', 'explain the levels', 'what lessons do you have']) {
  const { p } = mk(down); if (!p.match(q)) { ok(false, 'not matched: ' + q); continue; } const r = await p.ask(q); if (!r) { ok(down, 'no answer: ' + q); continue; }
  ok(r.text && r.say && r.from && /^coach_/.test(r.intent), 'shape: ' + q); ok(safe(r.text) === r.text && safe(r.say) === r.say, 'safe(): ' + q); ok(r.text.length < 2400, 'too long: ' + q); if (r.visual) ok(V.valid(r.visual), 'the drawing: ' + q); ok(!/undefined|NaN|\[object|null/.test(r.text + r.say + r.from), 'broken words: ' + q + ' ' + r.text); ok(!HID.test(JSON.stringify(r)) && !ORDER.test(r.text), 'hard line: ' + q);
}

/* every chip under an answer is a question he understands */
for (const q of [...HIS, ...LESSONS.map((l) => 'what is ' + l.say[0]), ...LESSONS.map((l) => 'teach me about ' + l.say[0]), 'explain the levels', 'does ict work', 'is a 40% win rate bad', 'what is my worst trade']) { const { p } = mk(); if (!p.match(q)) continue; const r = await p.ask(q); for (const f of (r && r.follow) || []) ok(p.match(f), `chip "${f}" after "${q}"`); }

/* the quiz */
{ const { p, c, m } = mk(), S = () => JSON.parse(m.get(KEY)); let r = await p.ask('quiz me'); ok(r.private === true && r.quiz.n === 5 && r.quiz.o.length === 3 && p.holding, 'five questions, three options'); let right = 0;
  ok(!p.match('how are my accounts') && !p.holding, 'another question goes on and pauses it'); ok(!p.match('i dont know') && !p.match('stop'), 'paused: loose words are not his'); ok(p.match('b') && p.match('continue the quiz'), 'paused: a letter or "continue" is');
  r = await p.ask('continue the quiz'); ok(p.holding && r.quiz.k === 0, 'the same question');
  for (let i = 0; i < 5; i++) { const it = S().quiz.items[i], k = it.o.indexOf(it.a), good = i !== 1; const say = good ? (i === 2 ? it.a : 'its ' + 'abc'[k]) : 'abc'[(k + 1) % 3]; ok(p.match(say), 'an answer: ' + say); r = await p.ask(say); if (good) right++; ok(/^(Right|Not quite)/.test(r.text) && /^Right/.test(r.text) === good, 'graded: ' + r.text); }
  ok(r.score && r.score.right === right && r.score.n === 5 && !p.holding && !p.match('a'), 'the score, and it is over');
  const s = S(), due = Object.values(s.c).map((x) => x.due); ok(due.length >= 3 && due.every((d) => d === '2026-12-27'), 'first review is tomorrow'); c.t += 864e5; ok(/due now/.test((await p.ask('my progress')).text), 'tomorrow the cards are due');
  r = await p.ask('quiz me'); const id = S().quiz.items[0].id, it = S().quiz.items[0]; ok(s.c[id], 'due cards come first'); await p.ask('abc'[it.o.indexOf(it.a)]); ok(['2026-12-29', '2026-12-28'].includes(S().c[id].due), 'a known card moves further away'); r = await p.ask('stop'); ok(r.score.n === 1 && !p.holding, 'stop'); }
{ const { p } = mk(); await p.ask('teach me something'); ok(p.match('simpler') && p.match('give me an example') && p.match('quiz me on it'), 'follow-ups'); p.match('how are my accounts'); ok(!p.match('simpler'), 'not after another answer'); }
{ const { p } = mk(); await p.ask('teach me something'); await p.ask('explain my last trade'); ok(p.match('simpler') && /^ATLAS went long/.test((await p.ask('simpler')).text), 'simpler is about the last answer'); }
/* tools for the AI */
{ const { p } = mk(); for (const d of DEFS) ok(d.name && d.description && d.parameters.type === 'object', 'def ' + d.name); for (const [f, a] of [['coach_lesson', { topic: 'gamma' }], ['coach_trade', {}], ['coach_day', { day: '2026-12-21' }], ['coach_level', { price: 28283 }], ['coach_tested', { idea: 'vwap' }], ['coach_lesson', { topic: 'zzz' }]]) { const r = await p.run(f, a, {}); ok(r.result && JSON.stringify(r.result).length < 3000, 'tool ' + f); } }
console.log(bad ? `FAIL ${bad} of ${n}` : `PASS ${n} checks, ${LESSONS.length} lessons, ${taken.length} bank questions taken`); process.exit(bad ? 1 : 0);
