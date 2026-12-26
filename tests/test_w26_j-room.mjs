// The JARVIS page's talks and suggestions (renaissance/jarvis-log.js) + every suggested question through the REAL JARVIS (tests/jarvis_world.mjs), no network:
//   node tests/test_w26_j-room.mjs      (~20 s)
import fs from 'node:fs'; import path from 'node:path'; import { fileURLToPath, pathToFileURL } from 'node:url';
const ROOT = path.dirname(path.dirname(fileURLToPath(import.meta.url))), R = path.join(ROOT, 'tools', 'web_public', 'renaissance');
const T = await import(pathToFileURL(path.join(R, 'jarvis-log.js')).href);
let n = 0, bad = 0; const ok = (name, c, x) => { n++; if (!c) bad++; console.log(`[${c ? 'PASS' : 'FAIL'}] ${name}${c ? '' : '  -> ' + JSON.stringify(x === undefined ? '' : x).slice(0, 500)}`); };
const store = (cap) => { const m = new Map(); return { getItem: (k) => (m.has(k) ? m.get(k) : null), setItem: (k, v) => { if (cap && String(v).length > cap) throw new Error('QuotaExceeded'); m.set(k, String(v)); }, removeItem: (k) => m.delete(k), m }; };
let clock = Date.parse('2026-12-26T22:30:00Z'); const now = () => clock, S = store(), L = T.createLog({ storage: S, now });
ok('an empty phone: no talks', !L.list().length && !L.talk().length && !L.days(L.list()).length);
L.add({ q: 'How are my accounts?', a: '5 accounts.', from: 'The PC report', links: [{ href: 'x', label: 'Accounts' }, { bad: 1 }] }); clock += 60e3; L.add({ q: 'odds on atlas', a: '61%' });
ok('talks are kept, newest first, with time and source', L.list().map((x) => x.q).join() === 'odds on atlas,How are my accounts?' && L.list()[1].f === 'The PC report' && L.list()[1].l.length === 1, L.list());
clock += 60e3; L.add({ q: 'ODDS on atlas', a: '62%' }); ok('asked twice in ten minutes = one line, the newest answer', L.list().length === 2 && L.list()[0].a === '62%', L.list());
for (const q of ['yes', 'No.', 'stop', 'undo', 'thanks', 'set up smart mode']) L.add({ q, a: 'x' }); ok('yes, no and stop are not talks', L.list().length === 2, L.list().map((x) => x.q));
ok('it is there after the app was closed', T.createLog({ storage: S, now }).list().length === 2);
clock += 50 * 60e3; ok('a pause of 45 minutes starts a new talk', !L.talk().length); L.add({ q: 'what is the vix', a: '14.82' }); ok('the new talk holds only its own turns', L.talk().length === 1);
clock += 20 * 36e5; ok('days: Yesterday', L.days(L.list())[0].day === 'Yesterday', L.days(L.list()).map((x) => x.day)); ok('search finds words in the question and the answer', L.find('vix 14').length === 1 && !L.find('vix 99').length);
const u = L.remove(L.list()[0].i); ok('one can be deleted, and brought back', L.list().length === 2 && (u(), L.list().length === 3)); const c = L.clear(); ok('all can be deleted, nothing stays on the phone, and it can be undone', !S.m.has(T.KEY) && (c(), L.list().length === 3));
L.keep(false); L.add({ q: 'something', a: 'x' }); ok('switched off: nothing new is kept', L.list().length === 3 && !L.on); L.keep(true); clock += 61 * 864e5; ok('talks older than 60 days are gone', !T.createLog({ storage: S, now }).list().length);
{ const s = store(9000), l = T.createLog({ storage: s, now }); for (let i = 0; i < 40; i++) { clock += 1e6; l.add({ q: 'q' + i, a: 'y'.repeat(900) }); } ok('a full phone: the oldest go, the newest stays', l.list().length > 2 && l.list()[0].q === 'q39' && JSON.parse(s.m.get(T.KEY))[0].q === 'q39', l.list().length); }
{ const s = store(); s.m.set(T.KEY, '{broken'); ok('a broken store never breaks the page', !T.createLog({ storage: s, now }).list().length && !T.createLog({ storage: null, now }).list().length); }
/* the hour */
const at = (d) => Date.parse(d), first = (d, b) => T.hourly(b || [], at(d), []).map((x) => x.q);
ok('New York hours: Saturday evening, Monday morning', T.hourOf(at('2026-12-26T22:30:00Z')).words === 'Saturday evening' && T.hourOf(at('2026-12-28T12:00:00Z')).words === 'Monday morning');
ok('a weekday morning asks about today, a Friday evening about the week, a night about tomorrow', first('2026-12-28T12:00:00Z')[0] === 'What should I do today?' && first('2026-12-18T23:00:00Z')[0] === 'How did this week go?' && first('2026-12-29T04:00:00Z')[0] === 'What is due tomorrow?');
const B = [{ q: 'Is Zlarior 25K #2 in danger?', why: '$274' }, { q: 'When does trading come back?', why: 'Jan 5' }]; ok('the pressing one stays first, at any hour', first('2026-12-28T12:00:00Z', B)[0] === B[0].q && first('2026-12-28T12:00:00Z', B)[1] === 'What should I do today?', first('2026-12-28T12:00:00Z', B));
ok('one he already asked makes room', T.hourly(B, at('2026-12-28T12:00:00Z'), [B[0].q])[0].q !== B[0].q); for (let h = 0; h < 168; h++) { const l = T.hourly(B, at('2026-12-21T05:00:00Z') + h * 36e5, []); if (l.length < 3 || new Set(l.map((x) => x.q)).size !== l.length) ok('every hour of the week has 3 or more different questions', false, h); }
/* while he types */
ok('typing "pay" finds the payout, "pl" plans', T.match('pay', [], [])[0].q === 'How close is ATLAS to payout?' && /^Plan my/.test(T.match('pl', [], [])[0].q), [T.match('pay', [], []), T.match('pl', [], [])]); ok('his own question comes first', T.match('how', [{ q: 'how is my sleep plan' }], [])[0].q === 'how is my sleep plan'); ok('no match = no list; the finished question is not offered again', !T.match('zzz', [], []).length && !T.match('plan my day', [], []).some((x) => x.q === 'Plan my day'));
/* every suggested question has a real answer in his files */
const W = await import(pathToFileURL(path.join(ROOT, 'tests', 'jarvis_world.mjs')).href), { J } = await W.newJarvis({}), miss = [];
for (const q of [...new Set([...T.BANK, ...Object.values(T.HOURS).map((x) => x[0])])]) { const r = await J.ask(q); if (!r || !r.text || r.intent === 'no_answer' || /^Closest I have|not in your files|not on file/i.test(r.text)) miss.push([q, r && r.text.slice(0, 90)]); if (r && r.pending) await J.ask('no'); }
ok('every suggested question is answered from his files', !miss.length, miss);
const page = fs.readFileSync(path.join(R, 'more.html'), 'utf8'); ok('the page never keeps a private answer', /if \(!\(r && r\.private\)\) remember\(/.test(page));
console.log(`${n - bad}/${n} passed`); process.exit(bad ? 1 : 0);
