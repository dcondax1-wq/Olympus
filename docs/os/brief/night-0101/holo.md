# HOLO, 2027-01-01: a moving hologram instead of a paragraph

**What he can do now** (tried on the real page at 402 x 874, made-up names)
| Say | What stands there |
|---|---|
| "Add a bill: rent 1200 on the first", "What are my bills", "When is the phone bill due", "I paid the phone bill" | The bill as a glass card with its dollars and day; all bills as a file, with the total. Two fingers or "take phone apart" pulls one out |
| "Alder Roofing said yes to the starter", then "go" | The deal and its dollars on the way from found to paid; "go" changes the same object |
| "Make an invoice for Alder Roofing for 1500", "Make an agreement for Alder Roofing for the starter site" | The paper: lines, total, due day, what is still blank in red |
| "Draft an email to Maria that I will be late" | The letter coming out of its envelope. Nothing is sent |
| "Make a plan for today", "Plan my day" | The hours on a line; the list when nothing has a date |
| "Remember Maria is a baker in town", then "Who is Maria" | A person, and what he told JARVIS |
| "Show my missions" | The job as a stack of its steps |
| "How many days until Christmas" | The one figure, large |
| While a how-to stands: "next step", "say that again", "go back a step" (or a tap on the step) | The next step comes forward and he says it |

Ready as objects, they appear when an answer brings them: place and distance on a globe, game, two things side by side, file, website check, film / song / book, word, and the new weather. Fields: `SHAPES.md`. A numbered answer to a "how do I" question becomes a how-to by itself.

**Wire** (files I do not own; not applied, not tested together)
1. `jarvis/chain.js:228`. Without this every new `visual` from a JavaScript part is thrown away (Python tools work already):
   `const KINDS = /^(path|line|bars|day|compare|split|gauge|week|steps|bill|deal|person|place|game|howto|recipe|versus|job|file|paper|mail|site|fact|media|word|weather|hours|weekdays|month|timer|until|clock|list|table|timeline|card|doc|sum)$/;`
   and in `okVisual`, line 229, before `...(v.private`: `...(v.id ? { id: str(v.id, 80) } : {}),` (the id lets an object change in place).
2. `renaissance/jarvis-edge.js`, after the `SIGN` table, so the small signs beside the core are not all bars:
   `Object.assign(SIGN, { bill: 'M4 7h16v11H4zM4 11h16M8 15h3', deal: 'M4 16h16M6 16v-4M11 16v-6M16 13l3-3-3-3-3 3z', person: SIGN.card, place: 'M12 4a8 8 0 1 0 .01 0M4 12h16M12 4c-5 5-5 11 0 16M12 4c5 5 5 11 0 16', game: 'M4 7h6v10H4zM14 7h6v10h-6z', howto: SIGN.steps, versus: 'M4 5h6v14H4zM14 5h6v14h-6z', job: 'M6 6h12v3H6zM6 11h12v3H6zM6 16h12v3H6z', file: 'M7 4h7l4 4v12H7zM14 4v4h4', paper: 'M6 4h12v16H6zM9 9h6M9 13h6', mail: 'M4 7h16v11H4zM4 7l8 6 8-6', site: 'M4 5h16v14H4zM4 9h16', fact: 'M12 5v14M8 8l4-3', media: 'M8 5l11 7-11 7z', word: 'M5 19l6-14 6 14M7.500 14h7' });`
3. Raise `?v=` (I raised none): `jarvis-holo.js` in `jarvis-reactor.js:186` and `jarvis-scenes.js:51`; `jarvis-picture.js` in `jarvis-home.js:20`; `visuals-answer.js` and `visuals-apart.js` in `jarvis-picture.js:6-7`.
4. Rebuild the pocket once after joining. No pocket file is committed here.

**Changed files**: `renaissance/jarvis-holo.js`, `renaissance/jarvis-picture.js`, `jarvis/visuals-answer.js`, `jarvis/visuals-apart.js`. **New**: `renaissance/jarvis-holo-solid.js`, `jarvis/visuals-holo.js`, `tests/test_n0101_holo_answers.mjs`, `tests/test_n0101_holo_shapes.cjs`, `SHAPES.md`, this file.

**Tests**
- New: answers 39/39, shapes 31/31.
- Green: picture 50/50, holo 45/45, reactor 42/42, page 47/47, parts 42/42, tiles 11/11, few words 31/31, no gold 9/9, no Greek theme, light and dark switch, smoke 11/11.
- Red before me: `jarvis_visuals` 398/401 (on the known list); `jarvis_look` 60/61, "at night it is dark and stands still": the same failure on the untouched base, run alone. It is not on the known list yet.
- Not run: the full `run_jarvis.sh`, the pocket page tests.

**Only a real device can show**: smoothness on his iPhone (here there is no graphics chip; building a picture takes 0 to 5 ms, the person is the heaviest), how the two-finger pull feels, Safari itself (tested in Chromium only), reading from arm's length.

**Did not work, or not there yet**
- No internet here: weather, dictionary, Wikipedia and scores were drawn from sample data only, never from a live answer.
- With the smart brain off, "how do I unclog a drain", "how far is Denver from Chicago" and "write the first email to Alder Roofing" get no answer, so there is nothing to show.
- "Add a contact: Maria Lopez, owns a bakery, birthday March 4" is heard as a calendar date, and "Remember Maria owns a bakery" is kept but "Who is Maria" does not find it ("is a baker" works). Not my files.
- A deal shows only after somebody said yes; "How are my deals" answers about trading accounts. Not my files.
