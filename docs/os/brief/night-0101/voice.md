# VOICE, 01-01: heard on every page, and heard again after a call

Branch `night-0101-voice`. All of it with a pretend voice that hums and a pretend phone call. **Nobody has heard it on a real iPhone yet.**

## What he can now do
| He says or does | What happens |
|---|---|
| Types a question in the small JARVIS on any page | It is answered out loud, as on the JARVIS page (speaker on). Before, only a spoken question was. Not on Personal pages: there only when he spoke |
| A call, a lock or another app took the sound | JARVIS does not pretend. "Tap an empty place and I say it", and the next tap says the answer. A tap on a button or field = he moved on, the old answer is dropped |
| The iPhone says "sound is on" but it stands still | The dead speaker is thrown away and a new one opened, without a tap where the browser allows it |
| Turns the speaker off on one page | Every other open page stops too |
| "Pronounce Kwame as Kwah may." / "Forget how to say Kwame." | Said that way from then on, on this device only |
| Hears numbers | "1/2 cup" = half a cup (was "one out of two"), 12/31 = December the thirty-first, the 1990s, call 911, Room 204, Henry VIII, 6'2", 123 Main St., $10-15, "$1,500 + $79 a month" |
| Opens the Siri page | Four steps instead of six, one picture each |

The first tap on the JARVIS page no longer claims the phone's sound: his music should go on until JARVIS really speaks.

## So it cannot happen again
- The way to the speaker is one list in `say.js`, the speaker last. I took the speaker out on purpose: the listening tests went red at once.
- `test_n0101_voice_guard.mjs` looks through 988 files for working code stuck behind a comment, and for anything that speaks past `say.js`.
- `test_n0101_voice_pages.cjs` listens at the speaker on the JARVIS, Voice, NQ brief, newspaper, sales room and client desk pages, and in the small JARVIS on Home, Planner, Money and NQ.

## Wire (files I do not own)
1. **The guard found the same accident in `nq/nqdesk.js` line 759**: each bot's age has not been drawn. Put `c.appendChild(el('span', 'hx-bot-age', b.ageText || ''));` on its own line, in front of the comment. Then take the `nq/nqdesk.js:759` exception out of `test_n0101_voice_guard.mjs`. Look at the page: the card gets one line more.
2. Version tags: `jarvis-voice.js?v=7` (`more.html`), `anywhere-ask.js?v=26` (`anywhere.js` line 120) and with it `anywhere.js?v=27` (`theme.js` line 181), `shortcuts.js?v=4` and `shortcuts.css?v=1` (`shortcuts.html`). `say.js`, `speech-text.js`, `voice-mode.js` are loaded without a tag: the `sw.js` bump must refresh them together (`say.js` and `voice-mode.js` need each other's new version).
3. `tests/run_area.py`: add the two new tests. The browser one takes parts: `pages`, `tap`, `whole`, `sheet`, `siri`.
4. `renaissance/second-brain.html` has no JARVIS button: it does not load `theme.js`.
5. READER / WORLD, wrong answers I met: "whats 3/4 of 200" (no answer), "split $86.40 four ways with 20% tip" (the tip is left out), "add milk, eggs and 2 lbs of flour" (becomes "2, flour"), "explain the 4% rule" (talks about the keep-alive), "what is a drawdown" (lists his accounts).

## Changed files
`jarvis/{say,speech-text,voice-mode,anywhere-ask,shortcuts}.js`, `jarvis/shortcuts.css`, `jarvis/voice.html`, `renaissance/jarvis-voice.js`. Tests: two new, `test_say_heard.cjs` (waits for the answer before to end), `test_jarvis_shortcuts.py` and `commands_siri.cjs` (four steps).

## Tests
| Suite | Result |
|---|---|
| `test_n0101_voice_guard.mjs` | 6 of 6 |
| `test_n0101_voice_pages.cjs` | pages 7, tap 13, whole 4, sheet 8, siri 5, all green |
| `test_say_heard`, `test_say`, `catalog/test_voice`, `test_jarvis_page` | 5 of 5, 28 of 28, 20 of 20, 47 of 47 |
| `test_jarvis_speech`, `test_w26_j_voice`, `test_live_core`, `test_live_ask`, `test_ramble` | 21, 98, 105, 53, 47, all green |
| `jarvis_anywhere.cjs` sheet + ask, `commands_voice`, `commands_siri`, `test_few_words`, no gold, no Greek, theme switch | green |
| `test_jarvis_talk.cjs small` | 51 of 53, the same two red on the base ("morning jarvis", "you up?") |
| `catalog/test_hello.cjs` | red, 1 to 3 of 4 from run to run, 1 of 4 on the base |
| `jarvis_anywhere.cjs` phone + desk | red for one page only, `second-brain.html` (Wire 4) |
| `test_jarvis_shortcuts.py` | **not run**: this machine has no Python Playwright. The Siri page is checked in Node instead |

## Only a real iPhone can show
- Whether he is heard with the silent switch on, after a real call, after a lock, and whether music really goes on until he speaks.
- How the real voice says the new words. First word: a ready-made line started in under 0.1 s here; the real voice's own speed was not measured.
- The Siri steps: written from what Apple's app is known to show, not tried on a phone.
