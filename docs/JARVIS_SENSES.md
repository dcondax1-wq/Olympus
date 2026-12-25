# JARVIS's eyes and voice (lane "senses", 2026-12-25)

Logic only, wired nowhere. The headers of the three files are the full contract; this page is what the lead wires and what is not proven.

| part | file | use |
|---|---|---|
| eyes | `jarvis/eyes.js` | `pickImage()` in a tap, `prepareAll(files)`, `createEyesPack({ look, provider, images })` |
| conversation | `jarvis/voice-mode.js` `createConversation()` | one button: `talk.tap()`. Events `jarvis:talk`, `jarvis:level` |
| voices, hearing | `jarvis/voice-engines.js` | `createTalker`, `createHearing`, `createLevels`, `createMic`, `wordsFromAsk`, `wavOf` |

Try it: serve the repo, open `tests/fixtures/senses.html`.

## The lead wires
1. `sw.js`: save `eyes.js`, `voice-engines.js`, `prosody.js`, `speech-text.js`, `now.js`, or it needs a signal.
2. `look({ images, prompt, provider })` = the agent's model call. `provider` = every company the call may reach (`['groq','gemini']`); all are named in his yes. agent.js falls over between his keys, so pass the list of all his keys that see pictures. A picture passed straight to `A.ask({ images })` skips this question: go through the pack, or call `createConsent().check()` first.
3. A reply's `pending.confirm()` / `.cancel()` = his yes / no (`send_picture`, `add_bill`). `undo()` on an added bill.
4. `answer: (t, { signal }) => wordsFromAsk(() => J.ask(t))`. With agent.js `onWords`: `{ whole: true, numbersChecked: true }`. Put `private: false` in the `jarvis:words` detail when no private tool answered: only then may a cloud voice say those words (otherwise the phone's voice does).
5. `device: (c) => nv.descriptor(c)` gives the talker George (neural-voice.js) when there is no key.
6. `jarvis/index.html` must still not load `voice-engines.js` (tests/test_jarvis_engines.py): the new face does. Load it before the tap: an iPhone allows sound and mic only inside one.

## Limits (providers' docs, 2026-12-25)
- Groq voice (Orpheus): 200 characters a request, 10 a minute, 100 a day. Groq hearing (Whisper turbo): 10 a minute, 100 a day. About 30 to 50 spoken answers a day; then Gemini, then the phone's voice, by itself. Groq's page labels that table its Developer plan; the free plan may be lower.
- Gemini speech: free, limits not published. Its 3.1 preview and 2.5 speech models stop 2027-01-30.
- Groq asks for a one-time OK of the voice's terms in its console before the first use.

## Only a real iPhone can prove
- The speaker (not the earpiece) and the loudness while the mic is open. Too quiet: `loud: true` (then he cuts in by tap).
- The ring/silent switch, a phone call coming in, Siri, AirPods.
- Cutting in by talking over the phone's own voice (echo). A made voice (Groq / Gemini) should be easier.
- The microphone question in the installed app, and whether it asks again each time.
- Without a key: how often iOS lets its dictation restart by itself. If not, he is told to tap.
- A real HEIC photo. Chromium here cannot open one; it says so plainly.

Tests: `node tests/test_jarvis_senses.mjs` (~10 s), `--browser talk`, `--browser pics` (a fake mic, fake companies).
