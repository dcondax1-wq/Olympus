# Trading team, night of 12-28 (shared brief; your own lane is in the file named after it)

Owner, 12-28 ~22:10 ET: "the lit we have is too refined ... I really want us to just work on trading, whether it's Calci, NQ, I don't care. But we tune our strategies too much. We only trade like twice a week, if that ... figure out what we're doing wrong ... I don't know if you're back testing wrong or just don't understand the NQ market, but take time to learn how to trade, learn strategies that are proven to work consistently, not tuned to a certain time period and certain circumstances. Learn discretion, the basic stuff. I don't want to wake up to another message that says 0 work ... Have a report at 6 a.m."

## Start here
Read CLAUDE.md (hard rules), .claude/skills/strategy-test/SKILL.md, docs/TESTED_AND_REJECTED.md, research/writeups/why-tests-lose-2026-12-27.md and research/noise27/RESULT.md, then every folder under research/foundry and research/ that touches your subject. A lot has been tested. Build on it: reuse its trades and say what was already known. Do not spend the night re-running a finished test under a new name.

Where we stand: the best-supported day trade here is the published noise-area rule on NQ (research/noise27): about 5.5 trades a week, +$17,264 on 1 MNQ since Oct 2021 at real fills, PF 1.27, about 2 of 3 trades lose, worst drop $2,355 (an outside log about $4,465), loses on ES. LIT and ATLAS together gave 5 to 7 signals a week in the backtest; LIT alone about 3.

## Data
NQ 5m / 15m / 1h / 1d run Oct 2021 - Dec 23 2026. ES only Apr 2025 on. data/NQ_1m.csv only from Dec 2025; look in data/ltf (NQJ_1m) for more and read data/SEAMS.md before joining anything. Epoch seconds UTC. Futures data only, never Yahoo, never CFD. A published paper's own numbers may be quoted as outside evidence with its link, never mixed into our results.

## How to test
- Textbook or published settings, fixed in writing (PREREG.md, committed) before the first run. If you vary a setting, show the whole neighbourhood and never pick its best cell.
- Costs like research/noise27: $1.90 a micro round trip, entries 4 ticks worse, stops 2 ticks worse. Show the result at worst fills (8 / 4) too. No fill at a price the next bar could not give.
- Show 2021-25, each year, 2026 Jan-Jun and 2026 Jul-Dec. 2026 has been looked at many times in this repo, so it is a check, not fresh proof.
- For anything that looks good: random entries on the same days with the same stop and exits, the result without the 10 best trades, and one bar late.
- Count every version you tried and print the count next to the best one.
- Report: trades a week, win %, PF, net $ on 1 MNQ, $ a month, worst drop, losing months, and the Builder 50K eval at 1 MNQ (docs/ACCOUNT_RULES.md): pass %, median days, next to the same trades with their average removed.

## What to report
The owner is tired of "0 work". The cure is better questions and simpler rules, not kinder grading. Lead with the best things found and what each is worth in $ a month. If the best is weak, say so in one line with its real numbers, then what it would take. Never call a losing or untested rule a winner: his real accounts would pay for it.

## Hard limits
Research on paper. No orders, no arming, no change to live_model*.json, sizing, engine/live*.py, server.py, engine/ninjatrader.py, trading_off.json, sw.js, tools/build_web_dashboard.py, jarvis/apps.js or the olympus.js APPS table. Never push to pc. The repo is public: no keys, account ids or personal details. No paid services. No pull request. At most 3 local helpers at once, about 3 GB of disk.

## Deliver by 03:30 ET (Tue 12-29); earlier is welcome
Branch `night-1228-<lane>` from pc. Folder `research/night1228/<lane>/`: PREREG.md, the code (one command reruns it), results.json, trades of the top picks as CSV (time in, time out, side, prices, $), REPORT.md in plain words with exact rules for the top picks. Commit and push as you go. Then one message to session_id "@parent": `LANE <lane> DONE <commit>`, up to three picks on one line each (rule, trades a week, PF, $ a month 2021-25 and 2026, worst drop, pass %, versions tried), the biggest lesson, and anything you could not check. If you are stuck at 03:30, push and send what you have.
