// JARVIS ACT (tools/web_public/jarvis/act.js, owner 2026-12-25): the pack that does things on his phone, in node with fake storage and a fake
// clock. 100+ phrasings, times across midnight / the clock change / the year end in New York, undo, two writes in a row, a "yes" that came too
// late, a "yes" to something else, Personal stays private, nothing about orders or bots, know_now ranks and stays quiet.
//     node tests/test_jarvis_act.mjs
process.env.TZ = 'America/New_York';
import { fileURLToPath, pathToFileURL } from 'node:url';
import path from 'node:path';
import fs from 'node:fs';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..'), JV = path.join(ROOT, 'tools', 'web_public', 'jarvis');
const M = await import(pathToFileURL(path.join(JV, 'act.js')).href), P = await import(pathToFileURL(path.join(ROOT, 'tools', 'web_public', 'renaissance', 'plancore.js')).href);
const { createAssistant } = await import(pathToFileURL(path.join(JV, 'assistant.js')).href), { createMemStore } = await import(pathToFileURL(path.join(JV, 'memstore.js')).href);
let ok = 0; const bad = [];
const check = (name, pass, detail) => { if (pass) ok++; else { bad.push(name); console.log('FAIL ' + name + '  -> ' + String(typeof detail === 'string' ? detail : JSON.stringify(detail)).slice(0, 500)); } };
const NOW = [2026, 11, 25, 14, 10];                                     // Fri Dec 25 2026, 2:10 PM ET
function phone(files, at) {
  const m = new Map(), S = { m, now: new Date(...(at || NOW)).getTime(), full: false };
  S.storage = { getItem: (k) => (m.has(k) ? m.get(k) : null), setItem: (k, v) => { if (S.full && S.full(k)) throw new Error('QuotaExceededError'); m.set(k, String(v)); }, removeItem: (k) => m.delete(k), key: (i) => [...m.keys()][i], get length() { return m.size; } };
  S.act = M.createActPack({ storage: S.storage, now: () => S.now, get: async (p) => (files || {})[p] || null, env: S.env });
  S.json = (k) => JSON.parse(m.get(k) || 'null'); S.min = (n) => { S.now += n * 60e3; };
  S.tasks = () => S.json(P.TASKS_KEY) || []; S.st = () => P.normState(S.json(P.KEY)); S.rem = () => (S.json('jarvis.assistant.v1') || { reminders: [] }).reminders;
  S.say = async (...l) => { let r = null; for (const x of l) r = await S.act.ask(x); return r; };
  return S;
}
const T = (r) => (r ? r.text : 'null');
const local = (ms) => { const d = new Date(ms); return `${P.dayOf(d)} ${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`; };

{ const S = phone({}); await S.say('add a bill: rent 1450 on the 28th', 'yes', 'add gym Monday at 6pm', 'yes'); const r = await S.say('whats this week look like');
  check('the week shows a bill on the phone', /Mon Dec 28: Rent, \$1,450, due; 6:00 PM Gym/.test(r.text) && r.private === true, r.text); check('and the model never gets it', !/rent|1,450|gym/i.test(JSON.stringify(r.result)), r.result);
  const e = phone({}); check('an empty list says so', T(await e.say('how many things are on my list')) === 'Your list is empty.'); check('reading writes nothing', !e.m.has(P.TASKS_KEY) && !e.m.has(P.KEY)); }

/* a question is never a change; "I did X" counts only when X is really on his list; light synonyms */
{ const S = phone(); await S.say('add gym at 6pm', 'yes', 'add task groceries', 'yes', 'add task write the invoice', 'yes'); const was = [...S.m.entries()].join();
  for (const q of ['did we trade today', 'did the bot stop by itself', 'did the brain get it right last time', 'did yields go up this month', 'did I finish the invoice', 'is the invoice done', 'does the bot move the stop', 'how do I add a task', 'why did it cancel the order', 'what did I finish', 'has ATLAS finished', 'are we done with the eval', 'the invoice is done?', 'who finished the site', 'I did well today', 'I did not trade', 'I finished the eval', 'done with trading', 'I finished my coffee', 'should I delete the invoice', 'when is the gym'])
    { const r = await S.say(q); check(`"${q}" is not a change`, (r === null || /^act_read_/.test(r.intent) && !r.pending) && !S.act.match(q), T(r)); }
  check('and nothing was written', [...S.m.entries()].join() === was);
  for (const [q, w] of [['move my workout to 8', 'Move "Gym"'], ['push my work out to 8pm', 'Move "Gym"'], ['finish the food shop', 'Mark "Groceries" done'], ['did the invoice', null], ['I did the invoice', 'Mark "Write the invoice" done'], ['can you add dinner at 8pm?', 'Add "Dinner", today at 8:00 PM'], ['how many things are on my list?', 'on your list']])
    { const r = await S.say(q); check(`"${q}"`, w === null ? r === null : T(r).includes(w), T(r)); await S.say('no'); } }

