# APPFACE, day of 01-01: the screen, the voice and the hands-free talk of the Claude-app JARVIS

Branch `day-0101p-appface`. Everything was tested with a pretend Claude in Chromium; no real Claude, phone, Mac or microphone was used.

## What he can now do (the sentence to say)
- Open JARVIS in the Claude app: the October 7 screen itself (the site's own code, not a copy of its look): reactor, panels, command bar. Phone, computer, small window, phone on its side.
- "Who was Marcus Aurelius?": the words appear as they come and he speaks them sentence by sentence. Tap or talk to cut him off.
- "Give me three ways to make my first $500, a plan": a long answer moves to wide glass with numbered steps and tables. Copy, "Think harder" and sources under it.
- Hands-free in Chrome on claude.ai: tap the core once, then just talk; he listens again after each answer. "Hands-free" and "Hey Jarvis" are switches in Settings.
- Claude app on the computer: one tap (or the space bar) per question. iPhone app: the keyboard's microphone; the words send themselves when he stops.
- JARVIS Desk (the computer build): "Put me on this computer", then "open Spotify" runs there, and SYSTEM CORE shows that computer.
- Settings: four Claude voices, one tap to hear each. Talks, My apps and Memory have their own sheets. Photos by button, paste or drop.

## Wire (lead)
1. Merge this branch as it is: `face/build.py` finds `mind/`, `hands/` and `jarvis/hands.js` by itself. Checked on `day-0101p-all` of 13:47 with the newest APPBRAIN and APPHANDS: builds, privacy check clean.
2. Two builds, as decided: the default never offers the install and has no permission list; `--computer` offers it, and with `--web-link` an answer that needs today's facts shows one door, "Ask the JARVIS that can search". Both seen in a browser.
3. `tests/test_jarvis_deep.py` needs nothing (APPBRAIN fitted it, 50/50 with `--build`); it skips the old screen. The new screen on a built page: `node tests/test_p0101_appface_page.cjs OUT/page`.
4. `docs/JARVIS_DEEP.md`, row "Look": "the October 7 screen of the site (`face/build.py`), WebGL in `face3d.js`; without WebGL the drawn reactor".
5. `tests/test_p0101_apphands_page.cjs`, last check: it looks for the word `hands.around` in the page. The mind asks the hands itself (APPBRAIN's way), so that one check can go; its other 21 pass.
6. `STATE.md`: "Claude-app JARVIS: new screen + voice on day-0101p-appface, waits for the lead's publish of two pages."

## Changed files
`tools/jarvis_deep/{page.html,deep.js,SEAM.md}`, new `tools/jarvis_deep/face/` (build, room, voice, answer, sheet, panels, site, stats, mind-now), four tests `tests/test_p0101_appface_*`.

## Tests
- Whole page 70/70 (seven screen sizes, safety, voice loop, moving reactor, walls like the app's). Voice 100/100, answer view 55/55, stand-in mind 65/65.
- On the joined build: page sizes 42/42, safety 12/12, voice 8/8, APPBRAIN 122 + 39, hands page 21/22 (point 5). No-gold and no-Greek guards pass.
- Two faults between teams found there and fixed here: `env.hands` meant two things, so the installed app had no hands; "Copy" said it copied but did not.

## Only the real thing can show
- Frames a second on his phone (10 to 12 here, drawn without a graphics chip); the blur over the moving picture is off on phones to help.
- Which voice he likes: "Buttery" is the only one reported as British, and no source says which are male. He should tap through them.
- The iPhone keyboard microphone, Safari, echo on loud speakers, the microphone in the installed app.

## Did not work / not done
- No microphone for a page inside the iPhone Claude app: the platform has none. Real hands-free there is not possible.
- Without Claude, the mind answers some world questions from the records ("the seventh planet" gave the payrolls date). APPBRAIN's part.
- The home line can say "PC silent: check the PC" from an old copy.

## Next
His own wake word in the installed app; the talks shared between the phone and the computer page.
