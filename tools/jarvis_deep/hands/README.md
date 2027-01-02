# The hands of the Claude-app JARVIS (APPHANDS, 2027-01-01)

Installed from the Claude desktop app, the page may use his Mac or PC (`desktop` capability). Everywhere else there is only the install button.

## For the page (APPFACE) and the mind (APPBRAIN)
```js
import { createHands } from './hands/index.js';
const hands = await createHands(env);          // env as in ../SEAM.md; null = no desktop capability here
hands.state      // 'installed' (this is the app) | 'can-install' | 'can-open' (the app is on this computer, this is not it) | 'none'
hands.button     // the words of the button, '' = no button.   hands.install() straight from his click (also opens it)
hands.note       // one line when something is missing, or ''.   hands.allowed: may I use the computer?   hands.allow() from his click on "On this computer"
hands.keys       // 'Option + Shift + Space': show it once
hands.onSummon(({ text }) => ...)    // the keys or the menu bar: he comes up, stop talking, listen. text set = ask that at once
// FIRST, before Claude: his exact words for this computer ("open Spotify", "play Drake", "call ..."). null = not mine
const r = await hands.hear(text, { before, signal, onStep })    // { ok, text, say, links, follow, private, images, then }. images + then: ask the mind `then` with those pictures ("look at my screen")
await hands.settle(r)                // after JHANDS.run from the model: a question of a job goes through env.ui.confirm; gives the final reply
hands.missing(text)                  // in a browser: one line when he asks for something only the computer can do, else ''
hands.help()                         // [[what he says, what happens]]
```
The jobs are in `window.JHANDS` too (`computer_open`, `computer_music`, ..., and CALLS' `call_person`, `message_person`), so the model can use them; `said` must be HIS sentence.
Yes / no: `env.ui.confirm({ title, text, yes, no })`. Without it a job that has a question returns `pending` and does nothing.
Page marks: `<html data-app="mac|win" data-float="0|1">` in the installed app (floating = 430 x 660 without a frame; `shell.js` puts its own small handle and way back there).
The October SYSTEM CORE panel gets the computer's real numbers (`stats.js`) every 15 s, only while the page is seen: `hands.core` = `[{ k: 'cpu', v: 14 }, ...]` or null, and `window.JSTATS`.

## What the page needs to hold
- it is the computer's own page: `python tools/jarvis_deep.py OUT2 --computer` (APPBRAIN) declares `desktop`, writes the permission list and leaves web search out, because the platform allows only one of the two
- the trade check: `jarvis/safety.js` (`orderAsk` for his sentence, `orderIn` for what would be opened or typed). Without it `guard.js` has only its own short list
- the calls: `jarvis/calls/` (CALLS) and `jarvis/hands.js` (BRAIN) beside the page's tree, as `face/build.py` puts them. Without them it builds and runs, without calls
- everything a model, a mail or a page wrote is set as text, never as markup: this page may run programs.

## Files
`guard.js` what stays shut, and the cleaners. `run.js` the only door to programs (eight fixed Mac programs, two on the PC, argument lists, no shell).
`mac.js` / `win.js` the fixed scripts. `steps.js` the few keys he may press and where. `jobs.js` the jobs and his exact words. `more.js` (2027-01-02) windows, close, hide, settings pages, newest file, a file by its name, his downloads by day. `index.js` keeps the last order for "try again" and "no, the other one".
Shared with the site: `jarvis/apps60/routine.js` (several orders in one sentence, his routines) and `jarvis/apps60/sites.js` (300 pages and 40 searches by name); `face/build.py` takes them along by itself. `calls.js` CALLS' people book and sentences on this computer. `near.js` app names with a slip. `stats.js` the numbers.
`when.js` times in his words. `later.js` timers. `shell.js` icon, window, menu bar, keys, floating. Discord's script comes from CALLS (`jarvis/calls/steps.json`).

## Facts of the platform that shape it
- A global key needs two modifiers: Option+Space and Alt+J are refused. Mac: Option+Shift+Space. PC: Alt+Shift+J.
- "Allow" counts for one published version: after every publish of this page he is asked again, once.
- On the Mac, keys into another app need Accessibility, music and notes ask once for Automation, a picture of the screen needs Screen Recording.
- The page cannot read the clipboard and does not try: he pastes.

Tests: `node tests/test_n0102_hands_app.mjs`, `node tests/test_p0101_apphands_{mac,win,guard}.mjs`, `node tests/test_p0101_apphands_page.cjs`.
