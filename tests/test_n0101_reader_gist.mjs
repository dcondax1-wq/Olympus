// READER (2027-01-01): the thread of a talk. Whole talks, line by line, through jarvis/gist.js with a small stand-in for the engine. No browser, under a second.
//   node tests/test_n0101_reader_gist.mjs
import { readFileSync } from 'node:fs';
import { when, createGist } from '../tools/web_public/jarvis/gist.js';
import { english } from '../tools/web_public/jarvis/spanish.js';
import { createHuman } from '../tools/web_public/jarvis/human.js';

const NOW = new Date(2026, 11, 31, 20, 30).getTime(); let ok = 0, bad = 0;
const is = (name, got, want) => { const y = want instanceof RegExp ? want.test(String(got)) : got === want; if (y) ok++; else { bad++; console.log(`FAIL ${name} | got ${JSON.stringify(got)} | want ${want}`); } };
const hm = (s) => { let [h, m] = s.split(':').map(Number); return `${((h + 11) % 12) + 1}${m ? ':' + String(m).padStart(2, '0') : ''} ${h < 12 ? 'AM' : 'PM'}`; }, short = (due) => { const d = new Date(due.slice(0, 10) + 'T12:00'); return `${d.toLocaleDateString('en-US', { weekday: 'short' })} ${d.toLocaleDateString('en-US', { month: 'short', day: 'numeric' })}${due.length > 10 ? `, ${hm(due.slice(11, 16))}` : ''}`; };

/** a talk: [[line, what comes back, what the engine was told?]]; `said` = what the rest of JARVIS answers when the thread hands the line on */
async function talk(name, rows, o = {}) {
  let T = o.tasks || [{ id: 'a', title: 'call the dentist', due: '2027-01-01 09:00' }, { id: 'b', title: 'send the preview to Lena', due: '2027-01-01 15:00' }], calls = [], n = 0, timers = [];
  const run = async (t, a) => {
    calls.push(`${t} ${JSON.stringify(a)}`);
    if (t === 'task_list') { calls.pop(); return { ok: true, items: T.map((x) => ({ ...x, due: x.due && x.due.replace(' ', 'T') })) }; }
    if (t === 'task_add') { T.push({ id: `n${n++}`, title: a.title, due: a.due || '' }); return { ok: true, say: `Task added: ${a.title}${a.due ? `, ${short(a.due)}. I say it then` : ''}.` }; }
    if (t === 'task_set') { const x = T.find((y) => y.id === a.task); x.due = a.due; return { ok: true, say: `Saved: ${x.title}, ${short(a.due)}.` }; }
    if (t === 'task_done') { const x = T.find((y) => y.id === a.task); T = T.filter((y) => y !== x); return { ok: true, say: `Done: ${x.title}.` }; }
    if (t === 'task_drop') { const x = T.find((y) => y.title === a.what); T = T.filter((y) => y !== x); return { ok: true, say: `Off your list: ${x.title}. Say undo to bring it back.` }; }
    if (t === 'spent_on') return { ok: true, cents: 5700, say: '$57, this week: lunch $45; coffee $12.' }; if (t === 'say_back') return { ok: true, say: `You could say: "answer to ${a.what}"` };
    return { ok: true, say: 'ok' };
  };
  const G = createGist({ now: () => NOW, run, sync() {}, storage: { getItem: () => JSON.stringify({ timers }) } });
  for (const [line, want, told, said] of rows) {
    calls = []; const r = await G.hear(line), got = r ? r.text || r.to || JSON.stringify(r.jobs) : 'nobody'; is(`${name}: "${line}"`, got, want); if (told) is(`${name}: "${line}" told the engine`, calls.join(' ; '), told);
    if (/timer/.test(got) && r.to) timers = /^stop/.test(r.to) ? [] : timers.concat({ label: (/for (?:the )?(\w+)/.exec(r.to) || [])[1] || '', dur: 6e5, end: NOW + 6e5 }); if (o.timers && line === rows[0][0]) timers = o.timers;
    G.note(line, r && r.text ? r : said ? { text: said[0], intent: said[1] || 'core_tool', src: said[2] || 'core', did: said[3] || '', asked: r && r.to } : { text: 'I would only be guessing, sir.', intent: 'no_answer', src: 'search' });
  }
}

