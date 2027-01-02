// the way he really says it, and what must never be taken: node tests/papers/test_ears.mjs
import * as K from '../../tools/web_public/jarvis/studio/kinds/index.js'; import { gate } from '../../tools/web_public/jarvis/studio/kinds/gate.js';
const W = `mail|write a sales email to a dentist who has no website
mail|write a cold email to restaurants for my cleaning business
script|write an ad script for a gym
script|write a cold call script
hooks|give me 10 hooks for a video about coffee
policy|write a refund policy for a coffee shop
policy|write a cancellation policy for a barber
policy|write employee rules for a cafe
prices|make a price list for a nail salon
deal|write a proposal for the corner barbershop, website for 900 plus 60 a month
deck|make a pitch deck for an app that helps people split chores with roommates
trip|plan a weekend in Boston for 2 people with 600 total
game|make a game where me and my friend can battle on the same phone
game|make me a head to head game
print|make an invitation for a 6 year old who loves dinosaurs
checklist|make a closing checklist for my store
week|plan my week: gym 3 times, 2 hours a day on my business
plan|make a business plan for a phone repair stand in a mall
resume|write my resume for a warehouse job
plan|yo can you make me a business plan for like a pressure washing thing
plan|write up a business plan for my friend's food truck idea
plan|I need a business plan for a mobile car wash
plan|help me start a lawn care business
trip|plan me a trip to japan in april
trip|me and my girl want to go to miami for 4 days plan it
trip|can you plan a honeymoon in italy for 10 days
trip|plan a weekend getaway
deck|i need a presentation on climate change for school
deck|make slides for my sales meeting
deck|powerpoint about the roman empire
logo|draw me a logo for a barber shop called Fade House
logo|i need a logo
game|i'm bored make me something fun to play
game|build me a racing game
game|make a game for me and my brother
budget|make a budget i make 4200 a month
budget|help me make a budget
budget|create a monthly budget for 2800 dollars
invoice|make an invoice for 400 dollars for logo design
invoice|i need to invoice a client for 1500
workout|make me a push pull legs plan
workout|give me a 20 minute home workout
workout|create a gym routine for beginners
meals|what should i eat plan my meals for the week
meals|make a cheap meal plan
meals|give me a vegan meal plan for 3 days
card|design me a business card
menu|make a cocktail menu
menu|create a menu for my pizza place
print|make a poster for my band's show friday at 8
print|make a we are hiring sign
print|make a birthday card for my mom
print|make an invite for a bbq on sunday at 3
letter|write a letter to my boss asking for a raise
letter|write a thank you letter to my teacher
letter|write a letter of recommendation for Sam
resume|build my resume i worked at a gas station for 2 years
speech|write a wedding speech for my sister
speech|write a toast for my dad's 60th
deal|make a contract for freelance web work
deal|write a proposal to redo a dentist's website
deal|make a rental agreement

checklist|make a checklist for starting an llc
checklist|make a packing list for cancun
week|make me a schedule for the week with gym and work
checklist|make me a morning routine
quiz|make a quiz about space
quiz|give me 10 trivia questions
cards|make flash cards for the state capitals
study|make a study plan for the sat in 6 weeks
earn|make me a plan to make my first 1000 dollars selling websites
save|make a plan to save 10000 in a year
debt|make a plan to get out of debt
sheet|make a spreadsheet to track my clients
sheet|make me an excel sheet with date, job, hours and pay
chart|make a pie chart 40 30 20 10
chart|graph of 5 9 12 20
habits|make a 30 day challenge
posts|write 3 instagram captions for my barber shop
posts|make a content calendar for my bakery
verse|write a rap about my come up
verse|write a love poem
verse|tell a scary story`.split('\n').filter(Boolean);
const N = `add milk to my list|plan my day|plan my week|what's on my schedule|make a call to mom|make it stop|make coffee|open my budget|how much did I make this week|draw the curtains|set an alarm for 7|remind me to make a budget|what is a business plan|give me the weather|give me my schedule|give me a minute|write that down|create a task called budget|make a note about the trip|add a trip to my calendar|schedule a meeting with Sam|start a timer for 10 minutes|start the bot|start trading|make a trade|design is hard|write an email to Sam about the trip|send the invoice|give me a break|do the dishes|give me the news|make me laugh|I need help|I need a drink|I want to sleep|do i have a trip coming up|plan is good|let's go|move my stop to 50|make a website for my bakery|build me a portfolio|draft an email to Dana|draw a picture of a dog|make a reservation|make dinner|i made a plan|create an event tomorrow at 5|create a reminder|make a list of my tasks|give me a list of my accounts|write a text to mom|make a new list|make a playlist|generate a password|print my schedule|need to buy a card|I want a new car|give me directions to Rome|what games do you have|finish the business plan|delete the menu|mark the workout done|I did my workout|log my workout|how is my budget`.split('|');
let bad = 0; for (const l of W) { const [id, q] = l.split('|'), h = K.hear(q, {}); if (!h || h.kind.id !== id || !gate(q)) { bad++; console.log(`MISS ${q} => ${h ? h.kind.id : 'null'}${gate(q) ? '' : ' NOGATE'}`); } } for (const q of N) { const h = K.hear(q, {}); if (h) { bad++; console.log(`STOLEN ${q} => ${h.kind.id}`); } } const C = { 'make me a business plan for a coffee cart': ['raise the price to 7', 'what if only 40 people come', 'take out the rivals part', 'hire one person', 'rent is 900', 'make it shorter', 'change the name to Brew Crew', 'i have 5000 already', 'less red'], 'plan a 5 day trip to Rome': ['we are 4 people', 'make it cheaper', 'skip the vatican', 'we land at 2 pm', 'start on march 3', 'no museums', 'swap day 1 and day 2'], 'make a slide deck about coffee': ['make it 5 slides', 'add a slide about decaf', 'remove the last slide', 'bigger text', 'my name is Alex'], 'design a logo for a bakery called Warm Shelf': ['make it round', 'thinner', 'try a different icon', 'make it green', 'all caps', 'without the icon'], 'make me a game': ['make it harder', 'slower', 'add more enemies', 'make it about the ocean', 'give me more lives'], 'make me a budget for 3000 a month': ['rent is 1200', 'i spend 200 on food', 'save more', 'no car', 'put 300 into savings', 'i make 3500'], 'make an invoice for 3 hours of design at 80 for Harbor Cafe': ['add tax 8 percent', 'due in 30 days', '10 percent off', 'make it 4 hours', 'mark it paid'], 'make me a workout plan': ['i only have dumbbells', 'my knee hurts', 'no push ups', 'more abs', 'push pull legs', '20 minutes'], 'make me a meal plan for 5 days': ['no fish', 'i hate mushrooms', 'for 2 people', 'make it vegan', 'different lunch on monday'] };
let c = 0; for (const [q, L] of Object.entries(C)) { let { kind, spec } = K.hear(q, {}); for (const x of L) { c++; const s = kind.change(spec, x); if (!s || JSON.stringify({ ...s, v: 0, did: 0, said: 0, ask: 0, assumed: 0 }) === JSON.stringify({ ...spec, v: 0, did: 0, said: 0, ask: 0, assumed: 0 })) { bad++; console.log('NO CHANGE', q, '/', x); } else spec = s; } kind.build(spec); }
const MINE = ['add milk to my list', 'add milk to my grocery list', 'add milk to the grocery list', 'remind me to call Sam', 'add a task to call the bank', 'put gym on my calendar', 'add a meeting with Dana at 3', 'call mom', 'text Sam I am late', 'play some music', 'set a timer for 10 minutes', 'delete the task buy milk', 'what time is it', 'how is my budget', 'laundry is done', 'move my stop to 50', 'buy 2 nq', 'sell everything', 'close my position', 'pay the rent', 'send it to Dana', 'remove the meeting tomorrow', 'finish the task gym', 'log 20 pushups', 'open my calendar', 'take milk off my list', 'move my dentist appointment to friday', 'mark the gym as done', 'create a reminder for 5'], OPEN = K.KINDS.map((k) => W.find((l) => l.startsWith(k.id + '|'))).filter(Boolean);
for (const l of OPEN) { const h = K.hear(l.split('|')[1], {}); for (const q of MINE) { c++; if (h.kind.change(h.spec, q)) { bad++; console.log('HIS WORDS TAKEN', h.kind.id, '/', q); } } }
const say = (q) => { const h = K.hear(q, {}); return h ? `${h.spec.title} ${h.spec.assumed} ${h.kind.files(h.spec).map((f) => f.text || '').join(' ').replace(/<[^>]+>/g, '')}` : ''; };
for (const [q, yes, no] of [['write a proposal for the corner barbershop, website for 900 plus 60 a month', /corner barbershop[^]*\$900[^]*\$60 a month/, /corner barbershop, website/], ['make a pitch deck for an app that helps people split chores with roommates', /Split chores with roommates/, /First Commit|Small Engine|Plainware/], ['plan a weekend in Boston for 2 people with 600 total', /^Boston 2 days[^]*it fits/, /too much/], ['make a game where me and my friend can battle on the same phone', /Two people/, /fires by itself/], ['make a business plan for a phone repair stand in a mall', /repair/, /[Yy]ou come to|driveway/], ['make a business plan for a dog grooming salon', /dogs a week/, /walks|Daycare/], ['make a business plan for auto detailing in my own garage', /its own place|Rent/, /You come to them/], ['make a checklist for building a shed', /1[5-9] things/, /^$/], ['plan my week: gym 3 times, 2 hours a day on my business', /Gym[^]*Business/, /^$/], ['write a sales email to a dentist who has no website', /To a dentist|to a dentist/, /Hi a dentist who/]]) { c++; const t = say(q); if (!yes.test(t) || no.test(t)) { bad++; console.log('NOT WHAT HE SAID', q, yes.test(t), no.test(t) && no.exec(t)[0]); } }
{ c++; const h = K.hear('make an invitation for a 6 year old who loves dinosaurs', {}); if (h.spec.icon !== 'dino' || !/6/.test(h.spec.title)) { bad++; console.log('the child', h.spec.icon, h.spec.title); } }
console.log(W.length + N.length + c - bad, 'of', W.length + N.length + c);
process.exit(bad ? 1 : 0);
