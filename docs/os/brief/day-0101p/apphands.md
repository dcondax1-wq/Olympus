# APPHANDS, day of 01-01: his hands on the computer (the installed Claude-app JARVIS)

Branch `day-0101p-apphands`. Tested on a pretend Mac and a pretend PC, and as a whole page in a real Chromium. No real Mac, PC or permission window was used.

## What he can now do (the sentence to say)
- "Open Spotify", "open my downloads", "open Notes and play Drake" (two orders in one sentence), "search the web for cheap monitors".
- "Play Drake", "pause", "next", "volume 30", "what is playing".
- "Call Nova on Discord": finds the chat by name, asks once if it is the right one and once if he may press the call button. Then "hang up", "call him back", "mute me".
- "FaceTime mom", "text mom I am late": from the Mac's Contacts. It opens ready; he presses call or send. The PC has no Contacts: there he is asked for the number once.
- "Look at my screen and tell me what is wrong". "Find the file budget", then "open 1".
- "Note: milk and eggs", "remind me tomorrow at 9 to call the bank", "put dentist on my calendar Friday at 3", "set a timer for 10 minutes". On the PC the reminder rings only while JARVIS is open, and the calendar page opens filled in for him to save.
- "Type: see you at five" (he sees it first, then it is pasted into the window behind; never into a terminal). "Lock my computer".
- `Option+Shift+Space` (Mac) or `Alt+Shift+J` (PC) brings him up. "Stay on top" makes him a small floating window.
- SYSTEM CORE shows the computer's real processor, memory, disk and battery (needs Wire 1).

## Wire (lead)
1. `git apply tests/fixtures/apphands/panels.patch` (`tools/jarvis_deep/face/panels.js`, APPFACE): SYSTEM CORE takes `hands.core`. Without it those bars show DATA, CLAUDE, PAGES.
2. Publish as its own page: `python tools/jarvis_deep.py OUT2 --computer` (APPBRAIN has the permission list and `desktop`). `deep.js` and `sheet.js` already call the hands: nothing to do there.
3. He installs it from the Claude desktop app, taps "Allow" in Settings once, and on the Mac switches on Accessibility (music search, typing, Discord) and Screen Recording (looking at the screen) when it tells him.

## Changed files
`tools/jarvis_deep/hands/` (14 files, `README.md` explains each), `tests/test_p0101_apphands_{kit,mac,win,guard}.mjs`, `tests/test_p0101_apphands_page.cjs`, `tests/fixtures/apphands/panels.patch`.

## Tests
| | Mac | PC | attacks | page in Chromium |
|---|---|---|---|---|
| my branch alone | 84/84 | 26/26 | 125/125 | 11/11 |
| joined with `day-0101p-all` bd7d30632, Wire 1 in | 109/109 | 30/30 | 143/143 | 21/21 |

Same numbers with GUARD's `calls.patch` and `app.patch` on top. Found and closed in my own part: a spoiled people list could open another page on an app's site, and 900 numbers could be rung.

## Red, not mine (newest join, 1:39 PM)
- `hands.patch` of GUARD no longer applies to BRAIN's newest `jarvis/hands.js` (3 of 4 hunks). Most of it is in, six lines of `test_breakers_app.mjs` are still red: the same call ten times, a job after Stop, the hidden end of a long order, a search that carries a balance, two open questions, an order split over two turns. BRAIN or GUARD should redo it before publishing.
- `test_breakers_calls.mjs` 10/11 with `calls.patch`: a spoiled list entry on the PC gives `discord://-/channels/@me/../../oauth2/authorize` (CALLS). My own door refuses it; other callers of CALLS may not.
- CALLS, small: after "Whose chat is that?", "hang up" is saved as a person's name.

## Only the real thing can show
The permission windows, a real Discord call, Spotify starting the first hit, the words in a Mac text message, the processor numbers on his Mac, the name macOS shows under Accessibility.

## Did not work
- `Option+Space` and `Alt+J`: the app wants two extra keys, so Shift is added. The Claude app asks for permission again after every publish of the page. Publish it rarely. His people list is kept per place: a name taught on the phone is not known here yet.

## Next
One people list for phone and computer; "what can you do here" as a card with buttons; a morning routine ("open my desk") that opens his own set of apps.
