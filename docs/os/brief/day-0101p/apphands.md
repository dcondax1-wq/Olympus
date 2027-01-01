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
- SYSTEM CORE shows the computer's real processor, memory, disk and battery.

## Wire (lead)
1. Take this branch again: it has join 4475377b1 merged in and the stronger trade check (`jarvis/safety.js`) in the hands. Nothing else to edit: `deep.js`, `sheet.js` and `panels.js` already use the hands.
2. Publish it as its own page: `python tools/jarvis_deep.py OUT2 --computer`. My files hold no permission list; on the phone page they show nothing.
3. He installs it from the Claude desktop app, taps "Allow" in Settings once, and on the Mac switches on Accessibility (music search, typing, Discord) and Screen Recording (looking at the screen) when it tells him.

## Changed files
`tools/jarvis_deep/hands/` (14 files, `README.md` explains each), `tests/test_p0101_apphands_{kit,mac,win,guard}.mjs`, `tests/test_p0101_apphands_page.cjs`.

## Tests
| | Mac | PC | attacks | page in Chromium |
|---|---|---|---|---|
| my branch alone | 84/84 | 26/26 | 135/135 | 11/11 |
| joined with `day-0101p-all` a53c77da8 | 109/109 | 30/30 | 153/153 | 22/22 |

GUARD's own tests in that join: app 67/67, calls 11/11, reach 13/13. The red lines I reported at 1:44 PM are closed there.
Found and closed in my own part: a spoiled people list could open another page on an app's site; 900 numbers could be rung; my own trade check missed 51 of GUARD's 72 disguised orders
and 21 of 29 to be typed into a window (now 0 and 0); "open Notes and flatten" still opened Notes.
Small, CALLS: after "Whose chat is that?", "hang up" is saved as a person's name.

## Only the real thing can show
The permission windows, a real Discord call, Spotify starting the first hit, the words in a Mac text message, the processor numbers on his Mac, the name macOS shows under Accessibility.

## Did not work
- `Option+Space` and `Alt+J`: the app wants two extra keys, so Shift is added. The Claude app asks for permission again after every publish of the page. Publish it rarely. His people list is kept per place: a name taught on the phone is not known here yet.

## Next
One people list for phone and computer; "what can you do here" as a card with buttons; a morning routine ("open my desk") that opens his own set of apps.