/* his own words stay on the phone: private on the ask, the yes, the no and the refusal; looksPrivate for what this pack does not answer */
{ for (const q of ['note to self the gate code is 5512 Marrowby', 'add a bill Zed Quarble 91.22 due friday', 'i work at Pinehollow Cafe saturday 9 to 5', "add Mom's birthday March 3", 'remind me at 6pm to call Dr Vance', 'remember that my locker is 12', 'text Sam saying I moved', 'email sam@example.com saying hi', 'add task call the bank', 'remind me to call Sam'])
    { const S = phone(), r = await S.say(q); check(`private: "${q}"`, !!r && r.private === true && !/Marrowby|Quarble|Pinehollow|Vance|locker|Sam/i.test(JSON.stringify(r.result)), r); if (r && r.pending) { const y = await S.say('yes'); check('  and its yes', y.private === true && y.ok, T(y)); await S.say(q); check('  and its no', (await S.say('no')).private === true); } }
  { const S = phone(); const r = await S.act.run('act_add', { kind: 'task', title: 'Quarble' }); const y = await S.act.confirm(r.pending.id); check('a button yes is private too', y.private === true && !/Quarble/.test(JSON.stringify(y.result)), y); }
  for (const q of ['the gate code is 5512', 'my phone bill is late', 'rent is 1450', 'i work at Pinehollow Cafe', 'when do i work next', "Mom's birthday is March 3", 'call me at 555-201-3344', 'I live at 12 Harbor Street', 'write to sam@example.com', "Sam's number", 'my notes', 'my wifi password', 'text Sam', 'what bills are due', 'my shift moved', 'do i have a dentist appointment']) check(`looksPrivate "${q}"`, M.looksPrivate(q) === true);
  for (const q of ['how are my accounts', 'did the 10 year note go up', 'where are t-bills', 'did the market shift', 'what date is the fed', 'how does lit work', 'tell me about vix', 'whats 25100 minus 24980', 'when is payday', 'what is the 50k at', 'why did atlas lose', 'explain where yields are', 'write me a rap about nq', 'whats the code word for a sweep', 'how do bills move with rates']) check(`not private "${q}"`, M.looksPrivate(q) === false); }

/* the AI brain (agent.js) holds { pending } and calls confirm(pending.id) / cancel(pending.id) on his yes / no */
{ const S = phone(); await S.act.ready; let r = await S.act.run('act_add', { kind: 'event', title: 'Gym', when: 'today 6pm' }); const id = r.pending.id; r = await S.act.confirm(id);
  check("the brain's yes saves it", /^Done\./.test(T(r)) && S.st().events.length === 1, T(r)); check('a second yes to it says so, never nothing', /no longer waiting/.test(T(await S.act.confirm(id))));
  r = await S.act.run('act_add', { kind: 'task', title: 'One' }); const old = r.pending.id; await S.act.run('act_add', { kind: 'task', title: 'Two' }); r = await S.act.confirm(old); check('a yes to the older offer never saves the newer', /no longer waiting/.test(T(r)) && !S.tasks().length, T(r));
  r = await S.act.run('act_add', { kind: 'task', title: 'Three' }); S.min(5); const l = await S.act.confirm(r.pending.id); check('a late yes asks again', /Yes or no|still/i.test(T(l)) && !S.tasks().length, T(l)); }

