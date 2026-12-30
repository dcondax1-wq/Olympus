# FRIDAY: one record for every bot, and what it found

FRIDAY answers three questions: what happened, where did it go wrong, did the repair help. It reads records and runs simulations. It cannot trade, arm, size, pause or change a live rule: there is no tool for that.

## Run it
| What | How |
|---|---|
| Say it | "check trading", "show open incidents", "trades on Zlarior 50K", "replay 2026-12-22 with the feed", "did the repair help" |
| Screen | Olympus on this computer, FRIDAY, tab Trading (`renaissance/os/friday.js`) |
| Every test | `python -X utf8 tests/test_core_friday.py` (10 seconds) |
| The incident, without and with the repair | `python -X utf8 friday/patches/test_book_own_fills.py` fails on today's engine by design; the test file above applies the patch to a copy and it passes |

Records and checks need plain Python. Replays also need `pandas` and `data/NQ_*.csv`.

## The incident (real records)
**Tue Dec 22, 04:10 ET, ATLAS MACD, long 1 micro on the Zlarior 50K.** The bot booked **-$85.90**. The account lost **$112.38**.

| Step | What the record says | Verdict |
|---|---|---|
| Data | The prices the bot saw are not on record. Our own bars for that time are whole | not on record |
| Decision | Long, strategy entry 27,913.50, stop 27,871.75 | right |
| Risk | Which checks ran is not on record | not on record |
| Execution | The 50K filled at 27,927.00. The 25K #2 filled the same signal at 27,912.75 | open: why 14 points apart |
| **Accounting** | **The bot copied the strategy's own result (-$85.90) instead of the account's fills (-$112.40)** | **first wrong step** |

* **Proof.** The real ATLAS rules, run again on our bars, make exactly -$85.90 for one micro. The account's own entry, its stop and $1.90 of fees make -$112.40, 2 cents from what the balance moved. One limit: the balance readings are from Dec 21 and Dec 28, and this is the only trade on record between them.
* **Cause.** `engine/account_b.py` (`manage`), `engine/live.py` (`_second_manage`, `_routed_pnl`) and `engine/multi_account.py` write the strategy's dollars times the size. The fills are already in memory at that moment.
* **Harm.** The day's result, the soft daily loss limit and the next size use the wrong number until NinjaTrader's cash is read again at 18:00 ET. The Trading page and the track record keep it.
* **Healthy case.** The same signal on the 25K #2: booked -$85.90, account -$84.08, own fills -$83.90. The repair makes it closer, not worse.
* **How often.** 12 trades on record look more than $5 off. Apart from this one those are estimates, because the public file has no exit fills.

**Repair:** `friday/patches/book_own_fills.patch` books the account's own entry and exit fill when both are known, else the strategy's number, marked `pnl_basis: model`. Not applied. `book_own_fills.bot-ready.patch` is the same repair for the waiting branch `night-1228-bot-ready`.

| Change tried on the same 53 cases | Dec 22, 50K | Other 52 cases | Verdict |
|---|---|---|---|
| As today | $26.48 off | fine | |
| Own fills | $0.02 off | none worse | accepted |
| One more tick of cost | $25.98 off | one worse | rejected |

51 of the 53 cases are Kalshi paper bets, which the change must not touch. Only two are futures: the proof is exact, but thin. So the untidy cases were added as samples.

