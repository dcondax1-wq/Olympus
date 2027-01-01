# MACHANDS: his MacBook does what he says (Fri 2027-01-01)
**Not tried on a real Mac.** Everything ran on a pretend Mac; each macOS script ran once against a stand-in.

## What he can say (on the Mac as it stands; from the phone add "on my Mac")
| Say | What happens |
|---|---|
| *call Nova_7 on discord* | His Discord opens the chat. The first time it asks: is this the right chat, and may I press call. His yes, and it rings. Another name on the chat: it asks and rings nobody. *hang up* ends it |
| *facetime mom*, *call mom*, *text mom I'm late*, *message Nova_7 on discord that I'm on* | the call or the message stands ready; the last press is his. A message stays whole, and half a name is asked about |
| *make a note on my Mac: ...*, *remind me on my Mac to ... at 5pm* | Apple Notes, Reminders, Calendar |
| *open Spotify*, *open youtube*, *play Drake*, *volume 30*, *put Safari on the left and Notes on the right* | at once |
| *take a screenshot and put it in downloads*, *tidy my downloads* | tidy shows the plan first |
| *set up my trading desk*; *what is slowing my Mac* | his own pages only; the one program, and what to do |
| *call Nova_7 on discord and mute the music* | up to four Mac jobs in one sentence |
| *allow yourself to control my Mac* | one page with the picture of the switch |
| *update yourself* | the helper updates; by itself every 6 hours when idle, back to the old one after 3 bad starts |
| *pair this browser* | Chrome or Firefox on the Mac reaches the helper directly with a one-time code. Safari does not allow it |

NinjaTrader, trades, buying, sending by itself, passwords and deleting stay refused. A plan made by an AI cannot use the new jobs. What he copied is shown, never spoken or kept.

**The one line he pastes once** (Terminal on the Mac, after this is on `pc`): `bash -c "$(curl -fsSL https://raw.githubusercontent.com/dcondax1-wq/Olympus/pc/docs/mac/olympus.sh)"`

## Wire (lead)
1. Join **CALLS** (`tools/web_public/jarvis/calls/steps.json`). Without it a Discord call only opens the chat.
2. `core/` changed: `python3 tools/pocket_build.py`. Publish `jarvis/mac/allow.html` and `jarvis/mac/door.js` with the site.
3. `renaissance/os/os.js`, in `call`, after `const a = await r.json();` (an open page survives a helper restart):
   `if (r.status === 403 && /Reload it/.test(a.say || '') && !sessionStorage.getItem('os.again')) { sessionStorage.setItem('os.again', '1'); location.reload(); } else if (r.ok) sessionStorage.removeItem('os.again');`
4. Other teams: `window.JMAC.run('mac_discord', { do: 'call', who })`, and `mac_do`, `mac_open_app`, `mac_slow`, `mac_windows` in `JHANDS`.
5. `core/context.py`, in `reply`, before `if NO.match(t)` (tried in the joined copy; else "hang up" answers an open question like "For which town?"):
   `if re.fullmatch(r"hang ?up(?: .{0,30})?|end (?:the|this) call", t, re.I): return None`
6. `core/brain.py`: `OLYMPUS_TEST=1` does not stop `claude()`, so a test without its own stub asks the real one (it happened here with a few invented sentences, nothing of his). A line there would end that for every team.
7. STATE.md, under what is waiting: `Mac helper: new hands are on branch day-0101p-machands (report docs/os/brief/day-0101p/machands.md). Not tried on his Mac. After landing he pastes the install line once.`

**Files.** New: `core/tools_{machands,macallow,macrenew,macdoor}.py`, `core/mac/{allow,renew,door}.py`, `core/mac/NEEDS.txt`, `jarvis/mac/{allow.html,door.js}`, `tests/test_p0101_machands_*`. Changed: `core/mac/{hands,fetch}.py`, `core/tools_{desk,macvoice}.py`, `jarvis/extra/mac.js`.

## Tests
- Mine: jobs 59, permission page 17, update 37, browser door 37 + 14, page 10, all green. Two rounds by a second pair of eyes: 20 faults found, 19 fixed, one stands under Wire 5; no way through the door found.
- Joined with everybody (`day-0101p-all` of 1:57 PM) after my last change: the Mac, PC, CALLS, BRAIN and APPHANDS suites green, and the real phone page to a pretend Mac end to end, 16 of 16, 3 to 8 s a step (the first 18 s while the engine wakes). Of 37,940 test sentences 16 go to another job on the Mac (meant so, or test titles), 0 on the phone.
- Red before me too (checked on the base commit), 10 tests in `tests/catalog`: `test_attack` (the trade is refused, only the wording differs), `test_change`, `test_context`, `test_daily`, `test_flagship2` (2), `test_manner`, `test_talk` (two more there after 2 PM ET, on the base too: its pretend dentist falls on tomorrow), `test_tired`, `test_trade`.

## Only his Mac can show, and weak spots
- Whether macOS 27 lets the helper press keys: it runs as `python3.13`, not as an app, and newer versions may want an app there.
- Whether Discord rings on the key; the questions macOS asks for Contacts, Notes and Calendar; Chrome's question for the direct way.
- Weak spot: the direct way keeps its key in the browser's storage for the site, like the phone's does: a harmful script on that site could use both.
- Next: key presses from the built Olympus Helper app instead of Python, then one real evening with him on the Mac.