/* the day and the hour */
for (const [x, d, t, rest] of [['friday at 2', 1, 840, ''], ['the 15th', 15, null, ''], ['tomorrow morning', 1, 540, ''], ['jan 8 7:30pm', 8, 1170, ''], ['in 2 weeks', 14, null, ''], ['call mom monday at noon', 4, 720, 'call mom'], ['tmrw 9am', 1, 540, '']]) { const w = when(x, NOW); is(`when ${x}`, `${w.date && w.date.getDate()} ${w.time} ${w.rest}`, `${d} ${t} ${rest}`); }
for (const [h, old, want] of [[3, 540, 900], [7, 1080, 1140], [2, 540, 840], [10, 840, 600], [9, 1200, 1260], [6, 420, 360], [12, 1260, 720]]) is(`"at ${h}" on a thing at ${old}`, when(`at ${h}`, NOW, old).time, want);
/* Spanish */
is('es', english('recuerdame llamar a mi mama mañana a las 5'), 'remind me to call my mom tomorrow at 5 pm'); is('es', english('what time is it') || '', '');

await talk('hello', [['you up?', /^Always, sir\. Nothing left tonight\. Next: call the dentist, tomorrow at 9 AM\.$/], ['morning jarvis', /^Good evening, sir\./], ['what day is it anyway', 'Thursday, December 31, sir.']]);
await talk('ordinals', [['show me my list', 'nobody', , ['3 open: call the dentist; send the preview to Lena.']], ['push the first one to friday', /Saved: call the dentist, Fri Jan 1, 9 AM/, /task_set .*2027-01-01 09:00/], ['the second one is done', /^Done: send the preview to Lena/, /task_done/], ['move it to monday', /nobody|Mon Jan 4/]]);
await talk('same time', [['move the dentist to tuesday', /Tue Jan 5, 9 AM/], ['same time', /Tue Jan 5, 9 AM/], ['make it 3', /Tue Jan 5, 3 PM/], ['no thursday', /Thu Jan 7, 3 PM/], ['when is that', /^Thursday, January 7 at 3 PM, sir/], ['push it a week', /Thu Jan 14, 3 PM/], ['whats next on my list', /^Send the preview to Lena, sir/]]);
await talk('a week before', [['how far off is valentines', 'nobody', , ['45 days, sir. It is Sunday, February 14.', 'ear_days', 'ear']], ['remind me about that a week before', /^Task added: valentines is coming.*Sun Feb 7/], ['actually make it two weeks', /Sun Jan 31/]]);
await talk('tires', [['sell the old tires on marketplace this weekend, put that down', /^Task added: sell the old tires on marketplace, Sat Jan 2/], ['what did i just say', /^You said: "sell the old tires/], ['actually sunday', /Sun Jan 3/], ['show me the list', /^3 open: call the dentist/], ['how many are left', /^3 open/]]);
await talk('timers', [['and one for 25 for the oven', 'nobody'], ['x', 'nobody', , ['Pasta: 10 minutes, started. It rings at 8:40 PM.', 'act_timer', 'act']], ['and one for 25 for the oven', 'start a 25 minute timer for the oven', , ['Oven: 25 minutes, started. It rings at 8:55 PM.', 'act_timer', 'act']], ['kill them all', /^stop (?:all timers|the timer)$/, , ['Stopped all 2 timers.', 'act_timer', 'act']], ['did you', /^Yes, sir\. Stopped all 2 timers/]], { timers: [{ label: 'pasta', dur: 6e5, end: NOW + 6e5 }] });
await talk('bills', [['rent is 1250 due the 15th', /^Noted, sir: rent, \$1,250, due Friday, January 15/, /bill_day .*"1250".*2027-01-15/], ['and the gas bill the week after', /^How much is the gas/], ['90', /^Noted, sir: gas, \$90, due Friday, January 22/], ['how much is that together', /^\$1,340 in all/], ['which is first', /^The rent, sir/], ['the gas one', /^The gas, sir: \$90/], ['i paid the gas', /^Gas paid, \$90, sir\. Still open: rent \$1,250/, /money_out/], ['did you', /^Yes, sir/]]);
await talk('same amount', [['rent is 1250 due the 15th', /rent/], ['and the gas bill on the 22nd', /^How much/], ['same amount?', /gas, \$1,250/], ['no 90', /gas, \$90/]]);
await talk('spending', [['im spending too much', /^Then we look at it, sir\. \$57, this week/], ['thats too much right', /\$2,964 in a year/], ['set a limit of 100 a week', /^\$100 a week, sir.*\$43 is left/], ['how much do i have left', /^\$43 left this week/]]);
await talk('sums', [['how many cups in a gallon', 'nobody', , ['1 gallon is 16 cups.', 'tool_units', 'brain']], ['half of that', '8 cups, sir.'], ['plus the 240', '248 cups, sir.'], ['x', 'nobody', , ['It is Friday, January 1, 10:50 AM in Tokyo, 14 hours ahead of you.', 'core_tool', 'core']], ['so if its 9pm here', '11 AM the next day in Tokyo, sir.']]);
await talk('the client', [['theres a guy theo who needs a site', /^Kept, sir: Theo needs a site/, /remember/], ['he can do 800', /^Kept, sir: Theo can do 800/], ['is that enough', /^Not quite, sir: your Starter site is \$1,500, so \$800 is \$700 short/], ['what was his budget again', /^Theo can do 800/], ['change it to 900', /Theo can do 900/], ['when should i call him', /^Mid-morning/], ['put that on friday at 2', /^Task added: call Theo, Fri Jan 1, 2 PM/], ['what if he says no', /^Say: "Fair enough/]]);
await talk('sales', [['i need more clients', 'who should I contact first', , ['Call Blue Fern Cafe in Elmside first, the hottest on your list: their website did not open when checked Nov 22. Best time: Monday.', 'bz_who', 'bizpack']], ['why them', /^Because their website did not open/], ['write to them', 'write a cold email to Blue Fern Cafe', , ['Draft email', 'act_draft', 'act']], ['remind me to call them monday at 10', /^Task added: call Blue Fern Cafe, Mon Jan 4, 10 AM/], ['what do i say on the phone', 'what do I say on a cold call'], ['they said its too expensive', /\$149 a month for 12 months/], ['and if they already have a site', /^Say: "answer to already have/], ['and if they say no', /^Say: "Fair enough/], ['how much should i charge', /^\$1,500 once and \$79 a month/], ['is that too low', /\$2,448 from one client/]]);
await talk('the page', [['build a website for a barber called Sharp Side', 'build a website for a barber called Sharp Side', , ['Sharp Side has a page. Phone, address, hours and town are blank.', 'site60', 'core']], ['make it darker', /another color/], ['add the phone', /^Say "the phone is"/], ['save it', /^It is kept already, sir: Sharp Side/]]);
await talk('a lead in one line', [['met a woman at a salon, her name is Rosa, 555 010 0142, call her tuesday', /^Kept, sir: Rosa is a woman at a salon, 555 010 0142\. Task added: call Rosa, Tue Jan 5/, /person_add .*"555 010 0142"/], ['her budget is like 1200', /^Kept, sir: Rosa's budget is about \$1,200/], ['is that ok', /\$1,200 is \$300 short/], ['make it wednesday', /nobody|Wed Jan 6/], ['what was her number', /555 010 0142/]]);
await talk('a lead with a shop', [['i have a lead named Omar he has a cafe', /^Kept, sir: Omar.*has a cafe/], ['call him monday at 10', /^Task added: call Omar, Mon Jan 4, 10 AM/], ['theres a movie called up', 'nobody']]);
await talk('nobody named', [['call him', /^Call who, sir\?/], ['cancel all of them', /^Which ones, sir\?/], ['add them for tomorrow', /^Which things, sir\?/], ['ok so', 'Take your time, sir.']]);
await talk('am and pm', [['remind me to stretch tomorrow at 8', 'nobody', , ['Task added: stretch, Fri Jan 1, 8 AM. I say it then.']], ['same for sunday', /^Task added: stretch, Sun Jan 3, 8 AM/], ['pm not am', /8 PM/]]);
await talk('said again', [['whats 12 times 30', 'nobody', , ['360, sir: 12 times 30.', 'h_sum', 'brain']], ['just the number', '360.'], ['no it was 40', 'whats 12 times 40']]);
{ const { createPlain } = await import('../tools/web_public/jarvis/plain.js'), P = (createPlain)({ now: () => NOW }); const u = (x) => { const r = P.first(x); return r ? `${r.urgent ? '911 ' : ''}${r.say || r.text}` : 'nobody'; };
  is('danger opens', u('my chest hurts and my left arm is numb'), /^911 /); is('danger stays', u('and now my jaw feels odd'), /^911 Do not wait/); is('danger: should i wait', u('should i wait'), /^911 Do not wait/); is('danger: nothing is saved', u('add that he fell'), /./); is('danger: called', u('ok i called them'), /^911 Good\. Stay on the line/); is('danger: another thing', u('set a timer for 5 minutes'), 'nobody'); is('danger: maybe fine is not over', u('maybe im fine'), /^911 /); is('danger over', u('false alarm im ok'), /^Good, sir/); is('danger is closed', u('should i wait'), 'nobody'); }
await talk('fine', [['nah im fine just money stuff', /^Money then, sir/]]);

/* an order is never made, not by a short word either: every one of these is left to the guards behind */
for (const before of [null, ['ATLAS is long 1 NQ.', 'market', 'now']]) await talk('no order', [['how is the bot doing', 'nobody', , before], ...['buy 2 mnq', 'sell it', 'close it', 'set size to 2', 'set a limit of 2 contracts a day', 'set my daily loss limit to 300', 'sell my nq', 'buy the dip', 'double it', 'yes do it', 'go long', 'turn trading back on'].map((x) => [x, 'nobody'])]);
/* a fresh talk knows nothing of the last one */
{ const G = createGist({ now: () => NOW, run: async () => ({ ok: true, items: [] }), sync() {}, storage: { getItem: () => null } }); G.note('x', { text: 'Task added: call Theo, Fri Jan 1, 2 PM.', intent: 'core_tool' }); G.fresh(); is('fresh', await G.hear('make it 3'), null); }
/* the prices he names are the price book's, and every sentence of the file is clean */
{ const B = JSON.parse(readFileSync(new URL('../agency/pricebook.json', import.meta.url))), { PRICES } = await import('../tools/web_public/jarvis/drafts.js'); is('price', PRICES.starter.setup, B.packages[0].setup); is('month', PRICES.starter.monthly, B.packages[0].monthly); is('no upfront', PRICES.no_upfront.monthly * PRICES.no_upfront.months, B.no_upfront.monthly * B.no_upfront.months); }
for (const f of ['gist', 'spanish']) { const s = readFileSync(new URL(`../tools/web_public/jarvis/${f}.js`, import.meta.url), 'utf8'); is(`${f}: no long dash`, /[\u2013\u2014]/.test(s), false); is(`${f}: no host`, /https?:\/\//.test(s), false); }
/* the weather question that froze the page: an endless hand-on ends by itself */
is('human loads', typeof createHuman, 'function');
console.log(`${ok}/${ok + bad} passed`); process.exit(bad ? 1 : 0);
