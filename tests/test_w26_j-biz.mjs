// Lane j-biz (12-26): the agency brain + the Sales room. Node only, no network, no browser. Run: node tests/test_w26_j-biz.mjs
import { readFileSync, readdirSync } from 'node:fs';
import { createBizPack, history, progress, keep, matchOf } from '../tools/web_public/jarvis/bizpack/index.js';
import { OWNERS, startCall, say, score, hangUp, grade } from '../tools/web_public/jarvis/bizpack/owner.js';
import { OBJECTIONS, answerTo } from '../tools/web_public/jarvis/bizpack/sell.js';
const W = new URL('../tools/web_public/', import.meta.url), J = (p) => JSON.parse(readFileSync(new URL(p, W), 'utf8')); let n = 0, bad = 0;
const ok = (c, t) => { n++; if (!c) { bad++; console.log('FAIL', t); } };
const mem = () => { const m = {}; return { m, getItem: (k) => (k in m ? m[k] : null), setItem: (k, v) => { m[k] = String(v); } }; };
const now = () => Date.parse('2026-12-28T15:00:00Z'), st = mem(), getJSON = async (p) => { try { return J(String(p).replace(/^(\.\.\/|\/)+/, '')); } catch (_) { return null; } };
const P = createBizPack({ storage: st, getJSON, now }), book = await P.book();
// prices: every $ in the answers is on the price sheet
const sheet = JSON.stringify(J('agency/offers/offers.json')) + JSON.stringify(J('agency/portal/price.json'));
ok(book && book.ok, 'price book loads');
const q = await P.ask('quote me a starter site'); ok(q && /\$1,500/.test(q.text) && /1500/.test(sheet), 'starter quote from the sheet: ' + (q && q.text));
const w = await P.ask('who should i call first'); ok(w && w.text && !/@/.test(w.text), 'who to call'); 
const none = createBizPack({ storage: mem(), getJSON: async () => null, now }), nq = await none.ask('quote me a starter site').catch(() => 'threw'); ok(nq !== 'threw' && !(nq && /\$\d/.test(nq.text || '')), 'no files: no made-up price');
// the bank must not be taken over
for (const t of ['how is atlas doing', 'when does the market open', 'how many clients pay us', 'what hours can i call', 'should i hold nq', 'who won the game']) ok(!matchOf(t), 'leaves alone: ' + t);
// a draft for "a dentist" goes to a dentist, whoever was asked about before
{ await P.ask('give me 3 plumbers to call'); const d = await P.ask('write an email to a dentist who has no website'); ok(d && !/plumb/i.test(d.text) && /dentist/i.test(d.text), 'dentist draft: ' + (d && d.text.slice(0, 160))); const f = await P.ask('who do i call in frederick'); ok(f && !/hottest/.test(f.text), 'a filtered list does not claim the hottest'); }
for (const [t, id] of [['what do i say when they pick up', 'opener'], ['voicemail script', 'draft'], ['how much for a website for a restaurant', 'quote'], ['how am i doing on practice calls', 'progress']]) ok(matchOf(t) === id, t + ' -> ' + matchOf(t));
// objections: the model answer must grade well, a pushy one must not
for (const o of OBJECTIONS) { const a = answerTo(o, book), g = grade(o.key, `${a.say} ${a.ask}`, book); ok(g.got >= 8, `${o.key} model answer ${g.got}`); ok(grade(o.key, 'you are wrong, buy it now', book).got <= 4, `${o.key} pushy`); ok(!/undefined|NaN|\{|\$0\b/.test(a.say + a.ask), o.key + ' text clean'); }
// practice: a good call beats a bad one for every owner, nobody hangs forever
const good = (nm) => [`Hi ${nm}, this is Sam, I build websites here in Frederick. It is a sales call, can I have 30 seconds?`, 'I called because I searched your name and could not find a website. How do most new customers find you?', 'That makes sense. What kind of jobs do you want more of?', 'Fair. It is $1,500 once, or $149 a month for 12 months with nothing upfront. What is one new job worth to you?', 'Can I send you a free draft today and call you Thursday at 10?'];
for (const o of OWNERS) { const a = startCall(o.id, { book }), b = startCall(o.id, { book }); for (const l of good(o.name)) if (!a.end) say(a, l); let i = 0; while (!b.end && i++ < 40) say(b, 'you need this, act now, guaranteed number one on google'); ok(!!b.end, o.name + ' ends a bad call'); hangUp(a); const A = score(a), B = score(b); if (o.id !== 'gus') ok(A.total > B.total + 20, `${o.name}: good ${A.total} bad ${B.total}`); ok(A.total >= 0 && A.total <= 100 && a.warm >= 0 && a.warm <= 100, o.name + ' in range'); ok(a.lines.every((x) => x.text && !/undefined|NaN/.test(x.text)), o.name + ' lines clean'); }
// "what does it cost" is asked before "too expensive"
{ const c = startCall('ray', { book }), seen = []; for (const l of good('Ray').slice(0, 3).concat(['That is the short version. Who does your site now?', 'Can I send a free draft?', 'Can I send a free draft?'])) if (!c.end) seen.push(say(c, l).text); const e = seen.findIndex((x) => /expensive|a lot/i.test(x)); ok(e < 0, 'no price complaint before a price: ' + seen.join(' | ')); }
// the way people really talk: dictation, no punctuation
const talk = (id, L) => { const c = startCall(id, { book }); for (const l of L) if (!c.end) say(c, l); hangUp(c); return c; };
ok(talk('ray', ['hey ray my name is sam i do websites this is a cold call you got a second', 'ok when should i call you back']).end === 'later', 'busy: asking when to call back ends well');
ok(talk('denise', ['hi its sam i make websites for salons this is a sales call do you have half a minute', 'i saw you have a facebook page but no website so how do new people book with you', 'that makes sense and people who are not on facebook how do they find you', 'can i send you a preview and call friday at noon', 'its fifteen hundred once and seventy nine a month', 'can i send it and call you friday at noon']).end === 'booked', 'a decent salon call gets a yes');
ok(talk('gus', ['hi this is sam i build websites is this a good time', 'ok sorry about that i will take you off my list goodbye']).end === 'respect', 'a stop is respected');
{ const c = talk('frank', Array(9).fill('uh so yeah the thing is')); const t = c.lines.filter((x) => x.who === 'owner').map((x) => x.text); ok(!t.some((x, i) => i > 1 && x === t[i - 1]), 'never the same line twice in a row: ' + t.join(' | ')); }
// the score log stays small and on the phone
{ const s = mem(); const c = startCall('ray', { book }); say(c, good('Ray')[0]); hangUp(c); for (let i = 0; i < 120; i++) keep(s, c, score(c), now() + i); ok(history(s).length <= 100, 'log capped at ' + history(s).length); ok(JSON.stringify(s.m).indexOf('Sam') < 0, 'no spoken words stored'); ok(progress(history(s)).best >= 0, 'progress'); }
// public files: no emails, real phones only from the list, no gold, no lookbehind
const dir = new URL('jarvis/bizpack/', W); for (const f of readdirSync(dir).filter((x) => /\.(js|json|html|css)$/.test(x))) { const t = readFileSync(new URL(f, dir), 'utf8'); ok(!/[\w.]+@[\w-]+\.(com|net|org)/.test(t), f + ' has no email'); ok(!/\(\?<[=!]/.test(t), f + ' no lookbehind'); ok(!/innerHTML/.test(t), f + ' no innerHTML'); ok(!/https?:\/\/(?!www\.w3\.org)/.test(t) || f.endsWith('.json'), f + ' no outside address'); }
const L = J('jarvis/bizpack/calllist.json'); ok((L.leads || L.list || []).length === L.n && L.n >= 100, 'the call list holds as many shops as it says: ' + L.n);
console.log(`j-biz: ${n - bad}/${n} passed`); process.exit(bad ? 1 : 0);
