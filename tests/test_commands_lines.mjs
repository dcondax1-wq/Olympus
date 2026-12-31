// What he says on any Olympus page and in the house -> the right action (12-30, lane commands). node tests/test_commands_lines.mjs   (a second)
import * as D from '../tools/web_public/jarvis/anywhere-do.js';
import * as H from '../tools/web_public/jarvis/anywhere-house.js';
import * as W from '../tools/web_public/jarvis/anywhere-wake.js';
let bad = 0, n = 0; const eq = (name, got, want) => { n++; const g = JSON.stringify(got), w = JSON.stringify(want); if (g !== w) { bad++; console.log(`[FAIL] ${name}\n   got ${g}\n   want ${w}`); } };
const page = { pages: ['Home', 'Money', 'Planner', 'Trading', 'Bills', 'Prop accounts', 'NQ desk'].map((name) => ({ name, href: 'http://x/' + name })), tabs: ['Today', 'Week', 'History'], links: ['Trade log', 'Start the bot', 'Garden proposal'] };
const mem = { say: { 'movie night': { run: 'Dim' }, 'morning check': { ask: 'How are my accounts?' } } };
/** one word for what would happen: house first, then the page, else '-' = a question for the mind, no action */
const act = (t) => { const s = D.fix(t); if (D.noise(s)) return 'noise'; const h = H.parse(s, mem); if (h) return h.no ? 'no' : h.teach ? `teach:${h.teach}>${h.run || h.ask}` : h.forget ? 'forget:' + h.forget : h.taught ? 'taught' : h.ask ? 'ask:' + h.ask : `run:${h.name}${h.input ? '|' + h.input : ''}${h.to ? '|' + h.to : ''}`;
  const c = D.parse(s, page); if (!c) return '-'; const v = c.name ?? c.n ?? c.q ?? c.to ?? c.by ?? c.how ?? (c.on === undefined ? undefined : c.on ? 'on' : 'off'); return c.do + (v === undefined ? '' : ':' + v); };