### What is booked when fills are untidy (samples)
The real booking code of three lanes (LiveBot's ATLAS lane, AccountB, extra accounts) on the real order code and its stand-in broker, 2 micros. All three lanes book the same. Zlarior's own trades use the same function. `friday/patches/test_booking_cases.py`

| Case | Booked | Broker paid | Mark |
|---|---|---|---|
| 1. Entry fills in two parts | -$228.80 | -$228.80 | fills |
| 1b. The second part never fills | -$112.40 for 1 micro | -$112.40 | fills |
| 2. Stop fills in two parts | -$232.28 | -$232.30 | fills |
| 2b. One at the target, one at the stop | +$526.68 | +$526.70 | fills |
| 3. Closed by hand | -$111.80, the market when seen | -$91.80 | mark (estimate) |
| **4. Exit booked before the bot has read the stop's fill** | **-$171.80, the strategy's number** | **-$224.80** | **model** |
| **4b. The bot closes at the market itself** | **-$171.80, the strategy's number** | **-$191.80** | **model** |
| 5. Restart before the fill, during it, or before the booking | -$224.80 | -$224.80 | fills |

* **The long engine test** (`tests.test_combo_50k`, real bars, stand-in broker) asked for the study's dollars on every trade. All 5 trades booked at fills match that broker to the cent, so the patch makes the test check those rows against the broker's own reports. That changes what the test accepts: read it when landing.
* **Case 4 is never corrected.** The order code retires the trade without an exit price, so the row stays "model". It is no worse than today. The order code reads fills once per round before the lanes book, so 4 needs a fill in the seconds between. 4b is every exit the bot makes itself (time, cut): there the patch does not help.
* The account's balance is still read from NinjaTrader at 18:00 ET. Only the trade's row stays wrong.
* Case 3 is today's hand-close code, unchanged. On a real account it reads NinjaTrader's own dollars first; the simulated account has none.
* Case 5: the order code restores itself from its own file. The lane's open trade was handed back by the test, so the lane's own restore is not proven here.

## System map
The full map is `friday/map.json`, on the screen under each bot.

| Name | What it really is | Its record | Where it can go wrong |
|---|---|---|---|
| Zlarior | LIT on the Builder 50K and 25K #2. Both also take ATLAS signals | PC ledger, daily upload, `trades.json` | the booking fault; two strategies on one account |
| ATLAS | EMA, MACD and S/R on the sim-funded 25K, own lane `engine/account_b.py` | same | the booking fault; test and funded account share one key |
| Rapids | Two Rapid 25K accounts running LIT and ATLAS lanes. Not a strategy | same | last trade on record Dec 9 |
| Paper scalper | Paper only, kept off public pages | on the PC only | cannot be checked from here |
| Kalshi clock desk | Paper bets on short price events | `research/kalshi_cloud/ledger.json` | a missed run leaves a bet open |
| Kalshi lab | Forecasts and paper bets | `kalshilab/ledger`, a chained ledger | 18 finished forecasts, far too few |
| Old Kalshi bot | Real money until early November, on a cloud server | none here | whether it is off is only visible there |

The way of a trade: price bars -> strategy -> guards and size -> `engine/ninjatrader.py` -> broker -> PC ledger -> daily upload -> `tools/live_trades.py` -> `trades.json` -> the pages.

## Repair backlog, most important first
| # | What | State | Who |
|---|---|---|---|
| 1 | **7-day clocks.** No broker record of the Dec 28 hand trades reached us. If one did not go through, that account's seven days are over | unknown | the owner looks at each account's last trade day |
| 2 | **PC silent since Mon Dec 28, 03:56 ET.** On Dec 22 it also stopped, at 03:57 | unknown cause | PC on, then read its logs 03:55 to 04:15 ET of both days |
| 3 | **Booking fault** | patch and tests ready. The long engine test fails twice in its September part with and without the patch (row 7); `test_second_account_b` was never finished with it | lead, on the PC, after hours and flat |
| 4 | **Real trades missing from our record:** balances moved up to $1,648 more than the recorded trades (50K), also 25K #2, ATLAS funded and Rapid #2 | needs data | `python tools/data_pull.py --latest` once the PC is back, then "check trading" |
| 5 | **Trading page file** added the test account's $1,623 to funded ATLAS | **repaired** in 274d46a9: -$89.01 over 9 trades | done |
| 6 | **Exits the bot makes itself book the strategy's number** (case 4b), and a late stop fill is never corrected (case 4) | open, not in the patch | later: keep the exit fill when the order code closes, then correct the row |
| 7 | **Zlarior's clock exit books $0** (`engine/live.py`, SAFETY FLATTEN sends no dollars; the strategy's later exit does not fill them in). Found by simulation and in the code: the holiday of Sep 7 books $0, not +$172.80. Two later ATLAS trades then come out at 3 micros, not 2; that this follows from the $0 is likely, not proven. `tests.test_combo_50k` fails on this today without our patch; it was 40 of 40 on Nov 27 | open, no patch yet | lead decides |
| 8 | Why the 50K paid 14 points more | open | the PC's order log of Dec 22, 04:10 ET |
| 9 | 24 signals not traded, no reason on file | open | PC day folders |
| 10 | Price files end Wed Dec 23 | follows 2 | |
| 11 | Live quote route of the phone chart | not verified | only the PC can switch it on or show it |

## What the numbers rest on
* **Real records:** trades, balances, held-back signals, Kalshi ledgers, price bars, the incident, the two experiments on it.
* **Samples and simulation:** feed failure, lost link, restart, duplicate and partial fills, shared account, position unknown, the first-hour strategy. The strategies LIT and ATLAS in there are the real rules on real bars, the accounts and faults are made up.
* **Not verified:** anything on the PC now; the paper scalper; the old Kalshi bot; the PC day-folder reader (no folder was here to read); the patches on the real PC; a second opinion by GPT, which was not asked for.

## How it is built
`friday/journal.py` holds one event format for all bots. Late, repeated and corrected events are kept and counted; a correction stands beside the first version. sim, paper and live never mix. `book.py` turns events into positions and results, `checks.py` runs the checks by layer, `replay.py` runs strategies on bars with faults, `learn.py` keeps incidents and experiments.

* **Entries after a lost link or restart** are held back in simulation until the broker says what is held. The live engine has its own guard for this; FRIDAY does not touch it.
* **An experiment is accepted** only if the broken case comes within $1 of the broker and no healthy case gets worse. It runs again at every check, so new records can overturn it. Accepting changes nothing live.
* **The Kalshi forecast** is learned on finished events and judged on later ones; those that overlap are left out. It gives no verdict before 100 results.
* **A closed incident opens again** when the same fault shows up in a new record.

### Add a strategy
One file in `friday/strategies/` with `NAME, BOT, VENUE, INSTRUMENT, READS` and `decide(feed)`. Nothing else changes. `first_hour.py` is the example.

### Add a market
One class in `friday/venues.py` with what differs: identity, dollars per point, fee, allowed prices, hours, settlement. `Shares` is the example. A record reader for it goes into `sources.py`: a function that yields events.
