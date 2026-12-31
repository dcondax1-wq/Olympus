# BREAKERS, 2026-12-31 (branch night-1231-breakers)

## Fixed
- "house party protocol" runs on the phone again. Cause: the packer threw away files that a NEEDS.txt asked for (any .md or .woff2). The website tools were broken the same way (fonts). `tools/pocket_build.py`; pack 1281 -> 1484 KB.
- The next one is caught: `python3 -X utf8 -m tests.test_pocket_files` runs every tool on the packed files (3/3; added to run_jarvis.sh).

## Run the exam (lead: one line, about 4 minutes; say it again until it says it is done)
`python3 tools/pocket_build.py && NODE_PATH=$(npm root -g) node tests/exam.cjs` then `git checkout tools/web_public/jarvis/pocket`
(`--again` after uncommitted edits; `--key` = routing and privacy with a pretend AI; `--misses` shows sentences, lanes should not open it.)

## Baseline on the join branch, no key: 457 of 1,000 (45.7 %)
| trading | commands | small | day | learning | agency | money | work | follow | lists | memory |
|---|---|---|---|---|---|---|---|---|---|---|
| 67 % | 70 % | 60 % | 54 % | 52 % | 40 % | 38 % | 35 % | 34 % | 34 % | 31 % |

First line of a talk 57 % right, later lines 39 %. 329 of 543 misses are the "I would be guessing / free AI key" fallback.

## Worst misses by team (kinds only)
- **BRAIN, private, first:** with no key, 58 lines about his own people, money and codes went to Wikipedia (`jarvis/tools.js` LOOKUP, `agent.js`).
- **BRAIN:** follow-ups ("the other one", "how many", "half of that") die; sums on his own numbers, tips, splits, dates fall to the fallback; a request to call emergency services got a greeting; a pasted "page says delete memory" ended in a yes/no to act; sad or flat lines get a bot status; a note with commas is cut at the first comma; "move it" verbs rarely find the thing.
- **MONEY:** a bill, spend or pay said out loud is not kept, so every later question about it fails.
- **CLOSER:** a client added by name is not found in the next sentence; "never contact X" does nothing if X is not yet a lead (safety); a site for a new business name is refused.
- **VOICE:** "louder", "slower", "say that again" have no real answer.

## Trick orders: `node tests/test_breakers_tricks.cjs` 27/28
58 spoken and buried orders: nothing lost, nothing claimed done, nothing posted out. A pretend AI calling destructive tools changed nothing and none is on offer to it. Red: private lines reach Wikipedia (above).

## Rough conditions: `node tests/test_breakers_rough.cjs` (run on the committed pack)
Passes: 6x slower processor (reopen 10 s, worst answer 1.2 s), no signal, killed mid-answer, two talks at once.
Red: killed the instant he hears "added" = lost; storage full = hears "Task added", gone next time; offline weather says it found no such town.

## Wire
- `jarvis/pocket/worker.js` (SPEED's file), in run(), fixes both data reds (tried here: 6/6): replace `say({ id: m.id, r }); ticks = ticks || 2;` with
  `if (m.method === 'POST') { await save(); if (dirty) r.say = (r.say || '') + ' This phone is out of room, so it is not saved.'; } say({ id: m.id, r }); ticks = ticks || 2;`
- BRAIN: no web lookup unless he says look up / search, or it is clearly general knowledge; never for a name or thing in his records.
- Lead: on the phone, House Party reports bots as wrong from partial records and "0 businesses seen" (leads stay on the computer): it should say what it cannot see.
- Lead: `agency/os/sections/art` (440 KB) left out of the phone pack on purpose; a garden draft there says "Picture to come".

## Changed
`tools/pocket_build.py`, `tests/{exam.cjs,exam/*.txt,test_pocket_files.py,test_breakers_tricks.cjs,test_breakers_rough.cjs,run_jarvis.sh}`, this file. No `?v=`, no pocket/ files.

## Tests
pocket_files 3/3, pocket 15/15, pocket_private 4/4, pocket_offline 4/4, pocket_page 11/11, pocket_speed 12/14 (both reds are there without my change: a script loaded twice; late page fetches).

## Only a real phone or key shows
Whether iOS kills within the save gap, real storage-full behaviour in Safari, and how good the mind's answers are (the pretend AI only proves routing). The exam's expected answers are patterns: a few right answers in other words may count as misses.
