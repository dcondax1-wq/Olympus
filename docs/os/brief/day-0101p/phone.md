# PHONE: what he can now do on his iPhone (Fri 2027-01-01, branch `day-0101p-phone`)

| He says | What happens |
|---|---|
| "open Spotify", "open the Hevy app", "get youtube up" | 121 apps. Typed: it opens in that tap. Said out loud: one big button (Apple lets a page open an app only inside a tap) |
| "put on some Drake" | asks once Spotify or Apple Music, then always there. He taps the song |
| "take me to the gym", "gas near me", "directions to the airport on Google Maps" | the way, in his maps app |
| "uber home" | asks once where home is, kept on the phone only. He confirms the ride |
| "search TikTok for air fryer recipes", "my liked songs on spotify", "tweet The new site is live" | 54 apps search, 67 open a named place, 15 take his words. He presses post |
| "run my Gym shortcut", "turn on low power mode", "set an alarm for 7" | his own shortcut by name; the first time the page shows how to make it |
| "Hey Siri, JARVIS", then any sentence | one shortcut, three pictures: `jarvis/shortcuts.html`, with 24 ready recipes and what an iPhone page cannot do |

Each app, its links and the maker's page: `tools/web_public/jarvis/apps60/PHONE.md`.

## Wire
1. **Most important.** `renaissance/jarvis-voice.js`, first line in `around(t)`: `if (window.JPHONE && window.JPHONE.takes(t)) return false;` Without it spoken "play some Drake" and "directions to the gym" go to the house and ask for a shortcut. Tried on the join in Chromium: both reach me, lights, alarm, pause and next song stay with the house.
2. `jarvis/shortcuts.html`: raise `shortcuts.js?v=5` and `shortcuts.css?v=2`. The usual `sw.js` version and pocket rebuild; nothing to list there, no JARVIS part is in its SHELL.
3. `tests/test_n0101_voice_pages.cjs` line 61: `l.length === 4` -> `l.length === 3` (the Siri page has three steps on purpose). Red until then, 36 of 37.
4. `jarvis/anywhere-house.js` line 29: the Shortcuts action is called "Open Directions", not "Show Directions".
5. `jarvis/anywhere-ask.js`, before `house.hear(s)`: the same check as 1. JPHONE lives on JARVIS's own page only, so other pages also need `import('./apps60/phone.js')`. Not tried.
6. BRAIN: nothing. `open_app`, `play_music`, `directions`, `get_ride`, `run_shortcut` register in `JHANDS`; an app or search he did not say himself waits for his yes.

## Changed files
`jarvis/apps60/**` (new), `jarvis/extra/phone.js`, `jarvis/shortcuts.{html,js,css}`, `tests/test_p0101_phone_*`, `tests/p0101_phone/`, on purpose `tests/commands_siri.cjs`, `tests/test_jarvis_shortcuts.py`.

## Tests
- **Sentences never seen before, first try:** ordinary 92.5% of 120 and 91.3% of 200, slang 67.0% of 220, hard on purpose 47.8% of 160. In all: 1 wrong app and 3 openings nobody asked for in the last two exams. After fixing the causes 96.6 to 100%, but those sentences are known now, so only the first numbers say what to expect.
- On the joins d1a22da8 and d499a2b5d with my newest files: page 31 of 31, Siri 53 of 53. d499a2b5d as pushed has no `pocket/py/std-3e1bcec0.zip` and `rest-3e1bcec0.zip`, so no phone starts the engine there: run `python3 tools/pocket_build.py`, then `git add tools/web_public/jarvis/pocket/py`. Links 40 of 40, extra 5 of 5, no gold 9 of 9 (its picture part skipped), old Siri tests green. BRAIN 38 and 68, CALLS 31, GUARD's calls 11: green next to mine.
- 14,595 sentences from the repo's own tests and docs: 25 open something, nearly all real app wishes, none about trading. NinjaTrader, brokers, bots and trades are never opened or run.
- "start a Zoom" and "... on my Mac / PC" are left to CALLS and the computer teams.

## Only a real iPhone can show
Nothing was tried on one. Weakest links, try first: Settings, Camera, Home, Journal, Canva, Apple Music / Podcasts / TV search, TikTok search, Uber to a typed address, Lyft. Also which questions iOS asks. 10 apps have no link and go through one shortcut each.

## What does not work
No link starts a song. Facebook and LinkedIn take no words. JARVIS cannot see whether an app opened or a shortcut ran, so he never says "done". Siri opens Safari, which shares no storage with the app on the Home Screen. The FaceTime recipe rings as soon as his shortcut runs.

## Next
Ready-made signed shortcuts from his Mac (one tap instead of building); exact Apple Music links through Apple's free search, if that host is allowed.
