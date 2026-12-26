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
Money to him minus eval fees over a half-year (126 trading days), 1,000 runs each. "Do nothing" keeps replacing lost accounts.

| Market | Do nothing | Alarm, then stop buying | Alarm, then pause ATLAS |
|---|---|---|---|
| ATLAS already dead | -$292 ($859 of fees) | **+$322** ($120 of fees) | +$125 |
| Dies after 40 days | $2,402 | **$2,740** | $2,244 |
| Turns bad (-0.2R) now | -$1,304 | **-$106** | -$117 |
| Turns bad after 40 days | $977 | **$1,579** | $1,438 |
| Still good, like Jan-Jun 2026 | $17,191 | $17,153 | $16,563 |
| Still good, like Jul-Dec 2026 | $6,745 | $6,744 | $6,610 |
| Half as good | $2,404 | $2,448 | $1,727 |

Why pausing loses: an account you already own can lose nothing more than itself, and it can still pay. New evals are what cost money.
In a dead market "do nothing" buys and loses about 11 accounts in a half-year.

**By the rule written first:** "stop buying" passes over a half-year and FAILS over a full year, because in a half-as-good market never starting again costs $1,466 against $761 to $2,801 saved.
Pausing, pausing until paper recovers, and trading 1 contract all fail. So an alarm must never be a permanent stop.

## 3. Found on the way: today's buy gate watches the wrong bot
`engine/buy_gate.py` (display only, off by default) says stop when **LIT's** last 40 trades are under 0R, and starts again when a LIT paper eval passes. LIT is paused; from Jan 5 only ATLAS may trade.
LIT's last 40 still add up to +23R, after its long losing run.
Every rule started from its real reading on Dec 22 (added after the first results, 600 runs each, saved against doing nothing):

| Market | Gate on LIT (as coded) | **Same gate on ATLAS** | $300-under-the-best rule | Win-share alarm |
|---|---|---|---|---|
| ATLAS dead: half-year / year | $205 / $329 | **$565 / $1,054** | $413 / $977 | $637 / $1,127 |
| ATLAS bad: half-year / year | $461 / $1,108 | **$1,102 / $2,674** | $922 / $2,499 | $1,218 / $2,793 |
| Good, like Jan-Jun: half-year / year | -$1 / $0 | -$11 / -$39 | $0 / -$25 | -$102 / -$70 |
| Good, like Jul-Dec: half-year / year | -$3 / -$45 | +$3 / -$157 | +$1 / -$72 | -$35 / -$341 |
| Half as good: half-year / year | +$6 / -$169 | +$18 / -$1,035 | +$31 / -$548 | -$49 / -$1,485 |

My win-share alarm is NOT clearly better in $ than the rule already in the code. It notices sooner, but it also stops more often. So: keep the simple rule, point it at ATLAS, use the alarm as the early warning.
"Never replace an account" (no alarm at all) also saves the fees, but costs $1,496 in a half-year like Jan-Jun and $466 in one like Jul-Dec.

### Yes / no card for the owner
> **Point the "stop buying evals" light at ATLAS instead of LIT?** It says stop when ATLAS's last 40 trades add up to less than 0R, and OK again when paper trades recover. It only shows a light: it never buys, trades or
> blocks anything. If ATLAS stops working it saves about $565 in a half-year (tested; today's LIT light: about $205). In a good market it costs about $0 to $160 a year; in a half-as-good one about $1,000 a year.
> Today it would say OK (+32R).

## 4. The other way to stop working: worse fills
11 real ATLAS signals since Nov 6 matched to the same signal in the rules: middle difference +0.02R a trade, average -0.15R (one trade closed far from its plan). No leak. 6 pairs show a 0.25R leak, 34 are needed for 0.1R.
The bot took 11 of the 23 signals the rules gave in those weeks; this test does not say why the other 12 were not taken (off, paused, blocked).

## What this can not tell
- **It can not see "half as good".** At half of 2026's edge it rings in 82 of 100 half-years. A ring means "not like 2026 any more", not "makes nothing".
- False alarms in Jul-Dec 2026 markets are 19.8 in 100; the limit set beforehand was 20. A pass by a hair. If the line is set on Jul-Dec instead, it is calmer: 4 false in 100 on Jan-Jun, 84 caught in 63 days, 32 days' delay.
- "Dead" here means 2021-25. Good means one year, 178 trades. If 2026 was luck, ATLAS is already dead and this is how long it takes to see it (see s-truth).
- The five accounts take the same trades; news days, the 7-day rule and the wait for a new eval are not modelled. Shuffled weeks of the same history, not new history.
- The winner cutoff hardly matters from 0 to 1R (caught 84 to 91 in 100); at 2R the alarm breaks (47 in 100, or 48 false).
- A slow fade over a half-year is noticed after about 86 trading days.

## Count
8 alarms x 2 settings + 4 policies x 2 horizons + 3 members = 27 as planned. Added later and marked: 5 rival policies (never replace; stop until recovery; LIT gate; ATLAS gate; $300 rule), 8 cutoff checks, the fade and mix checks.

Re-run: `cd research/wave26/s-decay; python3 -X utf8 detect.py; python3 -X utf8 replay.py; python3 -X utf8 robust.py; python3 -X utf8 money.py` (5 minutes), rivals `OUT=rivals.json POL=P0,P1,P5,N0,W3,W5`, section 3 `SEEDED=1 N=600 OUT=today.json POL=P0,P5,W3,W5,L3`, then `build_ref.py`.
