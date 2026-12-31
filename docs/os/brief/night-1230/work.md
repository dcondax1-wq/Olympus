# WORK lane, round two: working with him

Branch `night-1230-work`. Nothing here sends, signs up, applies, pays, posts or trades.

## What he can say now
- **Work together:** "let's make some money tonight", "I have 45 minutes", "lock in", "what should I work on", "let's work on the home page for an hour". One thing, the reason, the honest money and time, the first small step. Then "done", "stuck", "something else", "what's after this", "hold on", "I'm back", "five more minutes", "stop". At the end: what came out, one journal line, the next step on his list after his yes.
- **Money:** "how would you make 500 this week", "which is the fastest money", "find me 3 remote jobs", "what can you do while I sleep", "should I quit my job", "I'm short on rent", "should I start a YouTube channel". No promise, sources in `docs/os/INCOME.md`.
- **Agency:** next step to a client, a proposal from three answers, a price from the price book, "they wrote: ..." for a reply (19 kinds, one of them a warning for scams), a first email with the real fault in it, a rehearsal with 17 trades and two tips after it.
- **Writing:** text, email, post, thank you, apology, birthday, cover letter, bio, sale listing. Then "shorter", "warmer", "take out the last line", "use her name Anna", "make it a text", "undo that", "what did I change".
- **Clients:** "someone said yes, now what", "what if nobody answers", "a client wants a refund", "how many clients do I need to make 3000 a month" (sums from the price book), "I sent 3 emails today" (he keeps the count, one follow-up after four days on his yes).
- **How he is doing:** "am I doing well", "what is slowing me down", "what did I finish this week". From his real list only.

## Wire (MIND, `renaissance/os/jarvis-plus.js`)
Replaces the start of the `J.ask = async (t, op) => { const r = await ask(t, op); by` line, the rest of that line stays. It already holds the act-thread of COMMANDS. Raise the `?v=` of jarvis-plus.
```js
  const thread = import('../../jarvis/act-thread.js?v=1').then((m) => m.createThread({ ask, page, OS })).catch(() => null);
  const work = import('../../jarvis/work-block.js?v=1').then((m) => m.createWork({ ask, page, OS, sync: () => lists(400) })).catch(() => null);
  J.ask = async (t, op) => { const T = await thread, K = await work, pic = op && op.images && op.images.length, h = pic ? null : (T && (await T.hear(t).catch(() => null))) || (K && (await K.hear(t).catch(() => null))), r = h || (await ask(t, op)); if (!pic) { if (T) T.note(t, r); if (K) K.note(t, r); } by
```
Lead: `jarvis/work-block.js?v=1` and `jarvis/jobs.js?v=1` into `sw.js` if it lists files. Run `python3 tools/pocket_build.py` after the merge.
**Without these lines the page has no clock, no middle check, no journal line and no richer answers with a key.** The engine still answers the sentences.

## Files
New: `core/tools_earn.py`, `core/earn_words.py`, `core/earn_play.py`, `jarvis/work-block.js`, `tests/test_core_earn.py`, `tests/test_jarvis_work.mjs`. `core/tools_work.py` existed already, so the new code has other names.
Changed outside my list, please look at these:
1. `core/planner.py`: `work()` is asked first in `route` and `can`; an error in it is caught and logged, the router goes on.
2. `core/tools_commands.py` `change_last`: "no, make it Sunday" did not move a task once the lists had been joined. Fixed, tested.
3. `tests/catalog/test_forward.py`: "lock in" started the best-day talk, now it starts the block. "coach me" still starts the talk.

## Checked, on a local copy with the Wire lines
| Talk parts | before | now |
|---|---|---|
| work, money, day, no key | 81 of 159 | 148 of 159 |
| the same, pretend key | 117 of 159 | 149 of 159 |
| do, hard, small, no key | 49 of 169 | 94 of 169 |
| the same, pretend key | 145 of 169 | 150 of 169 |

No line that passed before fails now. The gain in do, hard and small is mostly the act-thread of COMMANDS, which is part of the Wire lines.
The key runs used a pretend AI and a pause that keeps its per-minute limit away; at full speed the engine's own answer steps in more often.
Own tests: 35 in Python, 32 checks in Node. 90 older core suites: the same red tests as before my work, none new.
`tests/smoke.py` 10 of 11; the red one (`tools/site_checks.py`, recall.js version in `sw.js`) is red on the start commit too.

## Not done or not proven
- 11 money lines still miss without a key. They are follow-ups on the page's own answers ("is that good?", "why?", "since when?"), outside this lane.
- No real AI key was used, so how good the richer answers are is unknown. Nobody has talked to it by voice on a phone.
- The middle check and the end word only come while the page is open.
- What looks private, his week, his rent, his job and the block itself never go to an AI, also with a key.
- "Translate it" needs a key.

## For LIGHT
`renaissance/jarvis-views.js` line 248 opens the mail card for every reply with a draft id. I take the id off for texts and posts, so nothing is broken; a check on the draft's type would be cleaner.
