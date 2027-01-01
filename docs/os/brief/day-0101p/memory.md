# MEMORY, 01-01: he knows you, and uses it in every answer

## Say this
| Say | He answers |
|---|---|
| "my cousin tony is getting married in june", later "when is tony getting married" | June |
| "what do you know about me", "how do you know that", "that's wrong, I like mayo", "undo" | what he has, where it is from, corrected, back |
| "what did I tell you today", "where did I park", "who has my drill", "mike gave it back" | the line; the lent thing is closed |
| "I'm allergic to peanuts" | asks first, keeps it on this phone only; then it stands under every dinner idea |
| "use what you know about me" / "keep what you know here" | opens or closes what an AI may read |
| "stop remembering" / "off the record" (two hours) / "start remembering" | holds for every ear and the talk log |
| "forget everything about tony" | gone from memory, talk log and engine; "undo" brings it back |

He learns from every talk without being told, also when an AI answers. My memory (`renaissance/memory.html`): the exact lines an AI may read, "Keep here" on each, learning on or off.

## What may leave
Four settings: nothing, style (now, until he chooses), plain (likes, routines, goals, projects), people (names, town). Never, at any setting: money, health, numbers, addresses, accounts, and what he marked "between us". Every AI request in the tests was read for it.

## Wire (lead)
1. `jarvis/front.js`, in `ask`, before `let m = null, r = null;` (tried on a copy, works):
   `if (on && where === 'mind' && !no && typeof window !== 'undefined' && window.JKNOWS && window.JKNOWS.owns && window.JKNOWS.owns(t)) where = 'device';`
   Without it "how do you know that" and "what food do I like" go to the AI, which cannot know.
2. `chain.js mind()` already sends `JABOUT.about(t).block` and adds `after`. Two gaps: (a) "what should i cook tonight", "what should i do today", "what should i focus on this week" count as news (`AG.freshIn`) and take the web road, whose prompt has no `him`: add it there, or keep "should i" off that road; (b) the first question after opening can come before the teams are loaded: `await teams` before `F.ask`.
3. `offer0` on a reply is shown by nobody: one small line, two taps (`offer.yes`, `offer.no` are sentences to ask), then `JABOUT.asked()`.
4. Advice by the engine or a search: `r = JKNOWS.season(t, r, { ai: false })` on the finished answer.
5. Tools for the brains (in `JHANDS` by themselves): `memory_keep`, `memory_find`, `memory_correct`, `memory_forget`. APPBRAIN can import `mem/about.js` and `mem/tools.js`.
6. Service worker, new: `jarvis/mem/about.js?v=1`, `jarvis/mem/self.js?v=1`, `jarvis/mem/tools.js?v=1`. Raise `?v=`: `jarvis/{knows,learn,memstore,notice,recall}.js`, `jarvis/extra/memory.js`, `renaissance/jarvis-log.js`, `renaissance/memory.{js,css}`.

## Tests
TESTS_HERE

## Not done, not proven
- "i'm flying to lisbon on friday, what should i pack": kept private with a key, the market calendar without one. The trip itself is kept and comes up the evening before.
- Goals and projects of the engine are not in `about()` yet (needs a read-only tool in `core/` and a pack rebuild). Next.
- Python browser tests cannot run here (no Python playwright). Only a real phone shows: how he hears names, and the page after a day of Safari cleaning up.
