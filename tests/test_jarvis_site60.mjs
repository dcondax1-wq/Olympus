// "build a site for Mike's Barber Shop" (tools/web_public/jarvis/site60/): what is understood, what stands on the page and what never does. No browser, no net.
//   node tests/test_jarvis_site60.mjs        the screens: node tests/test_jarvis_site60.cjs
import fs from 'node:fs';
import { createSite60 } from '../tools/web_public/jarvis/site60/index.js';
import { LOOKS } from '../tools/web_public/jarvis/site60/looks.js';
import { page } from '../tools/web_public/jarvis/site60/page.js';
import { createWork } from '../tools/web_public/jarvis/work-block.js';
let bad = 0, n = 0; const ok = (name, x, more) => { n++; if (!x) { bad++; console.log('FAIL', name, more === undefined ? '' : JSON.stringify(more).slice(0, 400)); } };
const box = () => { const m = new Map(); return { getItem: (k) => (m.has(k) ? m.get(k) : null), setItem: (k, v) => m.set(k, String(v)), removeItem: (k) => m.delete(k) }; };
const make = (t = { now: 1e12 }) => { const opened = [], LS = box(), S = createSite60({ storage: LS, now: () => t.now, open: async (d, o) => { opened.push([d, o]); }, files: async () => 'data:,' }); return { S, LS, opened, t }; };

// ---- what he says
for (const [said, name, trade, facts = {}] of [["build a site for Mike's Barber Shop", "Mike's Barber Shop", 'barber'], ['make a website for Rosewater Hair in Rivertown', 'Rosewater Hair', 'salon', { town: 'Rivertown' }], ['build harbor plumbing a website', 'Harbor Plumbing', 'plumber'], ['Jarvis, can you make me a quick site for a bakery called Little Oven', 'Little Oven', 'bakery'],
  ['build a site for Low Light Studio, a photographer', 'Low Light Studio', 'photographer'], ['site for The Button Box', 'The Button Box', 'shop'], ["build a site for dale's auto repair, phone 555-0142", "Dale's Auto Repair", 'mechanic', { phone: '555-0142' }]]) {
  const { S, opened } = make(), r = await S.hear(said), d = (opened[0] || [])[0]; ok(said, r && d && d.name === name && d.trade === trade && JSON.stringify(d.facts) === JSON.stringify(facts), d);
}
for (const said of ['build a site for me', 'how do I build a site for a client', 'make a page for my planner', 'remind me to build a site for Tony', 'make a list for groceries', "what's the weather", 'another color', 'write the proposal', 'make it blue', 'full screen']) { const { S } = make(); ok(`not ours: ${said}`, (await S.hear(said)) === null); }
{ const { S, opened } = make(); const r = await S.hear('build a site for a barber'); ok('no name: one short question', /called\?$/.test(r.text) && !opened.length, r); await S.hear("Mike's"); ok('the answer is the name', opened[0][0].name === "Mike's" && opened[0][0].trade === 'barber', opened); }
for (const [said, name] of [['make a website for my new client Juniper Cakes', 'Juniper Cakes'], ['new site: Juniper Cakes', 'Juniper Cakes'], ['Juniper Cakes needs a website', 'Juniper Cakes'], ['I want a site for a new barber shop, Fade Theory', 'Fade Theory'], ['start a website for a new business called Zeta Nine', 'Zeta Nine']]) { const { S, opened } = make(); await S.hear(said); ok(`a new name just starts: ${said}`, opened[0] && opened[0][0].name === name, opened); }
for (const said of ['who needs a website', 'my planner needs a page', 'they need a website']) { const { S } = make(); ok(`nobody named: ${said}`, (await S.hear(said)) === null); }
{ const opened = [], S = createSite60({ storage: box(), open: async (d) => { opened.push(d); }, files: async () => 'data:,', may: async (r) => (r.name === 'Copper Kettle Diner' ? 'They asked not to be contacted.' : '') }); const r = await S.hear('build a site for Copper Kettle Diner'); ok('never again = no page', /asked not/.test(r.text) && !opened.length, r); await S.hear('build a site for Little Oven'); ok('the others get theirs', opened.length === 1); }
{ const { S, opened, t } = make(); await S.hear("build a site for Mike's Barber Shop"); const d = () => S.current();
  await S.hear('their phone is 555-0142'); await S.hear('they also do scalp massages'); await S.hear("they're open Tuesday to Saturday 9 to 6"); await S.hear('another color'); await S.hear("they don't do kids cut");
  ok('edits land', d().facts.phone === '555-0142' && d().svc.includes('Scalp massages') && !d().svc.some((x) => /kids/i.test(x)) && /Tuesday/.test(d().facts.hours) && d().tone === 1, d());
  for (const x of ['publish it', 'put it online', 'make it live', 'give it an address']) ok(`never public: ${x}`, /^Not from here/.test((await S.hear(x)).text));
  ok('full screen', (await S.hear('full screen')) && opened.at(-1)[1].full);
  ok('before and after is a tap', /Tap "Before and after"/.test((await S.hear('show me before and after')).text));
  const P = { 'write the proposal': "write the proposal for Mike's Barber Shop", 'make the invoice for them for $1200': "write the invoice for Mike's Barber Shop for $1200", 'draft the agreement for the starter': "write the agreement for Mike's Barber Shop for the starter site", 'write the contract for the 3D one': "write the contract for Mike's Barber Shop for the 3D site", 'they said yes to the starter': "Mike's Barber Shop said yes to the starter", 'they want to think about it': "I talked to Mike's Barber Shop, they want to think about it", 'write the proposal for Fern Hill Dental': '' };
  for (const [a, b] of Object.entries(P)) ok(`the paper: ${a}`, S.named(a) === b, S.named(a));
  const q = await S.hear("remove the site for Mike's Barber Shop"); ok('taking one away asks first', q && /\?$/.test(q.text) && S.list().length === 1, q); await S.hear('yes'); ok('then it is gone', !S.list().length);
  await S.hear('build a site for The Button Box'); t.now += 46 * 60e3; ok('after 45 minutes "make it blue" is not about it', (await S.hear('make it blue')) === null && S.named('write the proposal') === ''); }

