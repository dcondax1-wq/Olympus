# MEMORY, night of 01-01: he knows you, and loses nothing

## What you can do now (say exactly this)
| Say | He does |
|---|---|
| "met a roof guy today named Dale, he said call him back tuesday" | keeps who Dale is and the call, with the day |
| "what did i say about the roof guy" / "whats the roofers name" | finds it, in any wording |
| "i owe priya lunch" | keeps it and asks "By when?"; "friday" is enough |
| "what do i owe people" / "who owes me money" | the open promises, with their days |
| "the promise to priya is for friday" | gives an open promise a day |
| "gave priya her lunch" / "called tobin" / "sam paid me back" | that promise is kept; "undo" opens it again |
| "what should i get dale for his birthday" | what he likes, and how many days are left |
| "why did i decide on 400" | your own reason, with the day |
| "forget everything about dale" / "forget that" | gone from his memory, the engine and the kept talks |
| "stop telling me about the first client" | that notice is off |
He brings up ONE thing when you open him, new tonight: a promise without a day; three days without a step toward the first client (that he can see); a bill you told him by voice before your payday.

## Nothing gets lost (each was a real loss before)
- Two open pages wiped each other's records: 4 of 8 lost, now 0 (`pocket/worker.js`: one lock, fresh read before each write).
- Killed the instant he says "Noted": 5 of 5 lost, now 0 (`memkeep.js`: a second copy in this device's own database, the answer waits for it).
- Storage full: old talks make room first; if that is not enough he says it is not saved. A damaged store is put aside.
- A forgotten talk came back with the next answer (`jarvis-log.js`): fixed.
- My memory: the button "Forget everything" did nothing at all, on the base too (`renaissance/memory.js`): fixed.
- "add X as a client" refuses a name on the never-contact list (`core/tools_daily.py`, asked by PAPER).

## Wire (not my files)
1. `renaissance/os/jarvis-plus.js`, right after `  const asked = async (t, op) => {`. Without it the reader rewrites his words first ("i borrowed 2 ladders from sven" became "You owe Sven 2 dollars"):
```js
    const kn = (await teams, window.JKNOWS) && !(op && ((op.images && op.images.length) || op.exact)) && !(J.refuses && J.refuses(t)) ? await window.JKNOWS.first(t, op).catch(() => null) : null; if (kn) { rest = null; const r = await heardBy(t, { src: 'ear', ...kn }); reader.then((S) => S && S.note(t, r)); return r; }          // what he tells about people, and what he told (jarvis/knows.js): before anybody rewrites his words
```
2. `python3 tools/pocket_build.py`: the tool `notice_facts` and the worker live in the pack. Until then bills told by voice and the client notice stay quiet.
3. Service worker list, new: `jarvis/knows.js?v=1`, `jarvis/memkeep.js?v=1`. Changed, bump: `jarvis/{memstore,recall,notice,notice-day}.js`, `jarvis/extra/memory.js`, `jarvis/pocket/worker.js`, `renaissance/jarvis-{log,notice}.js`, `renaissance/memory.js`.

## Changed
New: `jarvis/knows.js`, `jarvis/memkeep.js`, 3 tests. Changed: the files in Wire 3, `core/tools_memory.py` (notice_facts), `core/tools_daily.py` (client_add).

## Tests
Mine: `test_n0101_memory_knows.mjs` 174/174, `_page.cjs` 8/8 (with Wire 1 and 2), `_tabs.cjs` 4/4.
The whole `run_jarvis.sh` with Wire 1 and 2: no red of mine is left. Two it found were mine and are fixed: the hidden bot named in `knows.js`, and told bills read too late at opening. After those last fixes I reran the suites they touch, not the whole list.
Red, and the same on the base: bank 370, brief 23/24, human 328/334, book 145/146, j-brain 1, talk 348/351 (base 347), live_page (line open time).
On the known list: visuals, connect, know, j-agent, j-coach, pocket_speed 13/14. `test_pocket_offline` failed once under load, 4/4 alone. `test_sw_pages.py` did not run (no Playwright for Python here).

## Only a real phone can show
That iOS keeps the second copy when it kills the page (tested by killing Chromium), and how the notice sounds aloud.

## What did not work, or is open
- The very first line told within about five seconds of the first opening ever, then killed, can still be lost.
- "forget everything about X" asks nothing first; "undo" brings it back for ten minutes, on this page only.
- "No step toward a client" means none that this device saw. An email sent elsewhere counts once he is told: "I sent 1 email today".
- He keeps English only, and a sentence he half understands is not kept: it goes to the others.