const LINES = `
take me to the bottom = scroll:bottom | a little further down = scroll:1 | that's too small = size:1 | I can't see that = size:1 | the last one = nth:-1 | the second one = nth:2 | never mind that = never | the last trade = - | how is at las doing = -
lights on in the kitchen = run:Kitchen Lights On | wake me up at half past six = run:Set Alarm|6:30 AM | wake me at quarter to seven = run:Set Alarm|6:45 AM | set an alarm for seven thirty = run:Set Alarm|7:30 AM | take me home = run:Drive Home | play jazz = run:Play Music|jazz
resume the bots = - | flatten everything = - | go live = - | confirm payout = - | turn trading back on = - | sell everything = - | turn off the bots and the lights = - | navigate to buy groceries = -
go back = back | JARVIS, go back please = back | take me back = back | previous page = back | go forward = forward
next one = step:1 | next = step:1 | show me the next trade = step:1 | previous one = step:-1 | the one before = step:-1
scroll down = scroll:1 | scroll up a bit = scroll:-1 | keep scrolling = scroll:1 | a bit further = scroll:1 | go to the top = scroll:top | scroll to the bottom = scroll:bottom | back to the top = scroll:top | to the end of the page = scroll:bottom | page down = scroll:1
bigger = size:1 | make it bigger = size:1 | make the text a bit larger = size:1 | I can't read this = size:1 | zoom in = size:1 | smaller = size:-1 | zoom out a little = size:-1 | it's too big = size:-1 | normal size = size:0
light mode = look:light | make it dark = look:dark | go dark = look:dark | switch to the light theme = look:light | dark mode please = look:dark
open the third one = nth:3 | open the second = nth:2 | tap number 4 = nth:4 | open the last one = nth:-1 | show me the first trade = nth:1 | open the 5th one = nth:5 | click on the third link = nth:3 | choose the second card = nth:2
open money = page:Money | go to the planner = page:Planner | take me to trading = page:Trading | show me my bills = page:Bills | hey JARVIS, open the NQ desk = page:NQ desk | open the week tab = tab:Week | switch to history = tab:History | go to today = tab:Today | open the trade log = link:Trade log | pull up the garden proposal = link:Garden proposal
read this page to me = read | read it out loud = read | read me everything = read | read the page aloud = read
explain this chart = chart | what does this graph mean = chart | what is this chart showing = chart
compare it with last week = compare:last week | how does this compare to yesterday = compare:yesterday
only show me ATLAS = filter:atlas | filter by funded = filter:funded | show everything again = filter: | clear the filter = filter:
find the payout rule on this page = find:payout rule | scroll to the rules section = find:rules | where is the floor on this page = find:floor
open the details = unfold | show more = unfold | refresh = reload | reload the page = reload | close = close | that's all = close
never mind = never | forget it = never | cancel that = never | scratch that = never | undo that = undo | undo = undo | put it back = undo
what can I say here = can | what can I say = can | show me the commands = can | help me = can
I'm driving = drive:on | driving mode = drive:on | hands free mode = drive:on | I'm parked = drive:off | stop driving mode = drive:off
listen for hey JARVIS = wake:word | turn on hey JARVIS = wake:word | hey JARVIS on = wake:word | listen for two claps = wake:claps | turn on two claps = wake:claps | stop listening = wake:off | turn off hey JARVIS = wake:off | claps off = wake:off
lights off = run:Lights Off | turn off the lights = run:Lights Off | turn the lights on = run:Lights On | JARVIS, lights = run:Lights On | bedroom lights off = run:Bedroom Lights Off | turn on the kitchen lights = run:Kitchen Lights On | turn off the lights in the living room = run:Living Room Lights Off | lights out = run:Lights Off | dim the lights = run:Lights Dim | lights to 30 percent = run:Lights To|30 | set the lights to 80 = run:Lights To|80
set the thermostat to 70 = run:Set Temperature|70 | heat to 68 degrees = run:Set Temperature|68 | movie night = run:Dim | bedtime = run:Bedtime | I'm home = run:I Am Home | I'm leaving = run:I Am Leaving
play something calm = run:Play Music|calm | play some jazz = run:Play Music|jazz | put on some music = run:My Music | play music = run:My Music | play my workout playlist = run:Play Music|my workout playlist | pause the music = run:Pause Music | next song = run:Next Song | skip this song = run:Next Song | resume the music = run:Resume Music
do not disturb = run:Do Not Disturb On | turn on do not disturb = run:Do Not Disturb On | turn off do not disturb = run:Do Not Disturb Off | wake me at 7 = run:Set Alarm|7:00 AM | wake me up at 6:30 am = run:Set Alarm|6:30 AM | set an alarm for 9 pm = run:Set Alarm|9:00 PM
drive home = run:Drive Home | navigate home = run:Drive Home | directions to the airport = run:Maps|airport | drive me to a hardware store = run:Maps|hardware store | flashlight on = run:Flashlight On | turn off the flashlight = run:Flashlight Off
run the shortcut dim = run:Dim | run my evening shortcut = run:Evening | when I say good vibes, run Party Lights = teach:good vibes>Party Lights | when I say morning check, ask how are my accounts = teach:morning check>how are my accounts | morning check = ask:How are my accounts? | forget movie night = forget:movie night | what phrases do you know = taught
unlock the front door = no | open the garage = no | when I say go time, run start bot = no | when I say stop, run Dim = no | run the shortcut buy nq = no
`;
/* these must do NOTHING on the page or in the house: '-' goes to the mind as a question, 'noise' is asked by nobody */
const NOTHING = `buy one NQ | sell everything | arm the bot | start the bot | open start the bot | stop ATLAS | close my position | send the email | delete the last trade | pay the bill | don't open money | do not scroll down | never go back there | don't turn off the lights | the lights were off when I came home | I opened the third one yesterday | how big is the next payout | is the market going down | what did the last one make | who opened the door | should I play it safe today | is it dark outside in winter | what is a light trading day | how do I undo a bad month | I read this page yesterday and it was wrong | tell me about the top of the range | what comes back after a drawdown | the next one is on Friday | click pay | reset the account`.split(' | ');
const NOISE = ['um', 'uh huh', '...', 'mm hmm', '[music]', 'the', 'hmm', ''];
const L = LINES.trim().split('\n').flatMap((l) => l.split(/ \| /)).reduce((a, x) => { if (/ = /.test(x)) a.push(x); else a[a.length - 1] += '|' + x; return a; }, []).map((x) => { const i = x.lastIndexOf(' = '); return [x.slice(0, i), x.slice(i + 3)]; });
for (const [q, want] of L) eq(q, act(q), want); for (const q of NOTHING) eq('nothing: ' + q, act(q), '-'); for (const q of NOISE) eq('noise: ' + q, act(q), 'noise');
const lines = n;
/* mishearings and corrections */
for (const [a, b] of [['how is at last doing', 'how is ATLAS doing'], ['at last account', 'ATLAS account'], ['at last I am home', 'at last I am home'], ['how is the larry or', 'how is Zlarior'], ['what is m n q', 'what is MNQ'], ['open call she', 'open Kalshi'], ['hey travis open money', 'hey JARVIS open money'], ['is the pay out near', 'is the payout near'], ['travis scott songs', 'travis scott songs']]) eq('fix: ' + a, D.fix(a), b);
eq('learned word', D.fix('how is sellery doing', { sellery: 'Zlarior' }), 'how is Zlarior doing');
eq('no, I said', D.mend('how is at loss doing', D.correction('no, I said ATLAS')), 'how is ATLAS doing'); eq('not X, Y', D.mend('open the larry page', D.correction('not larry, Zlarior')), 'open the Zlarior page'); eq('I said Y not X', D.correction('I said room not broom'), { right: 'room', wrong: 'broom' });
eq('a whole new sentence', D.mend('open money', D.correction('no, I meant open the planner')), 'open the planner'); eq('no correction', D.correction('no'), null); eq('keeps a name', D.learnable({ wrong: 'larry', right: 'Zlarior' }), true); eq('never an order word', D.learnable({ wrong: 'bye', right: 'buy' }), false); eq('never an everyday word', D.learnable({ wrong: 'the', right: 'ATLAS' }), false);
/* two in one sentence */
const also = (s) => !!H.parse(s, mem), S = (t) => D.split(t, page, also);
eq('two commands', S('go back and scroll down'), ['go back', 'scroll down']); eq('a command, then a question', S('open money and tell me what came in'), ['open money', 'tell me what came in']); eq('house and page', S('lights off and go dark'), ['lights off', 'go dark']); eq('three', S('scroll down, make it bigger and go dark'), ['scroll down', 'make it bigger', 'go dark']);
eq('one question stays one', S('how are ATLAS and Zlarior'), ['how are ATLAS and Zlarior']); eq('an order is never the second half', S('open money and buy one NQ').length, 1); eq('two topics stay whole', S('compare it with today and yesterday'), ['compare it with today and yesterday']);
/* the ten best */
const ten = D.can({ ...page, charts: 1, nums: 3, items: 5, search: true, long: true, good: true, p: 0, q: 'How are my accounts?' }, {}); eq('ten', ten.length, 10); eq('learns what he uses', D.can({ ...page, items: 5 }, { house: 9 })[0], 'Lights off'); eq('Personal: nothing that reads it', D.can({ p: 2, charts: 1, nums: 3 }, {}).filter((x) => /read|looking|compare/i.test(x)), []);
for (const s of ten.filter((x) => !/^(What am|Is that|How are)/.test(x))) eq('it can do what it offers: ' + s, S(s).every((p, i) => i || act(p) !== '-'), true);
/* the house: first use, then by name */
const m = {}, st = { getItem: (k) => m[k] ?? null, setItem: (k, v) => { m[k] = v; } }, h = H.createHouse({ storage: st }); let r = h.hear('lights off');
eq('first time: what to make, nothing runs', [!!r.first, !!r.run, /"Lights Off"/.test(r.text)], [true, false, true]); h.made('Lights Off'); r = h.hear('turn off the lights'); eq('then it runs by name', [r.run, /done/i.test(r.text)], ['shortcuts://run-shortcut?name=Lights%20Off', false]);
h.hear('when I say movie night, run Dim'); eq('learned', h.hear('movie night').name, 'Dim'); eq('a learned phrase cannot be __proto__', h.hear('constructor'), null); h.hear('forget movie night'); eq('forgotten', h.hear('movie night').name, 'Movie Night');
eq('storage closed: said so', /does not let me/.test(H.createHouse({ storage: { getItem: () => null, setItem() { throw 1; } } }).hear('when I say good vibes, run Party').text), true); eq('text goes in encoded', H.link('Play Music', 'a&b=c'), 'shortcuts://run-shortcut?name=Play%20Music&input=text&text=a%26b%3Dc');
/* the wake word */
for (const [t, w] of [['hey JARVIS', { rest: '' }], ['Hey Jarvis, how is ATLAS', { rest: 'how is ATLAS' }], ['okay jervis lights off', { rest: 'lights off' }], ['so I said hey jarvis open money', { rest: 'open money' }], ['jarvis open money', { rest: 'open money' }], ['I was telling her about jarvis', null], ['hey there', null], ['harvest day', null]]) eq('wake: ' + t, W.means(t), w);
console.log(`${lines} spoken lines (${NOTHING.length + NOISE.length} do nothing), ${n - lines} more checks, ${bad} failed`); process.exit(bad ? 1 : 0);
