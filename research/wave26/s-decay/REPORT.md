# How would we know ATLAS has stopped working, before it costs an account? (12-26)

**Today: GREEN.** ATLAS's rules still trade like 2026 (alarm 1.31 of 3.04, to Dec 22). It takes 8 more trades in a row without a real winner to ring.
**What to do when it rings: stop buying evals and stop replacing lost accounts. Do NOT pause ATLAS on the accounts you have.**
Check it any time: `python -X utf8 tools/strategy_pulse.py` (read only; it re-runs the rules on the newest bars by itself).

Everything below is simulated on ATLAS's tested trades 2021-10 to 2026-12-22 (1,177 trades, fees and $2 slippage a contract in). Rules written first: `PREREG.md` (commit d07f4438).

## 1. The best alarm is the simplest question: how often does it win?
In 2026 ATLAS had a real winner (over 0.3R) in 35 of 100 trades. In 2021-25: 19 of 100, and it made about nothing (+0.02R a trade against +0.77R).
Eight alarms, all set to the same false-alarm rate (10 good half-years in 100, set on Jan-Jun 2026):

| Alarm | Caught within 63 trading days (edge dies / turns bad) | Middle delay, trading days | False alarms, Jan-Jun / Jul-Dec 2026 |
|---|---|---|---|
| **Win share (CUSUM)** | **91 / 97 in 100** | **26** | 11 / 20 |
| Chance-it-is-dead (Bayes) | 88 / 97 | 34 | 11 / 13 |
| Average result (CUSUM) | 86 / 96 | 33 | 10 / 13 |
| Last 40 trades | 84 / 96 | 36 | 10 / 14 |
| Last 20 trades | 76 / 91 | 34 | 11 / 12 |
| Drop from the best (over 10.2R) | 76 / 91 | 34 | 11 / 10 |
| Losing streak (11 in a row) | 68 / 82 | 39 | 8 / 11 |
| Reached +1R first | 38 / 52 | 81 | 9 / 2 |

- **Real order, not shuffled:** started on Jan 1 of 2022, 2023, 2024 and 2025 it rings after 51, 50, 49 and 41 trading days. Started on Jan 1, 2026 it never rings.
- A streak of 8 losers, the worst of 2026, is normal. Ten in a row still is not proof.
- One member alone (S/R, MACD or EMA) can not be judged: only 31 to 40 in 100 dead members are caught in 63 days. Judge ATLAS as a whole.

## 2. What it is worth in $ (five accounts from 12-23, the bot's own size functions, his real prices)
Money to him minus eval fees over a half-year (126 trading days), 2,400 runs each on fresh random weeks (`fresh.json`; the first 1,000 runs in `money.json` say the same). "Do nothing" keeps replacing lost accounts.

| Market | Do nothing | Alarm, then stop buying | Alarm, then pause ATLAS |
|---|---|---|---|
| ATLAS already dead | -$451 ($875 of fees) | **+$231** ($117 of fees) | +$64 |
| Dies after 40 days | $2,274 | **$2,608** | $2,129 |
| Turns bad (-0.2R) now | -$1,274 | **-$95** | -$109 |
| Turns bad after 40 days | $942 | **$1,555** | $1,435 |
| Still good, like Jan-Jun 2026 | $17,464 | $17,429 | $16,846 |
| Still good, like Jul-Dec 2026 | $6,157 | $6,150 | $5,962 |
| Half as good | $2,542 | $2,581 | $1,778 |

Why pausing loses: an account you already own can lose nothing more than itself, and it can still pay. New evals are what cost money.
In a dead market "do nothing" loses about 12 accounts in a half-year.

**By the rule written first:** "stop buying" passes over a half-year and FAILS over a full year, because in a half-as-good market never starting again costs about $1,400 against $750 to $2,800 saved.
Pausing, pausing until paper recovers, and trading 1 contract all fail. So an alarm must never be a permanent stop.
"Never replace an account" (no alarm at all) also saves the fees, but costs $1,482 in a half-year like Jan-Jun and $443 in one like Jul-Dec.

