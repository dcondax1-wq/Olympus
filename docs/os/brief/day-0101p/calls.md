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

## Wire (2, 3 and 4 tried in Chromium on a changed copy; the rest not)
1. `core/NEEDS.txt`, add: `tools/web_public/jarvis/calls/steps.json` (without it the helper has no steps).
2. `renaissance/jarvis-ask.js`, `goes()`: `obsidian|facetime|webcal` -> `obsidian|facetime|facetime-audio|discord|webcal` (else the Discord button is dropped on a computer).
3. Same file, the `r.apps` line: `.forEach((x) => { const a = el('a', 'jgo', ...` -> `.forEach((x, i) => { const a = el('a', i ? 'jgo' : 'jgo keep', ...` (else the one button he needs hides behind "More").
4. `renaissance/os/phone.js`, `KEEP`: `(?:save|note|jot|` -> `(?:call|ring|dial|redial|hang up|face ?time|text|message|dm|save|note|jot|` (else "call mom" in the first seconds after opening gets the old page's "I have no number").
5. `docs/INDEX.md`: `| [CALLS](CALLS.md) | **ref** | what each app allows for calls and messages, per device |` Lead: `?v=` tags and `sw.js` for `jarvis/extra/calls.js` and `jarvis/calls/*`, pocket rebuild, STATE.md.
6. BRAIN: `call_person` and `message_person` register in `JHANDS` with `ask: 'first'` (an AI's wish waits for his yes; his own sentence comes through my ear and needs none). GUARD's `hands.patch` changes nothing for them.
7. The brief itself (`docs/os/brief/JARVIS_0101P.md`) and GUARD's `tests/test_breakers_calls.mjs` still hold the real example name; so do my commits before this one. A squash when landing keeps mine out.

**New files:** `tools/web_public/jarvis/calls/{index,book,ways,discord.mac}.js`, `calls/discord.win.ps1`, `calls/steps.json`, `jarvis/extra/calls.js`, `core/tools_dial.py`, `docs/CALLS.md`, this file, `tests/test_p0101_calls_{talk.mjs,hands.py,steps.py}`.

## Tests
- `PWSH=<pwsh 7> python3 tests/test_p0101_calls_steps.py`: Mac 33 of 33, Windows 33 of 33, against a pretend Discord (pwsh 7 on Linux, not 5.1). Without pwsh the Windows half is skipped and says so.
- `node tests/test_p0101_calls_talk.mjs`: 30 of 30, and 31 of 31 with BRAIN's list (`JHANDS_FILE=<hands.js>`); 25 sentences that only talk about a call (most of them GUARD's) ring nobody.
- GUARD's `calls.patch` is in; `tests/test_breakers_calls.mjs` of day-0101p-guard: 11 of 11.
- My ear against about 5,000 sentences out of the other tests and files: it stays out of his leads, his planner and "who can I call" (it did not before: calling a lead by name asked for Discord instead of opening its card).
- `python3 -m unittest tests.test_p0101_calls_hands`: 10 of 10. `tests/test_no_gold.py`, `tests/test_no_greek_theme.py`: green.
- Real page in Chromium, iPhone and Mac size: the whole first conversation, with Wire 2 to 4 in place the button is seen (48 px).
- A second reader went through both scripts: 12 findings, 11 fixed, the Windows front one solved another way (below). Among them: ringing twice after an error, a search that could type into the open chat, an old chat with the same name.

## Only his devices can show
Whether `Ctrl + '` is Discord's call key on the Mac (if not, the button is pressed; "use the other call key" changes it); what Discord writes in its window title today; links from the home-screen icon; `&body=` in Messages. Mac: Accessibility (and System Events under Automation) has to be switched on once, macOS asks. If Discord's search field looks different to the system than expected, nothing is typed and he is asked for the link.

## Did not work
- Windows lets a program in the back bring another window to the front only in some cases. So the page opens the Discord link itself; the browser asks "Open Discord?" once, tick "always". By voice alone it can still say "Click Discord once". A trick with a pretend mouse move was proposed and left out.
- No app lets a page ring a friend with no press: on the iPhone one or two taps stay, in every app.
- The very first visit on a device: the first sentence waits until the engine is loaded (10 to 17 s here with software graphics). After that, calls answer in 4 to 390 ms.

**Next I would build:** His people book on all his devices (today each device has its own), and the same press for WhatsApp and FaceTime on the Mac.