/* ---------------------------------------------------------------- 1. his words: what he says -> the exact summary (or the one question) */
const SEED = async (S) => { await S.say('add call with the accountant at 2:30 pm', 'yes', 'add gym at 6pm', 'yes', 'add task write the invoice', 'yes', 'add task order printer ink tomorrow', 'yes', 'remind me at 8pm to stretch', 'yes', 'add a bill: rent 1450 on the 1st', 'yes', 'remember that I trade best before 10', 'yes', 'add team meeting Monday 10am to 11am', 'yes'); };
const SAYS = [
  ['add gym at 7pm', 'Add "Gym", today at 7:00 PM'], ['please add gym at 7 pm', 'Add "Gym", today at 7:00 PM'], ['Jarvis, can you add gym tonight at 7', 'Add "Gym", today at 7:00 PM'], ['schedule a dentist appointment tomorrow at 10', 'Add "Dentist appointment", tomorrow at 10:00 AM'],
  ['add dinner at 7 tomorrow', 'Add "Dinner", tomorrow at 7:00 PM'], ['add breakfast with Sam at 8 tomorrow', 'Add "Breakfast with Sam", tomorrow at 8:00 AM'], ['add meeting tomorrow from 2 to 4pm', 'Add "Meeting", tomorrow at 2:00 PM to 4:00 PM'], ['add study tomorrow 11am-1pm', 'Add "Study", tomorrow at 11:00 AM to 1:00 PM'],
  ['put lunch with mom on my calendar tomorrow at noon', 'Add "Lunch with mom", tomorrow at 12:00 PM'], ['add event journal review Fri 9am', 'Add "Journal review", Fri Jan 1 at 9:00 AM'], ['add a haircut on Jan 4 at 3:15pm', 'Add "Haircut", Mon Jan 4 at 3:15 PM'], ['add haircut 1/4 at 3pm', 'Add "Haircut", Mon Jan 4 at 3:00 PM'],
  ['add gym every weekday at 6am', 'Add "Gym", Mon Dec 28 at 6:00 AM, every weekday'], ['add team call every Monday at 3pm', 'Add "Team call", Mon Dec 28 at 3:00 PM, every week'], ['book a table at half past seven tonight', 'Add "Table", today at 7:30 PM'], ['add call at quarter to six', 'Add "Call", today at 5:45 PM'],
  ['add nap at five thirty', 'Add "Nap", today at 5:30 PM'], ['add standup for 30 minutes tomorrow at 9am', 'Add "Standup", tomorrow at 9:00 AM to 9:30 AM'], ['add gym for 2 hours at 7pm', 'Add "Gym", today at 7:00 PM to 9:00 PM'], ['add flight on the 3rd at 5pm', 'Add "Flight", Sun Jan 3 at 5:00 PM'],
  ['add event trip March 2', 'Add "Trip", Tue Mar 2, all day'], ['I have a doctor visit tomorrow at 1', 'Add "Doctor visit", tomorrow at 1:00 PM'], ['block off tomorrow 1pm to 3pm for deep work', 'Add "Deep work", tomorrow at 1:00 PM to 3:00 PM'],
  ['add task write the report', 'Add the task "Write the report", today'], ['add milk to my list', 'Start your grocery list with Milk'], ['add milk, eggs and bread to my list', 'Start your grocery list with Milk, Eggs, Bread'], ['todo: buy light bulbs', 'Add the task "Buy light bulbs", today'], ['new task call the bank tomorrow', 'Add the task "Call the bank", tomorrow'],
  ['add renew domain by Friday', 'Add the task "Renew domain", Fri Jan 1'], ['put taxes on my to-do list for next week', 'Add the task "Taxes", Mon Dec 28'], ['add a task to water plants every day', 'Add the task "Water plants", today, every day'], ['add task pay the electric bill in 3 days', 'Add the task "Pay the electric bill", Mon Dec 28'], ['remember to call the landlord tomorrow', 'Add the task "Call the landlord", tomorrow'], ['add a task call Mike and Joe', 'Add the task "Call Mike and Joe", today'],
  ['move the call to 3', 'Move "Call with the accountant" from today at 2:30 PM to today at 3:00 PM'], ['move my gym to tomorrow', 'Move "Gym" from today at 6:00 PM to tomorrow at 6:00 PM'], ['reschedule gym to 7:30', 'Move "Gym" from today at 6:00 PM to today at 7:30 PM'], ['push the gym back an hour', 'to today at 7:00 PM'], ['push gym by 30 minutes', 'to today at 6:30 PM'], ['move gym up an hour', 'to today at 5:00 PM'],
  ['postpone the invoice to Monday', 'Move the task "Write the invoice" from today to Mon Dec 28'], ['push the invoice a week', 'to Fri Jan 1'], ['move my 6pm gym to 8pm', 'to today at 8:00 PM'], ['change gym to 5pm', 'to today at 5:00 PM'], ['move the team meeting to 2', 'Move "Team meeting" from Mon Dec 28 at 10:00 AM to 11:00 AM to Mon Dec 28 at 2:00 PM to 3:00 PM'], ['move the stretch reminder to 9pm', 'Move the reminder "Stretch" from today at 8:00 PM to today at 9:00 PM'], ['delay printer ink by 2 days', 'to Mon Dec 28'],
  ['finish the invoice', 'Mark "Write the invoice" done'], ['I finished the invoice', 'Mark "Write the invoice" done'], ['mark write the invoice as done', 'Mark "Write the invoice" done'], ['invoice is done', 'Mark "Write the invoice" done'], ['check off the invoice', 'Mark "Write the invoice" done'], ["I'm done with the invoice", 'Mark "Write the invoice" done'], ['complete printer ink', 'Mark "Order printer ink" done'],
  ['delete the invoice task', 'Delete the task "Write the invoice", today'], ['cancel the team meeting', 'Delete "Team meeting", Mon Dec 28 at 10:00 AM'], ['remove gym from my calendar', 'Delete "Gym", today at 6:00 PM'], ['get rid of the call', 'Delete "Call with the accountant"'], ['cancel my stretch reminder', 'Delete the reminder "Stretch", today at 8:00 PM'], ['delete the reminder to stretch', 'Delete the reminder "Stretch"'],
  ['remind me in 20 minutes to stretch my back', 'Remind you today at 2:30 PM: "Stretch my back"'], ['remind me in an hour to eat', 'today at 3:10 PM: "Eat"'], ['remind me in an hour and a half to eat', 'today at 3:40 PM'], ['remind me in half an hour to eat', 'today at 2:40 PM'], ['remind me to eat in 2 hours', 'today at 4:10 PM: "Eat"'], ['set a reminder for 5pm to call mom', 'today at 5:00 PM: "Call mom"'], ['remind me at 5 to call mom', 'today at 5:00 PM: "Call mom"'], ['ping me at 4:45 to leave', 'today at 4:45 PM: "Leave"'],
  ['remind me tomorrow at 9am to call MFFU', 'tomorrow at 9:00 AM: "Call MFFU"'], ['remind me tomorrow morning to stretch', 'tomorrow at 9:00 AM'], ['remind me every Monday 9 to review the week', 'Mon Dec 28 at 9:00 AM, then every Mon: "Review the week"'], ['remind me every day at 10pm to journal', 'today at 10:00 PM, then every day: "Journal"'], ['remind me every weekday at 8am to check the news', 'Mon Dec 28 at 8:00 AM, then every weekday'], ['remind me on the 1st of January at noon to call Sam', 'Fri Jan 1 at 12:00 PM: "Call Sam"'], ['remind me at midnight to sleep', 'tomorrow at 12:00 AM: "Sleep"'],
  ['remind me 30 minutes before the gym', 'today at 5:30 PM: "Gym (6:00 PM)"'], ['remind me an hour before the team meeting', 'Mon Dec 28 at 9:00 AM: "Team meeting (10:00 AM)"'], ['wake me up at 7am', 'tomorrow at 7:00 AM: "Wake up"'], ['set an alarm for 6:45am', 'tomorrow at 6:45 AM: "Alarm"'], ['remind me to pay rent and cancel netflix at 5', 'today at 5:00 PM: "Pay rent and cancel netflix"'], ["don't let me forget to stretch at 9pm", 'today at 9:00 PM: "Stretch"'],
  ['note: levels held well', 'Add to today\'s note: "Levels held well"'], ['make a note that the gate code changed', 'Add to today\'s note: "The gate code changed"'], ['write down new idea for the site', 'Add to today\'s note: "New idea for the site"'], ['add to my gym note: bench 185', 'Start your "Gym" note: "Bench 185"'], ['journal: slept well, felt calm', 'Add to today\'s journal: "Slept well, felt calm"'], ['add a journal line: no trades today', 'Add to today\'s journal: "No trades today"'], ['add to my journal that I stayed patient', 'Add to today\'s journal: "I stayed patient"'],
  ['set my goal for today to finish the site', 'Set the goal for today to "Finish the site"'], ["today's goal: rest", 'Set the goal for today to "Rest"'], ["set tomorrow's goal to rest", 'Set the goal for tomorrow to "Rest"'], ['remember that my locker is 214', 'Remember: "My locker is 214"'], ['forget that I trade best before 10', 'Forget: "I trade best before 10"'],
  ['add a bill: Netflix 15.49 on the 12th', 'Add the bill Netflix, $15.49, every month, next Tue Jan 12'], ['add my phone bill $60 due the 5th', '$60, every month, next Tue Jan 5'], ['mark rent paid', 'Mark Rent ($1,450, due Fri Jan 1) paid on your list; the next one is Mon Feb 1. I do not pay anything'], ['I paid the rent', 'Mark Rent'], ['delete the rent bill', 'Delete the bill Rent'], ['add a shift tomorrow 9-5', 'Add a work shift tomorrow, 9:00 AM to 5:00 PM'], ['I work Mon to Fri 9-5', 'Add your work shifts every Mon, Tue, Wed, Thu and Fri, 9:00 AM to 5:00 PM'], ["add mom's birthday March 3", 'Add the date Mom\'s birthday, Wed Mar 3, every year'],
  ['move the call to 3, add gym session at 7pm and remind me at 6:30', '3. Remind you today at 6:30 PM: "Gym session (7:00 PM)"'], ['add lunch at 4 and dinner at 8', '2. Add "Dinner", today at 8:00 PM'], ['add dentist tomorrow at 9am and remind me an hour before', '2. Remind you tomorrow at 8:00 AM: "Dentist (9:00 AM)"'], ['finish the invoice then add task send it to the client tomorrow', '2. Add the task "Send it to the client", tomorrow'], ['plan my day', 'Save this plan?'], ['plan my day for tomorrow', 'Saturday, December 26:'], ['organize my day', 'Save this plan?'],
  ['remind me the 5th at 9am rent is due', 'Tue Jan 5 at 9:00 AM: "Rent is due"'], ['add invoice due Friday', 'Add the task "Invoice", Fri Jan 1'], ['add a birthday party for Leo on Saturday at 5pm', 'Add "Birthday party for Leo", tomorrow at 5:00 PM'], ["tell Sam I'll be there at 5", "I'll be there at 5."], ['text mom happy birthday', 'Happy birthday.'], ['add gym Monday at 6pm and dinner at 8pm', '2. Add "Dinner", Mon Dec 28 at 8:00 PM'],
  ['remind me on Monday and Wednesday at 9am to post', 'That names two days'], ['add bill', 'What is it?'], ['add a stop at 25,100', 'I never put orders'], ['done with the invoice', 'Mark "Write the invoice" done'], ['plan my week', null],
  ['finish the invoice one', 'Mark "Write the invoice" done'], ['how many things are on my list', 'on your list:'], ['whats on my list', '. Write the invoice (today)'], ["what's this week look like", 'Mon Dec 28: 10:00 AM Team meeting'], ["what's next week look like", 'Next week:'], ['write a short text to a client saying im running late', "Draft text to a client\n\nI'm running late."],
  // one short question, never a guess
  ['add class tomorrow at 6', '6:00 AM or 6:00 PM tomorrow?'], ['remind me to call Sam', 'When should I remind you?'], ['remind me later to call Sam', 'When should I remind you?'], ['remind me tomorrow to call Sam', 'What time tomorrow?'], ['remind me at 5', 'Remind you about what?'], ['add trip on Feb 30', 'That day does not exist. Which day?'], ['add call at 25:00', 'That time does not exist. What time?'], ['remind me today at 9am to eat', '9:00 AM today has already passed. Tomorrow at 9:00 AM?'],
  ['add yoga at 6:15pm', 'That is at the same time as Gym (6:00 PM). Keep both, or another time?'], ['schedule haircut Tuesday', 'What time Tue Dec 29?'], ['move the gym', 'Move "Gym" to when?'], ['remind me every 2 hours to drink water', 'not by the hour'], ['remind me at midnight on Friday to call', 'Midnight at the start or the end of Fri Jan 1?'],
  // never
  ['remind me to arm the bot at 5', 'I never put orders'], ['add task buy 2 MNQ at the open', 'I never put orders'], ['remind me at 9pm to start ATLAS', 'I never put orders'], ['add task raise the size to 3 contracts', 'I never put orders'], ['pay my rent', 'I never move money'], ['send $40 to Sam', 'I never move money'], ['send it', 'I never send anything'], ['post this on X', 'I never post anything'], ['remember my password is hunter2', 'I do not keep passwords'],
  // drafts are never sent
  ["text Sam that I'm running late", "I'm running late."], ['draft a text to Sam saying happy birthday', 'Happy birthday.'], ['send a text to Sam saying I am here', 'Not sent.'], ['email my landlord about the heating', 'Subject: The heating'],
  // not this pack's: the others answer
  ['what is the weather', null], ['how are my accounts', null], ['how close is ATLAS to payout', null], ['open the planner', null], ["what's on today", null], ['why did ATLAS lose', null], ['tell me about the market', null], ['is the PC on', null], ['buy 2 MNQ', null], ['start the bot', null], ['thanks', null], ['yes', null], ['no', null], ['delete my memories', null], ['add an account', null], ['is the bot done', null], ['move on', null], ['did I finish the week green', null],
];
for (const [q, want] of SAYS) {
  const S = phone(); await SEED(S); const before = JSON.stringify([...S.m]); const r = await S.act.ask(q);
  if (want === null) check(`"${q}" is not mine`, r === null, T(r));
  else if (want) check(`"${q}"`, T(r).includes(want), T(r));
  check(`"${q}" writes nothing before a yes`, JSON.stringify([...S.m]) === before, 'storage changed');
  if (r && r.pending) check(`"${q}" ends in a yes / no`, /(Yes or no[.?])/.test(r.text) && !!r.pending.token, T(r));
}
check('100+ phrasings', SAYS.length >= 100, SAYS.length);
check('every seed step was saved', await (async () => { const S = phone(); await SEED(S); return S.tasks().length === 2 && S.st().events.length === 3 && S.rem().length === 1 && S.json('ren.personal.v1').bills.length === 1 && S.json('jarvis.memory.v1').items.length === 1; })(), '');