## 3. The buy light that is already in the code does most of this. Its restart is what is wrong
`engine/buy_gate.py` (display only, off by default) says stop when LIT's last 40 trades are under 0R OR payouts minus fees are $300 under their best. The owner said yes to both on 12-21.
Two parts still hang on LIT, which is paused while only ATLAS may come back: the first rule, and **the restart, which waits for a LIT paper eval to pass**.
Every rule started from its real reading on Dec 22 (added after the first results; 2,000 runs, money against doing nothing, half-year / year; every rule here restarts on ATLAS's paper trades):

| Market | LIT's last 40 alone | $300 rule alone | Both, as coded | ATLAS's last 40 + $300 | Win-share alarm |
|---|---|---|---|---|---|
| ATLAS dead | +$222 / +$315 | +$421 / +$854 | **+$441 / +$859** | +$576 / +$944 | +$633 / +$947 |
| ATLAS bad | +$448 / +$1,068 | +$933 / +$2,499 | **+$933 / +$2,458** | +$1,117 / +$2,684 | +$1,230 / +$2,792 |
| Good, like Jan-Jun | -$11 / -$8 | -$4 / -$9 | **-$15 / -$17** | -$32 / -$49 | -$107 / -$63 |
| Good, like Jul-Dec | -$3 / -$35 | +$2 / -$35 | **-$2 / -$56** | +$1 / -$147 | -$64 / -$329 |
| Half as good | +$10 / -$125 | +$37 / -$585 | **+$38 / -$574** | +$56 / -$1,179 | -$62 / -$1,611 |

(LIT's column restarts when LIT's last 40 are back at 0R.)
- **Watching ATLAS instead of LIT is not worth a change:** $85 to $226 more when ATLAS is dead or bad, about $605 a year less when it is half as good. My first reading said otherwise because it left out the $300 rule.
- **My win-share alarm does not beat the $300 rule in $ either.** It is the early warning, not a new money rule.
- **The restart matters:** with LIT paused, "wait for a LIT paper eval" can stay on stop while ATLAS works, or go on while ATLAS is dead. The test used here instead: ATLAS's own paper trades prove it again.
  A good ATLAS gets there in 42 (Jan-Jun) to 89 (Jul-Dec) trading days, half of the time; a dead one gets there wrongly in 11 of 100 half-years. `python -X utf8 tools/strategy_pulse.py --since <day of the stop>` shows it.
  The real LIT restart could not be run here (it needs the PC's nightly file), so its $ cost is not measured.

### Yes / no card for the owner
> **The "stop buying evals" light: let it start again when ATLAS's paper trades recover, not LIT's?** You said yes to the light on 12-21. LIT is paused, so its restart now waits for the wrong bot. It only shows a light: it never buys, trades or blocks anything.
> The light itself is worth about $440 in a half-year if ATLAS stops working and costs about $15 to $55 a year in a good market (simulated). What the restart alone is worth is not measured.

## 4. The other way to stop working: worse fills
11 real ATLAS signals since Nov 6 matched to the same signal in the rules: middle difference +0.02R a trade, average -0.15R (one trade closed far from its plan). No leak. 6 pairs show a 0.25R leak, 34 are needed for 0.1R.
The bot took 11 of the 23 signals the rules gave in those weeks; this test does not say why the other 12 were not taken (off, paused, blocked).

## 5. If ATLAS is really only half as good as 2026 (added after lane s-es)
Lane s-es found that ATLAS's 2026 profit falls to about 40% when its 5-minute candles start 1 to 4 minutes later. So "half as good" may be the honest normal, and the fast alarm would call that dead.
The same alarm set for a half-as-good ATLAS (+0.35R a trade, 10 false alarms in 100 half-years):

| True normal | Dead ATLAS caught in 63 / 126 / 252 trading days | Middle delay |
|---|---|---|
| Like 2026 (+0.77R) | 86 / 99 / 100 in 100 | 33 trading days |
| Half of it (+0.35R) | 19 / 61 / 92 | **105 trading days, about 5 months** |
| 40% of it (+0.28R) | 12 / 49 / 85 | 128 trading days |

Telling 0.3R from nothing takes about 304 trades, more than a year of ATLAS. **No alarm fixes that; it is how few trades there are.** The size and the number of evals have to survive five blind months.
So the tool shows two lines. Fast line (91 in 100 within 63 days): stop buying evals, start again when it recovers. Slow line: the edge is most likely gone. Today the slow line is quiet too (0.4 of 2.28).
In real order the slow line would have rung 103 to 208 trading days after Jan 1 of 2022 to 2025, and never in 2026. The average of 2026 itself is +0.77R with a range of +0.48R to +1.07R (90%, shuffled weeks).

**Check of the account test:** on x-team's own random weeks, with no re-buys and no alarm, it gives x-team's money to the dollar in all three markets (`check_accounts.py`: $287, $15,818, $5,564).
Dollar levels move with the random draw: in the first run (`money.json`, `rivals.json`) the Jul-Dec market came out about $800 too high by luck (checked with eight fresh draws). The tables above use fresh draws. Compare the columns, not the levels.

## What this can not tell
- **It can not see "half as good".** At half of 2026's edge it rings in 82 of 100 half-years. A ring means "not like 2026 any more", not "makes nothing".
- False alarms in Jul-Dec 2026 markets are 19.8 in 100; the limit set beforehand was 20. A pass by a hair. If the line is set on Jul-Dec instead, it is calmer: 4 false in 100 on Jan-Jun, 84 caught in 63 days, 32 days' delay.
- "Dead" here means 2021-25. Good means one year, 178 trades. If 2026 was luck, ATLAS is already dead and this is how long it takes to see it (see s-truth).
- The five accounts take the same trades; news days, the 7-day rule and the wait for a new eval are not modelled. Shuffled weeks of the same history, not new history.
- The winner cutoff hardly matters from 0 to 1R (caught 84 to 91 in 100); at 2R the alarm breaks (47 in 100, or 48 false).
- A slow fade over a half-year is noticed after about 86 trading days.

## Count
8 alarms x 2 settings + 4 policies x 2 horizons + 3 members = 27 as planned. Added later and marked: 7 rival policies (never replace; stop until recovery; LIT rule; ATLAS rule; $300 rule; both as coded; both with ATLAS), 8 cutoff checks, the fade and mix checks, 12 alarms set for a weaker ATLAS (section 5), the restart test.

Re-run (in `research/wave26/s-decay`): `detect.py`, `replay.py`, `robust.py`, `honest.py`, `restart.py`, `build_ref.py` take under a minute together. `money.py` takes 5 to 10 minutes a table:
section 2 `SEED0=100000 PART=8 N=2400 OUT=fresh.json POL=P0,P1,P2,P5,N0,W3,W5`; section 3 `SEEDED=1 SEED0=200000 PART=8 N=2000 OUT=today.json POL=P0,P5,W3,W5,L3` and `OUT=gate.json POL=P0,G0,G1`.
