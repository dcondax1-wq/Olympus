# KNOW: clever without a key (team KNOW, Sat 2027-01-02)

## What he can now do (say exactly this, no key, no network)
| Say | You get |
|---|---|
| "whats 15% of 2400 then split by 3", then "and after tax" | the sum in words, and each next line builds on it |
| "i want to save 3000 and i can save 50 a week", then "what if i do 75" | 60 weeks with the month, then 40 weeks |
| "can i afford a 900 rent", "22 an hour far away or 19 close by" | a yes or no with numbers, one pick with the drive counted |
| "whats the difference between an llc and a sole proprietorship", then "how much does it cost" | the difference in one sentence, a pick, then the price as a range |
| "should i rent or buy", then "i disagree, buying is better" | a pick, and he holds it with a new reason and says what would turn him |
| "how do taxes work", then "simpler", "give me an example" | the same thing easier, then with numbers |
| "my landlord wont fix the heat", "a customer wont pay me", "i got a speeding ticket" | the words to send today, then "what are my rights", "he still ignores me" |
| "i want to start a lawn business", "what should i name my business" | cost, price and month in numbers; five names with a pick |
| "im thinking about quitting my job to do detailing full time", "i make 800 a month with it now", "i need 2400" | three signs when to go, then the gap in dollars from his own figures |
| "i have a credit card with 3000 on it", then "what if i pay 300" | what it costs a month, then 12 months and $381 (before: "I do not keep card numbers") |
| "my insurance is 280 a month is that a lot", "my car needs a 1200 dollar repair" | yes or no against the usual range, then the call to make |
| "im 24 and i feel behind in life" | a straight answer and one thing for 90 days |
| "my friend is depressed", "my dad and i dont talk", "i havent slept at all" | something to do tonight, not "tell me more" |
| "is college worth it", "android or iphone" | a view, why, the other side, one step |

109 talks he can open and stay in with short questions (business, job, home, car, money, people, health, learning), about 55 views, 22 "what is the difference", 14 small businesses in numbers. A talk survives a reload, ends after two sentences about something else, and never takes a line about his own day, list, calendar or trades.

## Wire (BRAIN's files, three lines; without them my answers come only as the second sentence; tested together on BRAIN `f9057f34`)
1. `jarvis/extra/index.js`: `web = soon(() => import('./web.js'))` becomes `web = soon(() => import('./web.js'), () => true)`
2. `jarvis/front.js`, in the line with `window.JSAGE` and `hear1`: `(on || (G.last && G.last()))` becomes `(on || (G.last && G.last()) || (G.sum && G.sum(t)))`
3. `jarvis/front.js`, in `ask()`, straight after the `try { ... T.note(t, r0, went); } catch (_) { ... }`: `try { if (typeof window !== 'undefined' && window.JSAGE) window.JSAGE.note(t, r0); } catch (_) { /* no matter */ }`

## Changed files
New: `jarvis/extra/sage.js`, `jarvis/world/{scenes,scenes2..8,openers,differ,views,trades}.js`. Changed: `jarvis/extra/{sums,weigh,web,world}.js`, `jarvis/world/{easy,advice,argue,compare,choices}.js`, `jarvis/knows.js` (a trouble he tells is kept and answered), `jarvis/first.js` (a balance on a card is no secret number; card, PIN and account numbers stay shut, 11 wordings tried), `jarvis/wit/index.js` ("why is that" behind a fun fact).

## Tests
`tests/night0102/`: know_sage 885, know_sums 68, know_scenes 4,905 (109 open talks x 45 everyday lines of his, none grabbed), know_mix 4,556 (every open talk, then another matter and its follow-up: same answer as alone), know_page 13 on the real page (chain, reload in the middle, two at once, interrupted, nonsense). Older ones unchanged: thread 104, chain 57, follow 33, brain3 354, memory_knows 174, wit_talk 337. Red before me too: human 332/334, reach 431/432, know 88/92.
## Only his phone or key can show
How the first sentence feels on his phone (here 1 to 3 seconds, now and then 7 on this slow machine). With a key the AI answers first and mine only goes on with sums and choices it opened.
## What did not work, and for others
- General facts on law, tax and health, checked in part: mile rate 2027 and trademark fee looked up, the other prices are usual ranges.
- Weight: my words are 190 KB zipped, loaded once after the page stands; 43 ms to read in, under 1 ms a sentence here.
- Chart: money sums now carry `r.chart` = { type, title, unit, rows: [[name, number]] }, the shape `jarvis/rich/draw.js` reads, and `r.parts` = { total, paid, interest, pct, assumed }. Nobody draws it yet: FXSTAGE's branch has no money chart. Not done, out of time: GUARD's `dark(t) || urgent(t)` guard at the top of `hear` in `extra/sage.js` (the page's alarm runs before it), EXAM's join 2 points.
- GUARD: after "he says he wants to die" about a friend, every later sentence gets the 988 card until he taps "I am safe", also "how do i get followers".