// ---- what stands on a page
const NEVER = /\b(?:\d+(?:\.\d)? ?stars?|five[- ]star|rated|licen[cs]ed|insured|certified|award|best in|since (?:19|20)\d\d|est\.? ?\d{4}|years of experience|testimonial|happy (?:clients|customers)|trusted by|guarantee|#1|number one|satisf)/i, GOLD = /\bgold(?:en)?\b|#(?:d4af37|ffd700|c9a227|b8860b|daa520)/i;
ok('at least twelve trades', LOOKS.filter((l) => l.id !== 'shop').length >= 12, LOOKS.length); const seen = new Set();
for (const L of LOOKS) for (const facts of [{}, { phone: '555-0142', town: 'Rivertown' }]) {
  const F = { img: Object.fromEntries(Object.keys(L.img || {}).map((k) => [k, 'data:image/webp;base64,AA=='])), fonts: Object.fromEntries(Object.values(L.fonts).map((f) => [f, 'data:font/woff2;base64,AA=='])) };
  const h = page({ id: 'x', name: 'Pip & "Tuck" <b>', trade: L.id, facts }, F), words = h.replace(/<style[\s\S]*?<\/style>|<script[\s\S]*?<\/script>|<[^>]+>/g, ' ');
  ok(`${L.id}: draft line`, h.includes('Draft made for Pip &amp; &quot;Tuck&quot; &lt;b&gt;, not their official site') && !h.includes('"Tuck" <b>'));
  ok(`${L.id}: nothing claimed`, !NEVER.test(words), NEVER.exec(words)); ok(`${L.id}: no gold, dash, shout or emoji`, !GOLD.test(h) && !/—|!(?=\s|$)|[\u{1F300}-\u{1FAFF}]/mu.test(words), /—|!(?=\s|$)/.exec(words));
  ok(`${L.id}: no number of its own`, !/\d{3}[- .]\d{4}/.test(words.replace(/555-0142/g, '')) && (facts.phone ? /555-0142/ : /your phone number/).test(words));
  ok(`${L.id}: nothing from outside`, !/(?:src|href|action)=["']?(?:https?:)?\/\//i.test(h) && !/@import|fetch\(|XMLHttp|sendBeacon|url\(["']?https?:/i.test(h));
  ok(`${L.id}: one h1, a lang, a request form`, (h.match(/<h1/g) || []).length === 1 && /<html lang="en"/.test(h) && /id="rq"/.test(h));
}
for (const L of LOOKS) {
  const key = `${L.fonts.d}|${L.vars.bg}`, files = [...Object.values(L.img || {}).map((v) => `img/${v}.webp`), ...Object.values(L.fonts).map((f) => `f/${f}.woff2`)]; ok(`${L.id} has its own look`, !seen.has(key), key); seen.add(key);
  ok(`${L.id}: files are there`, files.every((f) => fs.existsSync(new URL(`../tools/web_public/jarvis/site60/${f}`, import.meta.url))), files); ok(`${L.id}: three colours`, L.tones.length === 3);
}

// ---- the practice customer leaves (work-block.js)
{ const LS = box(), said = [], posted = [], none = { OS: null, jobs: null, storage: LS, smart: () => false, sites: null };
  const OS = { phone: true, get: async () => ({ tool: 'work_say', part: 'play' }), say: async (t) => { said.push(t); return { did: 'work_say', say: 'Who is this?', ...(t === 'stop' ? {} : { scene: 'bakery' }) }; }, run: async (tool, a) => { said.push(`run:${a.text}`); return { ok: true }; }, post: async (p) => { posted.push(p); return { ok: true }; } };
  const W = createWork({ ...none, OS }); await W.hear('hello'); ok('in the role', W.role() && LS.getItem('jarvis.practice') === '1'); await OS.post('fresh', {}); ok('a new talk ends it', !W.role() && said.at(-1) === 'run:practice over' && posted.join() === 'fresh' && !LS.getItem('jarvis.practice'), said);
  await W.hear('hello'); W.note("what's the weather", { intent: 'weather', text: 'Cold.' }); await 0; ok('another part of JARVIS answered: he is gone', !W.role()); await W.hear('hello'); await W.hear('stop'); ok('stop', !W.role());
  await W.hear('hello'); await W.hear('Jarvis, how are you'); ok('his name is for JARVIS', said.filter((x) => x === 'run:practice over').length === 3, said);
  await W.hear('hello'); const n0 = said.length; createWork({ ...none, OS }); await 0; ok('opening JARVIS again is a new talk', said[n0] === 'run:practice over', said.slice(n0)); }
// ---- the papers and the yes reach the engine on a phone; the older practice hangs up too
{ const LS = box(), said = [], T = (t) => (/^write the agreement/.test(t) ? 'agreement_make' : /said yes/.test(t) ? 'yes_plan' : ''); const OS = { phone: true, get: async (p) => ({ tool: T(decodeURIComponent(p.slice(6))) }), say: async (t) => { said.push(t); return /said yes/.test(t) ? { did: 'yes_plan', say: 'Shall I write them?' } : t === 'yes' ? { did: 'plan', say: 'Done.' } : { did: 'agreement_make', say: 'The agreement.' }; } };
  const S = make().S; await S.hear("build a site for Mike's Barber Shop"); const W = createWork({ OS, jobs: null, storage: LS, smart: () => false, sites: S, ask: async () => null }); let r = await W.hear('write the agreement for the starter'); ok('the agreement is written here', r && r.text === 'The agreement.' && said[0] === "write the agreement for Mike's Barber Shop for the starter site", [r, said]);
  ok('a yes nobody asked for is not taken', (await W.hear('yes')) === null); r = await W.hear('they said yes to the starter'); ok('their yes', /Shall I/.test(r.text)); r = await W.hear('yes'); ok('his yes is for the plan', r && r.text === 'Done.', r); ok('only once', (await W.hear('yes')) === null);
  let over = 0; globalThis.dispatchEvent = (e) => { if (e.type === 'jarvis-practice-over') over++; }; W.note('hi', { intent: 'bz_practice', text: 'x' }); ok('his own words keep the call', over === 0); W.note('what time is it', { intent: 'core_tool', text: 'x' }); ok('anything else ends it', over === 1); }
console.log(`${n - bad} ok, ${bad} failed`); process.exit(bad ? 1 : 0);
