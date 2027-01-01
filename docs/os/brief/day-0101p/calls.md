# CALLS: what he can now do (Fri 2027-01-01, branch `day-0101p-calls`)

| He says | What happens |
|---|---|
| "call K1 TRX9" | **On his Mac or PC:** the first time he says "Discord", Discord finds the chat, he says "yes, that one". From then on: Discord opens, the title is checked, the call key goes down once, "Ringing K1 TRX9 on Discord." **On the iPhone:** he pastes the chat's link once; then a button opens the chat and he presses the phone |
| "call K1 TRX9 from my Mac" (on the iPhone) | the same on his paired computer |
| "mom's number is 410 555 0137", then "call mom", "facetime mom", "text mom I'm late" | the system's own question, he presses Call or Send |
| "Nova is on Telegram", then "call Nova on Telegram", "message Nova on Telegram: on my way" | the chat opens with the words in. Same for WhatsApp, Signal, Instagram, Snapchat, Messenger, Teams |
| "start a Zoom", "start a Google Meet" | a new room |
| "hang up", "answer the Discord call", "mute Discord", "call him back", "try again" | on the computer, in his Discord |
| "when I say Dee, I mean K1 TRX9", "who can you call", "only open the chat", "press the call button for me" | nicknames, his phone book, his choice |
| "call 911", "call the police", 112, 999, 988 | "Tap to call 911." and one button. Never somebody of his list, never by itself. (911 itself is mostly caught earlier by `jarvis/plain.js`, which has its own button) |

What each app allows on each device, with the pages: `docs/CALLS.md`. **His choice, asked once before the first key:** Discord warns about automated accounts and clears nothing. "No" = JARVIS only opens the chat.

**The first time with somebody (new):** "call Nora on discord" shows a card: "First time with Nora: give me your chat once.", a field with a Paste button (the clipboard is read only on that tap), "Open Discord", "Just open Discord next time" and the three things to tap. The right link: "Got it. Open Nora's chat, then tap the phone at the top right." and one button; on a computer with the helper it goes on to ring. "call Nora" and nobody knows Nora: Phone, FaceTime, Discord, WhatsApp, Instagram as buttons, then the same card. What he pastes is no question: it is in no log and goes to no server.

## Wire
1. Done by the lead: `NEEDS.txt`, `goes()`, `jgo keep`, `KEEP`, `INDEX.md`. New file to list wherever `jarvis/calls/*` is listed: `jarvis/calls/card.js`. `?v=` tags, `sw.js`, pocket rebuild: the lead.
2. The card needs nothing wired: it stands in the page's own place for cards (`.jobj`) and looks like the others (`.v`). Where there is no answer card (other pages) the old sentence with the steps comes instead.

**New files:** `tools/web_public/jarvis/calls/{index,book,ways,card,discord.mac}.js`, `calls/discord.win.ps1`, `calls/steps.json`, `jarvis/extra/calls.js`, `core/tools_dial.py`, `docs/CALLS.md`, this file, `tests/test_p0101_calls_{talk.mjs,page.cjs,hands.py,steps.py}`.

## Tests
- `PWSH=<pwsh 7> python3 tests/test_p0101_calls_steps.py`: Mac 33 of 33, Windows 33 of 33, against a pretend Discord (pwsh 7 on Linux, not 5.1). Without pwsh the Windows half is skipped and says so.
- `node tests/test_p0101_calls_talk.mjs`: 35 of 35, and 36 of 36 with BRAIN's list (`JHANDS_FILE=<hands.js>`); 25 sentences that only talk about a call (most of them GUARD's) ring nobody.
- GUARD's `calls.patch` is in; `tests/test_breakers_calls.mjs` of day-0101p-guard: 11 of 11.
- My ear against about 5,000 sentences out of the other tests and files: it stays out of his leads, his planner and "who can I call" (it did not before: calling a lead by name asked for Discord instead of opening its card).
- `python3 -m unittest tests.test_p0101_calls_hands`: 10 of 10. `tests/test_no_gold.py`, `tests/test_no_greek_theme.py`: green.
- `node tests/test_p0101_calls_page.cjs` (new): the real page at 402 x 874 and 1440 x 900, 12 of 12: everything on the card can be reached, is 44 px or more and 17 px or more, and the pasted link is in no request and in no sentence.
- **A fault found there:** the page cuts long sentences, so "call mom wed 3pm" reached me as "call mom" and would have started the call now. A piece of a plan, a task or a "don't" rings nobody any more.
- A second reader went through both scripts: 12 findings, 11 fixed, the Windows front one solved another way (below). Among them: ringing twice after an error, a search that could type into the open chat, an old chat with the same name.

## Only his devices can show
Whether `Ctrl + '` is Discord's call key on the Mac (if not, the button is pressed; "use the other call key" changes it); what Discord writes in its window title today; links from the home-screen icon; `&body=` in Messages. Mac: Accessibility (and System Events under Automation) has to be switched on once, macOS asks. If Discord's search field looks different to the system than expected, nothing is typed and he is asked for the link.

## Did not work
- Windows lets a program in the back bring another window to the front only in some cases. So the page opens the Discord link itself; the browser asks "Open Discord?" once, tick "always". By voice alone it can still say "Click Discord once". A trick with a pretend mouse move was proposed and left out.
- No app lets a page ring a friend with no press: on the iPhone one or two taps stay, in every app.
- The very first visit on a device: the first sentence waits until the engine is loaded (10 to 17 s here with software graphics). After that, calls answer in 4 to 390 ms.

**Next I would build:** His people book on all his devices (today each device has its own), and the same press for WhatsApp and FaceTime on the Mac.