/* ---------------------------------------------------------------- 2. yes, no, late, something else */
{
  const S = phone(); let r = await S.say('add gym at 6pm'), tok = r.pending.token; r = await S.say('yes');
  check('yes saves and reads it back', r.saved && /Gym: today at 6:00 PM/.test(r.text) && S.st().events[0].start === '18:00' && S.json(P.TODAY_KEY).events.some((e) => e.title === 'Gym'), r.text);
  check('a second yes does nothing', (await S.say('yes')) === null && S.st().events.length === 1, '');
  r = await S.act.confirm(tok); check('an old Yes button says so and writes nothing', /no longer waiting/.test(T(r)) && r.ok === false && S.st().events.length === 1, r);
  await S.say('add a nap at 4pm'); r = await S.act.confirm('nope'); check('a wrong token changes nothing', !r.ok && S.st().events.length === 1 && S.act.pending, r);
  r = await S.say('no'); check('no drops it', /nothing was changed/.test(r.text) && !S.act.pending && (await S.say('yes')) === null, r);
  await S.say('add a nap at 4pm'); S.min(4); r = await S.say('yes'); check('a late yes changes nothing and says so', r.intent === 'act_late' && /more than 3 minutes/.test(r.text) && S.st().events.length === 1, T(r));
  await S.say('add a nap at 4pm'); r = await S.say('what is the weather'); check('another question passes through', r === null, r);
  r = await S.say('yes'); check('a yes after another question asks again', r.intent === 'act_confirm' && /in between/.test(r.text) && S.st().events.length === 1, T(r));
  r = await S.say('yes'); check('then the second yes saves', r.saved && S.st().events.length === 2, T(r));
  await S.say('add task one'); r = await S.say('yes and also buy flowers'); check('"yes and ..." saves nothing yet', r.intent === 'act_confirm' && !S.tasks().length, T(r)); await S.say('no');
  await S.say('add task one'); r = await S.say('add task two'); check('a new ask names the one not saved', /Not saved, because you did not say yes: Add the task "One"/.test(r.text), r.text);
  r = await S.say('yes'); check('only the last one is saved', S.tasks().length === 1 && S.tasks()[0].text === 'Two', S.tasks());
  await S.say('add dinner at 7'); r = await S.say('make it 8'); check('"make it 8" changes the waiting one', /Dinner", today at 8:00 PM/.test(r.text) && /Yes or no/.test(r.text), T(r)); await S.say('no');
  await S.say('add class tomorrow at 6'); r = await S.say('pm'); check('am / pm answer', /tomorrow at 6:00 PM/.test(T(r)), T(r)); await S.say('no');
  await S.say('add class tomorrow at 6'); r = await S.say('yes'); check('a yes to a real question repeats the question', /6:00 AM or 6:00 PM/.test(T(r)), T(r)); await S.say('no');
  await S.say('add yoga at 6:15pm'); r = await S.say('keep both'); check('keep both', /Yoga", today at 6:15 PM/.test(T(r)), T(r)); await S.say('no');
  await S.say('add yoga at 6:15pm'); r = await S.say('8pm'); check('another time', /Yoga", today at 8:00 PM/.test(T(r)), T(r)); await S.say('no');
  await S.say('remind me to call Sam'); r = await S.say('in 10 minutes'); check('when -> in 10 minutes', /today at 2:24 PM: "Call Sam"/.test(T(r)), T(r)); await S.say('no');
  await S.say('remind me'); r = await S.say('plan my week'); check('nor is another ask', r === null, T(r));
  await S.say('remind me on Monday and Wednesday at 9am to post'); r = await S.say('every Monday and Wednesday'); check('two days, then every', /Mon Dec 28 at 9:00 AM, then every Mon, Wed: "Post"/.test(T(r)), T(r)); await S.say('no');
  await S.say('add bill'); r = await S.say('Netflix 15.49 on the 12th'); check('a bill in two goes', r.private && /Add the bill Netflix, \$15.49/.test(T(r)), T(r)); await S.say('no');
  await S.say('remind me to call Sam'); r = await S.say('how are my accounts'); check('a question is not an answer', r === null, T(r));
}
{ const S = phone(); await S.say('add call Sam at 4pm', 'yes', 'add call Joe at 5pm', 'yes'); let r = await S.say('move the call to 8pm'); check('two calls: which one', /Which one\?\n1\. Call Sam .*\n2\. Call Joe/.test(T(r)), T(r)); r = await S.say('the second one'); check('the second one', /Move "Call Joe"/.test(T(r)), T(r)); await S.say('no', 'move the call to 8pm'); r = await S.say('Sam'); check('by its name', /Move "Call Sam"/.test(T(r)), T(r)); }
{ const S = phone(); await S.say('add gym at 6pm'); let r = await S.say('yes'); await S.say('delete gym'); const st = S.json(P.KEY); st.events[0].start = '19:00'; S.m.set(P.KEY, JSON.stringify(st)); r = await S.say('yes'); check('changed in the Planner before the yes: left alone', !r.ok && /changed since/.test(r.text) && S.st().events.length === 1, T(r)); }
{ const S = phone(); S.m.set(P.TASKS_KEY, JSON.stringify([{ text: 'old one', done: false }])); let r = await S.say('finish old one', 'yes'); check('an old task without an id still works', r.saved && S.tasks()[0].done === true, T(r)); }
{ const S = phone(); S.m.set(P.TASKS_KEY, '{broken'); const r = await S.say('add task x', 'yes'); check('an unreadable Planner is never overwritten', !r.ok && S.m.get(P.TASKS_KEY) === '{broken', T(r)); }
{ const S = phone(); await S.say('add task a', 'yes', 'add task b and remind me at 5pm'); const was = JSON.stringify([...S.m]); S.full = (k) => k === 'jarvis.assistant.v1'; const r = await S.say('yes'); check('storage full half way: all put back', !r.ok && /Nothing was changed/.test(r.text) && JSON.stringify([...S.m]) === was, T(r)); }
{ const S = phone(); await S.say('remind me in 1 minute to stretch'); S.min(2); const r = await S.say('yes'); check('a reminder already past at the yes', !r.ok && /has passed/.test(r.text) && !S.rem().length, T(r)); }

/* ---------------------------------------------------------------- 3. undo */
{
  const S = phone(); await S.say('add task one', 'yes', 'add gym at 6pm and remind me at 5:30', 'yes'); await S.say('add task call the bank', 'undo'); check('undo while an offer waits drops the offer, never an older change', S.st().events.length === 1 && S.tasks().length === 1 && !S.act.pending, S.tasks());
  let r = await S.act.run('act_undo', {}); check('a model that asks for undo still waits for his yes', /^Undo ".*Gym/.test(r.text) && r.pending && S.st().events.length === 1, T(r)); await S.say('no');
  r = await S.say('undo'); check('undo says what it took back and how to put it back', /^Undone.*Gym/.test(r.text) && /redo/.test(r.text) && !r.pending, T(r));
  check('undo takes back every step of it', /^Undone/.test(r.text) && !S.st().events.length && !S.rem().length && S.tasks().length === 1, T(r));
  await S.say('undo', 'yes'); check('the one before it', S.tasks().length === 0, S.tasks()); r = await S.say('undo'); check('then nothing to undo', /Nothing to undo/.test(T(r)), T(r));
  r = await S.say('redo'); check('redo', S.tasks().length + S.st().events.length >= 1, T(r));
}
{ const S = phone(); await S.say('add task one', 'yes', 'finish one', 'yes'); check('done', S.tasks()[0].done, ''); await S.say('undo', 'yes'); check('undo a finish', S.tasks().length === 1 && !S.tasks()[0].done, S.tasks()); }
{ const S = phone(); await S.say('add task one', 'yes'); const l = S.tasks(); l[0].text = 'one, edited by him'; S.m.set(P.TASKS_KEY, JSON.stringify(l)); const r = await S.say('undo'); check('undo leaves alone what he changed since', /changed that yourself/.test(T(r)) && S.tasks().length === 1, T(r)); }
{ const S = phone(); await S.say('add task one', 'yes'); S.min(23 * 60); check('still there after 23 hours, and an old one asks first', !!(await S.say('undo')).pending && S.tasks().length === 1, ''); await S.say('no'); S.min(120); check('gone after a day', /Nothing to undo/.test(T(await S.say('undo'))), ''); }
{ const S = phone(); await S.say('add task repeat me every day', 'yes', 'finish repeat me', 'yes'); check('a repeating task gets its next day', S.tasks().length === 2 && S.tasks().some((t) => !t.done && t.due === '2026-12-26'), S.tasks()); await S.say('undo', 'yes'); check('undo removes the next one too', S.tasks().length === 1 && !S.tasks()[0].done, S.tasks()); }
{ const S = phone(); await S.say('add gym every day at 6pm', 'yes'); let r = await S.say('delete gym'); check('delete one time of a repeat', /only \(it repeats every day/.test(T(r)), T(r)); await S.say('yes'); check('only that day', !P.expand(S.st().events, '2026-12-25', '2026-12-25').length && P.expand(S.st().events, '2026-12-26', '2026-12-26').length === 1, ''); r = await S.say('move gym to 8pm', 'yes'); check('move one time of a repeat', P.expand(S.st().events, '2026-12-26', '2026-12-26').map((e) => e.start).join() === '20:00' && P.expand(S.st().events, '2026-12-27', '2026-12-27')[0].start === '18:00', T(r)); await S.say('undo', 'yes'); check('undo it', P.expand(S.st().events, '2026-12-26', '2026-12-26').map((e) => e.start).join() === '18:00', ''); }
{ const S = phone(); await S.say('set my goal for today to rest', 'yes', 'set my goal for today to work', 'yes', 'undo', 'yes'); check('undo a goal gives the old one back', P.dayFocusOf(S.st(), '2026-12-25') === 'Rest', S.st().days); }
{ const S = phone(); await S.say('journal: one', 'yes', 'journal: two', 'yes'); const n = S.st().notes; check('two journal lines, one note', n.length === 1 && n[0].title === 'Journal' && /One\n.*Two/.test(n[0].text), n); await S.say('undo', 'yes'); check('undo the last line only', /One$/.test(S.st().notes[0].text), S.st().notes); }

/* ---------------------------------------------------------------- 4. midnight, the clock change, the year end */
const at = async (when, q, want, name) => { const S = phone(null, when), r = await S.say(q); if (typeof want === 'string') { check(name || q, T(r).includes(want), T(r)); return S; } await S.say('yes'); check(name || q, want(S), [T(r), S.rem(), S.st().events]); return S; };
await at([2026, 11, 25, 23, 50], 'remind me in 20 minutes to sleep', (S) => local(S.rem()[0].at) === '2026-12-26 00:10', 'in 20 minutes over midnight');
await at([2026, 11, 25, 23, 50], 'remind me at 1 to sleep', '1:00 AM or 1:00 PM tomorrow?', 'at 1, said at 11:50 PM');
await at([2026, 11, 25, 0, 20], 'add gym tomorrow at 6pm', (S) => S.st().events[0].day === '2026-12-26', 'tomorrow, said just after midnight');
await at([2026, 11, 31, 23, 30], 'remind me in an hour to call', (S) => local(S.rem()[0].at) === '2027-01-01 00:30', 'an hour over the year end');
await at([2026, 11, 31, 15, 0], 'add brunch tomorrow at 11am', (S) => S.st().events[0].day === '2027-01-01', 'tomorrow is next year');
await at([2026, 11, 31, 15, 0], 'add trip on Jan 5 at 9am', (S) => S.st().events[0].day === '2027-01-05', 'Jan 5 is next year');
await at([2026, 11, 28, 15, 0], 'add call Friday at 9am', (S) => S.st().events[0].day === '2027-01-01', 'Friday over the year end');
await at([2027, 2, 13, 20, 0], 'remind me tomorrow at 2:30am to check the oven', 'does not exist on Sun Mar 14', '2:30 AM on the night the clocks jump');
await at([2027, 2, 14, 1, 30], 'remind me in an hour to check', (S) => local(S.rem()[0].at) === '2027-03-14 03:30', 'an hour over the spring change');
await at([2027, 2, 13, 20, 0], 'remind me tomorrow at 9am to call', (S) => S.rem()[0].at === Date.UTC(2027, 2, 14, 13, 0), '9 AM is EDT the next morning');
await at([2027, 10, 6, 20, 0], 'remind me tomorrow at 9am to call', (S) => S.rem()[0].at === Date.UTC(2027, 10, 7, 14, 0), '9 AM is EST after the fall change');
{ const S = phone(null, [2027, 1, 28, 12, 0]); await S.say('remind me every Sunday at 9am to plan', 'yes'); const seen = []; for (let i = 0; i < 24 * 25; i++) { S.min(60); for (const r of S.act.due()) seen.push(local(r.at)); } check('every Sunday 9 AM keeps its clock time over the change', seen.join() === '2027-03-07 09:00,2027-03-14 09:00,2027-03-21 09:00', seen); }
{ const S = phone(); await S.say('remind me in 5 minutes to stretch', 'yes'); check('not due yet', !S.act.due().length, ''); S.min(6); const d = S.act.due(); check('due once', d.length === 1 && d[0].text === 'Stretch' && !d[0].late && !S.act.due().length, d); }
{ const S = phone(); const r = await S.say('remind me every Monday 9 to review, please', 'yes'); check('a calendar file for the reminder', r.file && /BEGIN:VALARM/.test(r.file.text) && /FREQ=WEEKLY;INTERVAL=1;BYDAY=MO/.test(r.file.text), r.file); }

/* ---------------------------------------------------------------- 5. the plan, Personal, the page's own copies, the tools */
{
  const S = phone({ 'nq/news_week.json': { events: [{ date: '2026-12-25', time: '15:00', title: 'Test news', impact: 'high' }] } }); await S.say('add gym at 6pm', 'yes', 'add task write the invoice', 'yes', 'add task call the bank', 'yes'); let r = await S.say('plan my day');
  const free = r.visual.data.marks.map((m) => m.t); check('the plan shows events, news and the new blocks', r.visual.kind === 'day' && /3:00 PM: Test news \(news\)/.test(r.text) && (r.text.match(/ \*/g) || []).length >= 2 && free.includes('18:00') && !S.tasks().some((t) => t.block), r.text);
  r = await S.say('yes'); const bl = S.tasks().map((t) => t.block); check('saved only after the yes, around what is there', bl.every((b) => b && b.day === '2026-12-25' && !(b.start < '15:15' && b.end > '15:00') && !(b.start < '19:00' && b.end > '18:00')), bl); await S.say('undo', 'yes'); check('undo the plan', S.tasks().every((t) => !t.block), S.tasks());
}
{ const S = phone(null, [2026, 11, 25, 23, 30]); await S.say('add task x', 'yes'); check('too late to plan today', /plan tomorrow/.test(T(await S.say('plan my day'))), ''); }
{
  const S = phone(); let r = await S.say('add a bill: rent 1450 on the 1st'); check('a bill is private', r.private && !/1450|1,450|rent/i.test(JSON.stringify(r.result)), r.result); r = await S.say('yes'); check('and after the yes too', r.private && !/1450|1,450|rent/i.test(JSON.stringify(r.result)), r.result);
  r = await S.say('mark rent paid', 'yes'); check('paid moves it a month', S.json('ren.personal.v1').bills[0].due === '2027-02-01', S.json('ren.personal.v1').bills); await S.say('undo', 'yes'); check('undo paid', S.json('ren.personal.v1').bills[0].due === '2027-01-01', '');
  await S.say('add a shift tomorrow 9-5', 'yes'); const ev = S.st().events[0]; check('a shift is in Personal and the Planner', S.json('ren.personal.v1').shifts.length === 1 && ev.id.startsWith('pws') && ev.start === '09:00' && ev.cal === 'work', ev); check('Home summary follows', S.json('ren.personal.home').bills7 === 0 && S.json('ren.personal.home').shifts.length === 1, S.json('ren.personal.home'));
  r = await S.say('delete work'); check('a shift is changed on Personal', /Personal page/.test(T(r)), T(r)); check('the undo list is never exported', /secret/.test(M.UNDO_KEY) && S.m.has(M.UNDO_KEY), ''); await S.say('undo', 'yes'); check('undo the shift in both', !S.json('ren.personal.v1').shifts.length && !S.st().events.length, '');
}
{ const S = phone(); await S.say('add a bill: rent 1450 on the 1st', 'yes'); S.m.set('ren.personal.lock', '{"kind":"olympus-personal-lock"}'); S.m.delete('ren.personal.v1'); const r = await S.say('add a bill: gym 30 on the 2nd'); check('a locked Personal is left alone', /passcode/.test(T(r)) && !S.m.has('ren.personal.v1'), T(r)); await S.act.ask('undo'); check('with the lock on, no private copy stays in the undo list', !/rent/i.test(S.m.get(M.UNDO_KEY) || ''), S.m.get(M.UNDO_KEY)); }
{
  const S = phone(), A = createAssistant({ storage: S.storage, now: () => S.now }), Me = createMemStore({ storage: S.storage, now: () => S.now }); A.facts(); Me.list(); const act = M.createActPack({ storage: S.storage, now: () => S.now, get: async () => null, assistant: A, mem: Me });
  await act.ask('remind me at 5pm to call'); await act.ask('yes'); check("the page's assistant sees it", A.upcoming().length === 1, A.upcoming()); A.handle('remind me at 6pm to eat', ''); check('and does not write the old copy back', S.rem().length === 2, S.rem()); await act.ask('remember that my locker is 214'); await act.ask('yes'); check("the page's memory sees it", Me.search('locker').length === 1, '');
}
{
  const S = phone(); await S.act.ready; let r = await S.act.run('act_add', { kind: 'event', title: 'Gym', when: 'today 6pm' }); check('a tool call only asks', r.pending && !r.result.saved && !S.st().events.length, r); check('no tool can say yes', !S.act.defs.some((d) => /confirm|yes/i.test(d.name)) && !(await S.act.run('confirm', {})).ok && S.act.pending, ''); r = await S.act.confirm(r.pending.token); check('the button saves it', r.saved && S.st().events.length === 1, T(r));
  r = await S.act.run('act_steps', { steps: ['move gym to 7pm', 'add task pack bag', 'remind me 30 minutes before the gym'] }); check('steps: one summary', /3 changes/.test(r.text) && /6:30 PM/.test(r.text), T(r)); await S.say('no'); r = await S.act.run('act_steps', { steps: ['add task a', 'arm the bot'] }); check('steps: one bad step stops all', !r.ok && !S.act.pending, T(r));
  r = await S.act.run('act_add', { kind: 'event', title: 'X', when: 'whenever works' }); check('an unclear when is a question', r.intent === 'act_ask', T(r)); r = await S.act.run('act_add', { kind: 'task', title: 'Buy 3 NQ contracts' }); check('no order through a tool', !r.ok, T(r));
  check('defs are the contract', S.act.id === 'act' && S.act.defs.every((d) => d.name && d.description && d.parameters.type === 'object') && S.act.defs.filter((d) => d.write).length >= 10, ''); check('pick is small', S.act.pick('move the call to 3, add gym at 6 and remind me at 5:30').includes('act_steps') && S.act.pick('add move finish delete note goal remind plan my day and add').length <= 5 && !S.act.pick('how close is ATLAS').length, '');
  r = await S.act.run('act_draft', { kind: 'email', to: 'sam@example.com', subject: 'Site', text: 'The site is live & ready' }); check('a mail draft opens his own app', r.apps[0].href.startsWith('mailto:sam@example.com?subject=Site&body=') && /%26/.test(r.apps[0].href) && !r.pending, r.apps); r = await S.act.run('act_share', { how: 'copy' }, { copy: async (t) => { S.copied = t; return true; }, last: 'The answer.' }); check('copy the last answer', r.ok && S.copied === 'The answer.', r);
}

/* ---------------------------------------------------------------- 6. what needs him right now */
const FILES = {
  'nq/week_review.json': { built: '2026-12-24 20:57 ET', weeks: [{ clock: [{ name: 'ATLAS 25K', last_fill: '2026-12-21', hard: '2026-12-28' }, { name: 'rapid2', last_fill: '2026-12-22', hard: '2026-12-29' }, { name: 'Blitz 25K', last_fill: '2026-12-21', hard: '2026-12-28' }] }] },
  'business/goals.json': { week: [{ date: '2026-12-28', what: 'Monday, before 3:15 PM ET: double-click START_BOT.bat on the PC, type your phrase', why: 'MFFU can close an account after 7 days without a trade.' }] },
  'board/board.json': { accounts: [{ key: 'atlas', stage: 'funded', balance: 25429, src_t: 1798056694 }], events: [] },
  'nq/news_week.json': { events: [{ date: '2026-12-30', time: '14:00', title: 'FOMC minutes' }] },
  'business/decisions.json': { updated: '2026-12-25', todo: [{ what: 'ATLAS back on Jan 5, yes or no?', ask: true, by: 'Sun Jan 3, 11 AM ET', why: 'No answer = the pause is renewed.', until: '2027-01-05' }, { what: 'Turn on phone alerts', by: 'any time' }], items: [{ status: 'no', question: 'Old one?' }] },
};
{
  const S = phone(FILES); let r = await S.act.knowNow(); check('deadlines that cost money first', r.items.map((x) => x.id).join() === 'clock,clock,question' && /1 account needs a trade by Mon Dec 28: ATLAS 25K/.test(r.text) && /before 3:15 PM ET/.test(r.items[0].by) && /Rapid EOD 25K #2/.test(r.items[1].what), r.text);
  check('no doubled full stops', !/[?!.]\.(?:\s|$)/.test(r.text), r.text);
  check('never the click, the phrase or the hidden bot', !/START_BOT|phrase|blitz/i.test(JSON.stringify(r)), r.text); check('each one has a reason, a deadline and a source', r.items.every((x) => x.what && x.why && x.by && x.from), r.items);
  await S.say('add a bill: rent 1450 on Dec 27', 'yes', 'add gym at 6pm', 'yes', 'add task invoice', 'yes'); r = await S.say('what should I know right now'); check('ranked: money by date, today, tasks; five at most', r.items.map((x) => x.id).join() === 'bill,clock,clock,event,question' || r.items.map((x) => x.id).join() === 'bill,clock,clock,event,tasks', r.items.map((x) => x.id)); check('the bill never reaches the model', r.private && !/rent|1,450/i.test(JSON.stringify(r.result)), r.result);
  const S2 = phone(FILES, [2026, 11, 28, 15, 30]); r = await S2.act.knowNow(); check('a deadline that is over is not shown', !r.items.some((x) => /Dec 28/.test(x.by)), r.text);
}
{ const S = phone({ ...FILES, 'nq/week_review.json': { weeks: [] }, 'business/decisions.json': { todo: [], items: [] } }); const r = await S.act.knowNow(); check('quiet when nothing is due', r.quiet && !r.items.length && r.text === 'Nothing needs you right now.', r); }
{ const S = phone(); const r = await S.act.knowNow(); check('no files: says so, makes nothing up', !r.quiet && !r.items.length && /could not read/.test(r.text), r.text); }
{ const F = { ...FILES, 'board/board.json': { accounts: [{ key: 'atlas', stage: 'funded', balance: 26360, src_t: 1798056694 }], events: [] } }, S = phone(F), r = await S.act.knowNow(); check('a payout step when the balance is there', r.items[0].id === 'payout' && /\$1,360: the first payout \(\$250\)/.test(r.items[0].what), r.items[0]); }

/* ---------------------------------------------------------------- 7. the file itself */
{ const src = fs.readFileSync(path.join(JV, 'act.js'), 'utf8'); check('no lookbehind, no eval, no DOM', !/\(\?<[!=]/.test(src) && !/\beval\(|document\.|innerHTML/.test(src), ''); check('no owner email or key', !/@gmail|gsk_[A-Za-z0-9]{8}/.test(src), ''); }
console.log(`${ok} passed, ${bad.length} failed`); process.exit(bad.length ? 1 : 0);
