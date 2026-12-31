# LIVE lane, night 12-30: the real conversation

Branch `night-1230-live`. Not tried with a real Google key or on a real iPhone: everything below is proven against a strict pretend Google and Chromium's pretend microphone and camera.

## What he can now do (once wired; needs his free Google key)
| He does or says | What happens |
|---|---|
| Taps the microphone once, then talks | JARVIS greets him with the one thing that matters, answers by voice, keeps the thread. He can cut him off mid-sentence |
| "How close is ATLAS to payout?" | The dashboards' exact number, spoken, with its picture on the screen |
| "What is on my planner today?" | Private: on the screen only. Google never gets the text. "Read it to me" = the phone's own voice, microphone shut |
| "Set a timer for ten minutes" / "Add a task: ..." | His own words run at once when the engine says it is safe; anything else shows Yes / No and waits for his spoken yes or his tap |
| "What am I looking at?" / "Read this" / Camera button | One picture, or one a second with a small preview and a red light. A letter or bill: he is told Google may keep it, and it waits for yes. Passwords and IDs are refused |
| "Take notes while I talk." ... "That's all." | Written along in silence, then Save / Copy |
| "Translate between Spanish and English." ... "Stop translating." | Interpreter for two people on one phone |
| "Let's practice a sales call with a roofer." ... "End the call." | An invented owner who pushes back, then a score counted on the phone |
| "Louder / quieter / slower / faster", "Open trading", "Good night" | Volume and pace; the page opens over this one and the talk goes on; hangs up |
| Voice button | Five voices with "Hear it", hold to talk for a loud place, a new key |

Orders to trade, arm, size or close are refused before any tool runs, from the model's words or his. A yes that JARVIS says, his own voice echoing back, or a yes before he heard what it is for does not count.
No key: today's voice stays on the button, and "Have a real talk with JARVIS" opens three steps with a test that really opens a talk.

## Wire (files I do not own)
1. `renaissance/more.html`, before the `os/phone.js` line: `<script type="module" src="jarvis-talk.js?v=1"></script>`. It draws its own markup and css. **Without this line nothing shows.**
2. `jarvis/chain.js` (MIND): `J.ask(q, { exact: true })` must never use an AI. First line of `agentOn` and of `smartActive`: `if (run && run.opt && run.opt.exact) return false;`. Until then a question the dashboards cannot answer may go to his AI key first; the live voice still only gets public, known answers.
3. `renaissance/os/jarvis-plus.js`: a question asked with `opt.exact` goes straight to the page's own answer.
4. DESIGN: `jarvis:show` can be cancelled. Call `preventDefault()` when you draw it, or the page's own card shows it. Detail: `{ kind, title, data, visual, text, from, private, live }`. `<html data-jt="1">` is set during a talk; on phones the round part buttons are hidden then.
5. `sw.js` / version tags: `jarvis/live/{live,ask,sound,who,talk,worklet}.js`, `renaissance/jarvis-talk.js`. The `?v=1` tags inside talk.js and jarvis-talk.js must be bumped together. If `chain.js?v=35` changes, change it in `jarvis/live/talk.js` too, and `jarvis-brief.js?v=10` likewise.
6. `tests/run_area.py`: node suites `test_live_core.mjs`, `test_live_ask.mjs`, `test_live_sound.mjs`; browser suite `test_live_page.cjs`.
7. `tests/test_no_greek_theme.py`, after the `jarvis-home.css` line, your call: `ALLOW[("renaissance/jarvis-talk.js", "purple")] = "the live talk on the JARVIS page, in the same violet as jarvis-home.css: page pure black, violet as lines, buttons and small dark cards"`. **Until then that guard is red once line 1 is in**, because my css is violet like the rest of this page.

For the others: `window.JLIVE_TALK = { start(), stop(), setup(), on, state, see(on) }`. `jarvis:words` keeps `{ text, done }` and adds `who`.

## Tests
| Suite | Result | Covers |
|---|---|---|
| `node tests/test_live_core.mjs` | 63 of 63 | the protocol: sound both ways, cut off within 150 ms, tools, reconnect, refusals, model change, echo |
| `node tests/test_live_ask.mjs` | 53 of 53 | private answers stay, his yes, orders refused, papers |
| `node tests/test_live_sound.mjs` | 22 of 22 | pitch, no clicks, silence at once |
| `node tests/test_live_page.cjs` | 89 of 89 in 7 parts | the real page: phone 402, small 320, laptop 1440 |

With line 1 wired in for the run: `test_jarvis_page.cjs` 46 of 46, `catalog/test_voice.cjs` 20 of 20, `test_no_gold.py` 9 of 9 (its browser part skips here), `test_no_greek_theme.py` red without line 7, green with it (tried, then undone).

## What only his phone or his key can show
- Whether Google takes the first message as written. If it refuses an optional field, a second try goes out without them; if both models refuse, he hears why and has today's voice.
- How fast he answers, how British the voices sound, whether Charon is the right one.
- iPhone: echo on the loudspeaker, the silent switch, coming back after a call, the camera while the microphone is open.
- The free allowance. The first model has no published daily number; the second allows 20 talks a day.

## Honest limits
- Whatever he says or shows in a live talk goes to Google, and on the free key Google may use it. The setup says so. Only answers from his own files are held back.
- What counts as private is decided by the rule files already in the repo (`brain.js`, `act.js`); when they do not load, everything counts as private.
- "This looks like a paper" from the picture alone is a rough guess (bright, grey, many hard edges). His words are the better sign.
- An iPhone ends the talk when it is locked or the app is closed. Within 12 minutes one tap picks up the thread.
- Links that leave Olympus end the talk; only Olympus pages open over it.

## Left
- A try with a real key, then tuning of the character and the pauses.
- Pictures in the talk's own card (DESIGN), and a longer memory of earlier talks (MIND).
