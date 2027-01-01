# PHONE: what he can now do on his iPhone (Fri 2027-01-01, branch `day-0101p-phone`)

| He says | What happens |
|---|---|
| "open youtube and search lofi", "open spotify and play some jazz", "search running shoes on amazon" | **Phone and computer.** Typed: that app or page opens on the right search in the same key press, also before the engine is awake. Said out loud: one button with the search in it |
| "open Spotify", "open the Hevy app", "get youtube up" | 121 iPhone apps |
| "put on some Drake" | asks once Spotify or Apple Music, then always there. He taps the song |
| "take me to the gym", "gas near me", "uber home" | the way or the ride, in his app. Where home is he says once; it stays on the phone |
| "my liked songs on spotify", "tweet The new site is live" | 67 apps open a named place, 15 take his words. He presses post |
| "lights off", "set an alarm for 7", "do not disturb", "pause the music" | **one tap opens the right app**, in the normal answer. "Do it by word next time" (one shortcut) waits behind "More"; a shortcut he already made just runs |
| "run my Gym shortcut"; "Hey Siri, JARVIS", then any sentence | his shortcut by name; one Siri shortcut, three pictures, 24 recipes: `jarvis/shortcuts.html` |

Each app, its links and the maker's page: `tools/web_public/jarvis/apps60/PHONE.md`.

## Wire
1. **Most important, with his AI key on.** `renaissance/os/jarvis-plus.js`, in `createFront({ ... onhand:`: after `ONHAND.test(tidyUrl(t)) ||` add `!!(window.JPHONE && window.JPHONE.owns && window.JPHONE.owns(t)) ||`. Without it "open youtube and search lofi" goes to the AI first: five requests, seconds lost. Tried on the join with a pretend key: none sent. `tests/test_p0101_phone_open.cjs` prints [WIRE] until the line is in, then checks it.
2. `jarvis/shortcuts.html`: raise `shortcuts.js?v=5` and `shortcuts.css?v=2`. New file `jarvis/act-doors.js` (imported by `act.js`): raise the `?v=` of `act.js` where it has one.
3. `tests/test_n0101_voice_pages.cjs` line 61: `l.length === 4` -> `l.length === 3` (three steps on purpose). Red until then.
4. `tests/commands_voice.cjs` line 74: "lights off" on his own page may now be answered by PHONE ("one tap away, in the Home app"), as EXAM asked. Green when run alone today, because the test speaks before my part is loaded.
5. LIVE, `jarvis-voice.js`: "volume ..." changes only his own voice; its remark should say so ("My voice. The phone's own volume is on its side buttons.").
6. My branch holds the join 01b496a0f (conflict in `extra/phone.js` settled: mine is the newer one), so merging it is clean.

## Changed files
`jarvis/apps60/**` (new), `jarvis/act-doors.js` (new), `jarvis/act.js` (2 lines), `jarvis/extra/phone.js`, `jarvis/shortcuts.{html,js,css}`, `tests/test_p0101_phone_*`, `tests/p0101_phone/`, on purpose `tests/commands_siri.cjs`, `tests/test_jarvis_shortcuts.py`.

## Tests
- **Sentences never seen before, first try:** ordinary 92.5% of 120 and 91.3% of 200, slang 67.0% of 220, hard on purpose 47.8% of 160. In all: 1 wrong app and 3 openings nobody asked for in the last two exams. After fixing the causes 96.6 to 100%, but those sentences are known now, so only the first numbers say what to expect.
- On the join 01b496a0f with my files: new `test_p0101_phone_open.cjs` 48 of 48 (ten apps on phone and on computer, spoken, before the engine, with a pretend key and Wire 1), page 31 of 31, Siri 54 of 54, links 40 of 40, act 654, no gold 9 of 9 (its picture part skipped). BRAIN 38 and 120, CALLS 31, GUARD 79, 13 and 11: green next to mine.
- 14,595 sentences from the repo's own tests and docs: 25 open something, nearly all real app wishes, none about trading. NinjaTrader, brokers, bots and trades are never opened or run.
- Left to others: "start a Zoom" (CALLS), "... on my Mac / PC", a spoken wish where the Mac or PC itself can do it, "google ..." with a key (the AI), looking for clients. "The closest star to earth" no longer opens the map.

## Only a real iPhone can show
Nothing was tried on one. Weakest links, try first: Settings, Camera, Home, Journal, Canva, Apple Music / Podcasts / TV search, TikTok search, Uber to a typed address, Lyft. Also which questions iOS asks. 10 apps have no link and go through one shortcut each.

## What does not work
No link starts a song. Facebook and LinkedIn take no words. JARVIS cannot see whether an app opened or a shortcut ran, so he never says "done". Siri opens Safari, which shares no storage with the app on the Home Screen. The FaceTime recipe rings as soon as his shortcut runs.

## Next
Ready-made signed shortcuts from his Mac (one tap instead of building); exact Apple Music links through Apple's free search, if that host is allowed.
