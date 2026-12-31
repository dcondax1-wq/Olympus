# LOOK, wave one, 12-31

Branch `night-1231-look`, from `night-1231-join`. Pictures: `look/suit-up.webp`, `look/calm-view.webp` (invented words only).

## What he can now do
| Say or do | What happens |
|---|---|
| "Suit up" | Dark, then the reactor builds itself from 140 plates in 3.3 seconds, and the real one stands exactly there. It also runs by itself once when a live call begins (and at the first spoken question of a visit). A tap, Escape or his first word hurries it. "Stop suiting up" / "suit up when we talk" |
| Two fingers opening on a hologram | It comes apart as far as his fingers are open: all accounts, one account with its real trades, one trade with its prices. Closing them puts it back |
| One hand | Tap a part, tap it again: he is inside. Or the two small buttons. Or "take it apart", "take ATLAS apart", "go back" |
| "War room" | A wide screen or an iPad on its side: six parts as holograms round the core. A tap brings one forward. "Leave the war room" |
| "Calm view" | iPad on a stand, or a phone on its side: the reactor, the hour, the next thing on his list. No money on it. The screen stays on, dark and still 11 PM to 6 AM. A tap leaves it |
| Nothing | The light behind the core gets deeper and its sky faster with money made today, slower at night and on a loss, warmer with an open warning. The object itself is not touched |
| "Silent" / "sounds on" | His own small sounds off and on. They never play while the microphone is open |

## Wire (files that are not LOOK's)
- `sw.js`, the list the JARVIS page keeps for no signal: add `renaissance/jarvis-suit.js?v=1`, `renaissance/jarvis-scenes.js?v=1`, `jarvis/visuals-apart.js?v=1`, `jarvis/voice-sounds.js`, `jarvis/say.js` (the last two are imported with no tag).
- Raise the `?v=` tag of: `jarvis-reactor.js`, `jarvis-reactor.css`, `jarvis-home.js` (all in `more.html`), `jarvis-holo.js` (in `jarvis-reactor.js` AND `jarvis-scenes.js`), `jarvis-holo-kinds.js` (in `jarvis-holo.js`), `jarvis-edge.js`, `jarvis-picture.js`. None was raised here.
- MONEY: when today's result changes, `dispatchEvent(new CustomEvent('jarvis:money', { detail: { usd: 120 } }))`; `usd: null` = back to the trade log of this phone.
- VOICE and BRAIN: in a live talk the page acts on `jarvis:words { who: 'you', done: true }` for suit up, war room, calm view and the sounds. The model should answer those with a word or two and call no tool. "Take it apart" works typed and in the ordinary talk; for the live talk the tool that shows a picture can call `window.JHOLO.hear('take it apart')`.
- Any picture can bring its own insides: `data.into = [visual or null, one per part]`.

## Files
New: `renaissance/jarvis-suit.js`, `renaissance/jarvis-scenes.js`, `jarvis/visuals-apart.js`, `tests/test_jarvis_look.cjs`. Changed: `more.html` (two buttons), `jarvis-{holo,holo-kinds,edge,reactor,home,picture}.js`, `jarvis-reactor.css`, `jarvis/voice-sounds.js`, `tests/test_jarvis_reactor.cjs`.

## Tests
- New `test_jarvis_look.cjs` 61/61. `reactor` 42/42 (it stopped halfway before me: it tapped a part that is folded since 12-30; it now unfolds first). `page` 47/47, `holo` 45/45, `picture` 50/50, `figure` 24/24, `parts` 42/42, `tiles`, `test_screen`, `theme_switch`, `no_gold --static` 9/9, `no_greek`, `w26_j_voice` 83/83, `smoke` 11/11.
- Red before me and still red, the same lines: `visuals` 398/401, `brief` 23/24, `jarvis_home.py`.
- **New red, LIVE's test:** `test_live_page.cjs`, "line open in (ms)", 41 of 42. The call is not slower: timed inside the page it opens 0.2 s after the tap (1.0 s before). The test waits to see the word `listening`, which now passes in under 5 ms, so it sits out its 8 seconds. In line 22 replace `await p.is('listening') || (await p.state()) !== 'off'` with `await till(async () => !/^(off|opening)$/.test(await p.state()))`: 42 of 42 on both versions.
- Flickers when this machine is busy: `holo` "a notice: one line at the edge" was red three times beside other suites, green every time alone and in two equal runs against the old version.

## Only a real phone can show
- Real frames a second. This machine has no graphics chip: the suit-up drawing itself takes 3 to 4 ms a picture and ran at 60 a second, everything with the 3D core runs at about 10 here. Not proven on his iPhone.
- Two fingers on real glass (tested with simulated touches), the sounds by ear, whether a sound at the start of a call reaches the microphone, and the iPad staying awake (tested with a pretend lock).

## What did not work, or is thin
- With three pages at once on this machine the 3D core was sometimes one second late after the scene. Alone it was there every time. The scene now waits for the core to load first; if it is not there in 2.5 seconds the automatic scene is skipped.
- A payout path opens only when one funded account is there. Leads, news and gamma have nothing inside yet: they need `data.into`.
- The core's own rings do not change speed with money: that lives in `core-visual.js`, not LOOK's file. The sky, the floor and the light do.

## Second round, after the join
- The ring over the core says what he is in the calm view and after the suit-up (CORE ONLINE and STANDBY, or VOICE IN and LISTENING), never "waking up".
- The calm view's line is the next thing still ahead. Only when nothing is ahead it says "late: ...". Found with it: the line had never shown a planner task at all (it asked for one item, and that list then leaves the tasks out). Fixed; the check now runs through the real planner.
- Left alone: `test_jarvis_reactor.cjs` "a tap on a part brings it" is red now and then, on the joined version too. It taps 0.9 s after unfolding, sometimes while the parts still move.
