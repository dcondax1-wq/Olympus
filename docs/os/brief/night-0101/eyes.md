# EYES: he shows a picture, JARVIS reads it on the phone (branch `night-0101-eyes`)

**Nothing of this answers on the live page until lines 1 and 2 under Wire are in.** The page sends a question with a picture past `extra/`. The page test puts both lines in by itself.

## What he can now do (tap the camera, pick the picture, then send or say it)
| Show | Say | He gets |
|---|---|---|
| a bill | "what is this" | "Northfield Power & Light: $84.20, due January 22." Yes = in his bills; a bill that comes once goes on his list for that day |
| a receipt | "scan this receipt" | shop, total, day. Yes = written down as spent |
| a business card | "save this card" | name, company, phone, mail. Yes = in his people |
| a van, a sign, a card | "whose truck is this" | never-contact list first, then the first email, not sent (works without a key when the words are readable) |
| a letter | "what does this letter want" | who, by when, what they ask. Yes = the day is on his list. A scam letter is called one |
| an error on a screen | "what does this error mean" | plain words and at most 4 steps, 16 kinds known |
| after that | "read it to me", "when is it due", "how much", "add it", "forget it" | about the last picture, for 10 minutes |
| with the free key | "what is wrong with this", "what does this cost to fix", "is this a fair price" | goes to Google, with its question first. A picture with a name, number or amount stays here until he says "ask Google" |

"Read this bill" without a picture: "Tap the camera and show me." The picture alone is then enough.

## Honest numbers (pictures I drew, invented names; Chromium on this machine, no real phone)
- Size: 5.9 MB, about 4.0 MB on the way, loaded at the first picture, then kept (works without signal, tested). On a slow line he says so after 17 s and the answer comes by itself.
- Time per picture: screenshot 0.3 to 2 s, photo 1 to 3 s, bad photo 1 to 5 s. One dark screen shot badly took 11 s. An iPhone is not measured.
- 16 pictures x 3 (screenshot, photo, bad photo) used while building: 47 of 48 fully right. 12 new ones x 3 never used before: **27 of 36 on the first run**, 34 of 36 after fixing the causes (so those 36 are no longer a fair test).
- The three left are bad photos with one thing missing. No wrong total or due date in any of the 84. Wrong: an office number in place of the mobile (fixed), and one item on a receipt read as 12.29 for 1.29 (items are now shown only when they add up). Handwriting, crumpled paper, other languages: not tested, expect poor.

## Wire
1. MIND, `renaissance/os/jarvis-plus.js`, first line inside `J.ask = async (t, op) => {`:
   `if (!(op && op.exact)) { const M = await teams, r = M && M.first ? await M.first(t, op).catch(() => null) : null; if (r) return heardBy(t, r); }`
2. Lead, `jarvis/extra/index.js`, before `return { hear, note`:
   `async function first(text, op) { for (const { name, m } of T) if (m.first) { const r = await Promise.resolve().then(() => m.first(text, op || {})).catch(() => null); if (r && r.text) return { ...r, team: name }; } return null; }`
   and make it `return { hear, first, note(...`. Without `first`, "add it" becomes the task "It".
3. SCREEN, `renaissance/jarvis-ask.js` `reply()`: `btn('pri', r.pending.label || 'Yes', ...)`. My replies carry a label ("Add to my bills"); now a bare Yes stands there and its question is behind More. The No button is hidden too by `jarvis-few.js` (`.jacts>:not(.pri):not(.keep)`).
4. SCREEN, same file, `pick()`: take out the line "Photos need a free AI key"; it is no longer true.
5. READER: after a task with a day, "what time is it" answers with that task. On the base too.
6. HOLO: I use `bill`, `paper`, `person`, `timeline`, `howto` from SHAPES.md. New ones show only on the joined code; not looked at there.

## Changed files
New `jarvis/ocr/{reader,sense,talk,worker,core}.js`, `core.wasm`, `eng.gz`, `LICENSE.txt`; `jarvis/extra/eyes.js`, `jarvis/eyes.js`; `docs/ASSETS_LICENSES.md`; `tests/fixtures/eyes_*`; two tests.

## Tests
`test_n0101_eyes.mjs` 431/431, `test_n0101_eyes_page.cjs` 23/23 (real page, Wire 1 and 2 put in, requests counted: nothing of a picture left). Old: senses 100, truck 39, agent 269, chain 56, extra 5, pocket_files 3: green. `test_sw_pages.py` could not run (no Python playwright here). `test_jarvis_page.cjs` 47/47 (without the Wire lines).

## Only a real phone or key can show
Seconds and memory on the iPhone, real photos, HEIC, and every answer that comes from Google (repair cost, fair price): the questions are written, no key has seen them.
