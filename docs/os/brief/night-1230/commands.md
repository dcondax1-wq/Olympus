# COMMANDS lane, night of 12-30 (branch night-1230-commands)

## What he can do now (his words)
| Say | What happens |
|---|---|
| hold the round button and talk | he listens at once; after the first time a tap is enough |
| what am I looking at · explain this chart · is that good · read this page to me · compare it with last week | answered from the page he is on |
| scroll down · next one · open the third one · open Money · only show me ATLAS · bigger · go dark | done on the page, with Undo. "go dark and make it bigger" = both |
| no, I said ATLAS · never mind · undo that | corrected, dropped, put back; a corrected name is remembered |
| what can I say here | the ten best for this page, the ones he uses first |
| listen for hey JARVIS · listen for two claps | while a page is open and visible, with a sign; nothing when hidden or closed |
| lights off · movie night · play something calm · wake me at half past six · take me home · do not disturb | first time: one sentence on the shortcut to make; after that the words are enough |
| set a timer for 10 minutes · nah make it 15 · how long is left · cancel it | one timer, one list; the same for an alarm, the lights, dark mode, music, a text ("make it 20"), the way there, his speed, a note |
| (after a refused order) just do it · yes · only for an hour · make it 5 | the no holds, and no number touches a timer |
| did you send it? · open Notes on my Mac (none paired) | an honest no |
| when I say movie night, run Dim | learned; "forget movie night" ends it |
| call (number) · text (number) I am running late | his own app opens with it; he presses the button |
| I am driving | large words, one big button, spoken back |
| Hey Siri, JARVIS (page `jarvis/shortcuts.html`) | one shortcut in six steps, then any question; plus twelve ready sentences, one action each |
| Mac: put Safari and Notes side by side · type what I say · set up my trading desk · hide everything · listen for hey Jarvis | docs/os/MAC.md |

Doors, locks, trades, bots, money and sending are refused by voice. A yes is never taken from the room microphone on the Mac.

## Wire (files I do not own)
- **`renaissance/os/jarvis-plus.js` (MIND): the last thing he set, `jarvis/act-thread.js`. Without it the talk test stays at 17 of 52 on the JARVIS page.** Replace the start of the `J.ask = async (t, op) => { const r = await ask(t, op); by` line with these two, the rest of the line stays; then raise its `?v=11` in os.js and phone.js:
```
  const thread = import('../../jarvis/act-thread.js?v=1').then((m) => m.createThread({ ask, page, OS })).catch(() => null);
  J.ask = async (t, op) => { const T = await thread, pic = op && op.images && op.images.length, h = T && !pic ? await T.hear(t).catch(() => null) : null, r = h || (await ask(t, op)); if (T && !pic) T.note(t, r); by
```
- `chain.js` needs nothing. If MIND builds its own "it" (follow.js), let `act-thread.js` hear first: it returns null for all that is not its own.
- `renaissance/theme.js`: `jarvis/anywhere.js?v=22` -> `?v=23`
- `renaissance/more.html`: `jarvis-voice.js?v=3` -> `?v=4`
- `jarvis/sw.js`: `./shortcuts.js?v=3` -> `./shortcuts.js?v=4`, and add `./shortcuts.css?v=1`. **Until then `tools/site_checks.py` (in smoke) is red with this one fault, and it comes from this lane**
- `sw.js`, if it lists files: `jarvis/act-thread.js?v=1`, `jarvis/anywhere-do.js?v=1`, `jarvis/anywhere-house.js?v=1`, `jarvis/anywhere-wake.js?v=1`, `jarvis/anywhere-ask.js?v=22`, `jarvis/anywhere.css?v=6`, `jarvis/shortcuts.js?v=4`, `jarvis/shortcuts.css?v=1`
- `core/rooms.json`, id siri-shortcuts, purpose: "Hey Siri, JARVIS in six steps, twelve ready sentences, the house shortcuts"
- `jarvis/pocket/` (SPEED) was rebuilt here: build it again after the merge (`tools/pocket_build.py`), do not merge it by hand. New core file: `core/tools_macvoice.py`.

## Tests
| Test | Result |
|---|---|
| test_commands_lines.mjs | 208 spoken lines, over 40 that must do nothing; 50 more checks; 0 failed |
| commands_voice.cjs (pretend microphone and recognition) · commands_siri.cjs | all green |
| test_jarvis_thread.mjs (new, no browser) | 104 ok, 0 failed |
| the lead's test_jarvis_talk.cjs, on a copy with the wire lines in | do 17 -> 52 of 52, also with a pretend key; hard 16 -> 23 of 64 (with a key 49 -> 51), small +2, day +1, work and money the same; no line got worse. In a first run of all parts at once the page closed itself, in both versions; one part at a time it did not |
| pocket, pocket_page, core_mind, core_hand, act_ring, act, chain, jarvis_page, on that copy | green; j_cap 78 of 82, the same four red without the change |
| test_core_macvoice.py (new) | 25, OK |
| w26 anywhere, w26 j_voice 83, jarvis_anywhere, point, senses 97, skills 281 and 82, zeus 119, intro_once, daytruth 16, go 76, core desk screen, catalog voice 20 | green |
| smoke.py | 10 of 11; the one red is the `jarvis/sw.js` line under Wire. Core mac, windows, install, server, missions; no gold, no Greek, theme switch: green |
| catalog suites | green except three that were red before (same without my change): change `test_when_normal`, flagship `test_J001_normal`, talk `test_sixty_in_a_row`. They break when Friday is tomorrow or something is due today |
| test_jarvis_shortcuts.py (rewritten for the new page), test_jarvis_hub, test_no_old_nav | NOT run: Python has no Playwright here. The page part of the first is covered by commands_siri.cjs |

## Only his phone, Mac or key can show
- iPhone: whether speech recognition exists in the installed app and where its sound goes (he is asked first when the phone does not promise "on this device"); the six Siri steps by hand; Maps opening by car; whether Safari speaks without a tap.
- Mac: `core/mac/word.swift` was never compiled; window and typing scripts ran on a pretend Mac only. If the build fails, claps are not touched: it is a separate app.

## Left
- One timer list means: on a phone the page's own list (it rings while Olympus is open), on a computer the engine's. A timer set in the first seconds, before the engine is awake, is in the page's list too, but "make it 15" waits for the engine.
- An empty file `/x` was made by mistake in this rented container, outside the repo.
- "Type what I say" writes "five" as 5.
