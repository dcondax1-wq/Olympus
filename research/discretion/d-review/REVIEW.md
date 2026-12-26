# Trade review (d-review, night 12-23): every real trade, then the 5 biggest $ leaks

Research only. Nothing in engine/, live_model*.json, server.py or any account was touched. No account ids in this folder:
lanes use the nicknames the public `trades.json` already uses (z50k = Zlarior 50K, z25k2 = Zlarior 25K #2, atlas25f = ATLAS
funded, rapid25 / rapid2 = the Rapids, paper = the cloud's paper twin, journal = LIT replay).

Re-run: `python -X utf8 research/discretion/d-review/review.py` then `leaks.py` (2 s). Files: `trades_labeled.csv` (158 rows,
one per trade) and `review.json` (same, all fields): real fills, so both stay on the machine that runs it (.gitignore), `leaks.json` (every number below).

## What was reviewed

| Set | Trades | Source |
|---|---:|---|
| Live (real MFFU fills) | 36 lane-trades = 15 signals, Oct 28 - Dec 22 | `tools/web_public/trading/trades.json` (the nightly `tools/trading_export.py` file) |
| Paper (cloud twin of Zlarior) | 2 (Oct 19, Oct 27) | same file |
| LIT replay journal | 120, Jan 2 - Oct 14 2026 | `data/lit_journal.jsonl` |
| Owner hand closes with no ledger row | 11-30, 12-01 | `research/aegis/forensics/real_vs_booked_2026-12-01_09.json`, `research/aegis/livegap/LIVEGAP.md` |

Bars: TradingView NQ1! 1-minute (`data/NQ_1m.csv`), moved back to the live contract's price (minus 276.75 before the Dec 11 roll;
checked: the live fills land within 0-3 pts of the 1m open on quiet entries). For each trade: day type (where the 18:00-17:00
session closed in its range; **known only at the close**), VIX (prior close), news (`data/news/events.csv`), overnight range,
model entry (the 1m open of the entry minute) vs the fill, max favourable / adverse move (MFE / MAE in R), heat in the first
15 min, what happened after the exit (target or +2R the same day, how far past the stop first), and the plain stop/target
outcome with no breakeven or cut (`raw_first`).

Labels (in this order): **rule bug** (the trade broke a written rule) > **bad execution** (fill > 0.15R worse than the bar open,
or a hand close / moved stop) > **bad context** (a loss with VIX 19+ on a day trending against us, news within 30 min, or a 09:30
open-bar entry) > **good trade-bad luck** (a loss in normal context, or a breakeven that later ran to target) > **good trade-good result**.

## Label counts

| Label | Live | Paper | Replay | Real $ (live+paper, from the fills) |
|---|---:|---:|---:|---:|
| good trade-good result | 9 | 1 | 54 | +$4,123 |
| good trade-bad luck | 9 | 1 | 59 | -$2,371 |
| bad context | 11 | 0 | 7 | -$1,386 |
| bad execution | 6 | 0 | 0 (no fills) | -$130 |
| rule bug | 1 | 0 | 0 | -$18 |

Real total over the 38 rows: **+$1,060** from the fills (the dashboards booked +$1,043).

## Every real trade (one line per signal; $ = all lanes, from the fills)

| When (ET) | Setup | Lanes | Exit | $ | MFE / MAE (R) | Context (day type = hindsight) | After the stop | Label |
|---|---|---:|---|---:|---|---|---|---|
| 10-19 03:09 | LIT short (paper) | 1 | BE | -14 | 1.88 / 0.51 | two-sided, VIX 20.0 | | good-good |
| 10-27 06:12 | LIT short (paper) | 1 | STOP | -827 | 0.27 / 1.16 | trend up against us, VIX 18.4 | ran 5.9R past the stop | good-bad luck |
| 10-28 03:43 | LIT short | 1 | STOP | -437 | 0.95 / 1.04 | trend down WITH us, VIX 17.5 | stopped, then +2R (best 4.1R) | good-bad luck |
| 11-06 04:00 | ATLAS EMA short | 1 | STOP | -177 | 0.14 / 1.93 | two-sided, VIX 28.2 | | good-bad luck |
| 11-16 06:16 | LIT long | 1 | STOP | -130 | 0.39 / 1.40 | trend down against us, VIX 19.3 | | bad context |
| 11-17 08:20 | ATLAS EMA short | 1 | TARGET | +1,780 | 7.97 / 0.92 | two-sided, VIX 22.9 | | good-good |
| 11-18 04:50 | ATLAS MACD short | 1 | STOP | -127 | 0.33 / 1.06 | two-sided, VIX 25.5 | stopped, then target 07:43 | good-bad luck |
| 12-02 02:30 | ATLAS MACD long | 4 | TARGET | +2,368 | 8.5 / 0.70 | two-sided, VIX 19.1 | | good-good |
| 12-03 04:29 | LIT long | 2 | STOP | -424 | 0.69 / 1.47 | trend up WITH us, VIX 18.2 | stopped, then target 11:02 | good-bad luck |
| 12-04 10:15 | ATLAS S/R long | 5 | 4 hand closes + 1 moved stop | +100 | 1.47 / 0.77 | VIX 18.5 | target hit 11:37, stop never touched | bad execution / rule bug |
| 12-09 03:05 | ATLAS EMA short | 5 | STOP | -764 | 0.23 / 1.00 | trend up against us, VIX 21.8 | | bad context (1 lane bad execution: filled 7.75 pts worse) |
| 12-09 09:30 | ATLAS MACD short | 3 | STOP | -329 | 0.82 / 2.57 | trend up against us, VIX 21.8, open bar | then +2R | bad context |
| 12-15 03:50 | ATLAS EMA short | 3 | BE | -6 | 1.24 / 0.76 | VIX 24.6 | without BE: stop first | good-good |
| 12-15 06:25 | LIT long | 1 | BE | -6 | 1.10 / 0.29 | VIX 24.6 | without BE: stop first | good-good |
| 12-17 02:00 | ATLAS MACD short | 3 | STOP | -297 | 0.68 / 1.06 | trend up against us, VIX 23.8 | ran 17R past the stop | bad context |
| 12-21 03:20 | ATLAS MACD short | 3 | STOP | -296 | 0.38 / 1.29 | two-sided, VIX 17.4 | then +2R | good-bad luck |
| 12-22 04:10 | LIT long | 2 | STOP | -196 | 0.9 / 1.27 | two-sided, VIX 17.0 | | 25K: good-bad luck; 50K: bad execution (13.75 pts late) |

What the stops say: **every stop was where the rule puts it** (1 tick past the sweep; ATLAS stops = the replayed level, proven to the
tick for 12-09 in `research/aegis/autopsy/DEC9_AUTOPSY.md`). 5 of the 13 losing signals came back and paid +2R the same day after taking
the stop; 3 of them (11-18, 12-03, and 10-28 nearly) were "a second sweep took us out, then the idea worked". That is the 1-tick stop's
cost, not a misplaced stop (see leak 4).

What the breakevens say: all 4 live breakevens, and 26 of the 34 replay breakevens, would have hit the **stop first** without the
breakeven. The breakeven is saving money, not leaking it.

What execution says: entries vs the 1-minute open: $155 worse in total, $248 better (the 12-04 and 12-09 09:30 fills were better than
the open). **Execution is not a leak** except two fills: 12-22 50K 13.75 pts late (-$27) and 12-09 ATLAS funded 7.75 pts late (-$16).

## The 5 biggest $ leaks

| # | Leak | Real $ | Trades that show it | What a pro does differently | How to check it on history | Already tested? |
|---|---|---:|---|---|---|---|
| 1 | **Hand closes** on a running trade | **-$1,756** on 12-04 (net of all known hand closes: **-$120**) | 12-04 S/R long: 4 lanes closed by hand at +$16..+$57, 1 lane's stop moved and hit at -$18; the plan (stop never touched) paid **+$1,856** at 11:37. Offsetting: 11-30 MACD short closed +$180 where the plan stopped (+$306 vs plan), 12-01 EMA long closed +$1,330 where the plan made ~$0 | Writes the exit before the entry and never touches it; if he wants a manual rule, it is one fixed rule decided in advance | Log every hand close vs the plan's outcome (this table does it: 3 days, net -$120). A fixed "lock at +x R" rule IS checkable on all history | Yes: 1R scalp / profit lock / 2nd target all rejected (`docs/TESTED_AND_REJECTED.md`, rule-native layer): the plan beats fixed locks. So the only fix is discipline: don't hand-close |
| 2 | **One signal on 3-5 accounts** in a losing run | **-$1,330** extra (Dec 9-22, beyond 1 micro per signal); but **+$1,830** extra on Dec 2-4, net **+$889** over all | 12-09 EMA short on 5 lanes (-$764), 12-09 MACD (-$329), 12-17 MACD (-$297), 12-21 MACD (-$296) on 3 lanes each | Caps the **fleet** risk per signal (e.g. one signal may risk at most $X across all accounts, or at most 2 accounts per signal), because 5 copies = 1 bet, not 5 | AEGIS fleet engine (`research/quant/money/`): replay 2021-25 / 2026 halves with a per-signal fleet cap; report $/month, accounts lost in 40 days, eval pass speed | Not this one. Rejected nearby: fleet DAILY loss cap (12-02), cross-bot heat cap (12-08), more ATLAS accounts (12-15, fleet risk). A per-signal cap was flagged as missing on 12-10 and never tested |
| 3 | **ATLAS MACD shorts into the December rally** | **-$1,049** (4 signals, 10 lane-trades; the one MACD long made +$2,368) | 11-18, 12-09 09:30, 12-17, 12-21 | Would size down or skip shorts while NQ makes new highs | Done here on the MACD member's own trades (`research/second/md_best.json`): shorts are the BETTER side on history (2021-25 PF 1.19 vs longs 1.14; 2026 H1 4.93 vs 2.60). Shorts with NQ above its 20-day average: 2021-25 PF 1.23 (+$10.0k), 2026 H2 0.34 on 3 trades | Yes: trend filters rejected 12-11 (0 of 12), regime sizing rejected. **No fix: this is the market, not a rule mistake.** Do not build a short filter from 4 trades |
| 4 | **LIT stopped by a second sweep, then the idea worked** | **-$861** live (10-28, 12-03 x2); replay: 26 of 53 LIT stops ran +2R the same day (those 26 cost -$10.6k in the replay) | 10-28 short (+4.1R after), 12-03 long (target 11:02) | Waits for the second sweep, or uses a wider "beyond the session extreme" stop | Re-entry after a stop, wider stop cap, wait-for-displacement: all on history | Yes, all three rejected (re-entry 12-11 PF ~0, wider stop 11-27, displacement 12-07). This is the price of the 1-tick stop; the same journal makes +$48.7k net with it |
| 5 | **The books record the model's $, not the fill** (a reporting bug that feeds sizing) | direct: **-$26** (12-22 50K booked -$86, real about -$112); via sizing: **-$106.40** (12-03, a 2nd micro from a book that lagged, LIVEGAP "unproven"); 12-01 book was **$1,330** behind the real balance | 12-22 50K LIT, 12-09 MACD (booked -$155 each; fill to stop about -$97..-$120, the dashboard shows -1.64R), 12-03 LIT size | One truth: the broker's fills and cash; sizing reads the broker, never the model book | Compare booked vs fill-based $ per trade (`usd_booked` vs `usd_real_est` in the CSV: 4 rows differ by >$15) and replay the sizer on both books (`research/aegis/livegap/sizing_brief.py`) | Proposed in LIVEGAP 12-10 ("take the profit from fresh NinjaTrader cash when it is higher"), owner yes/no, **not built** |

Smaller, for completeness: context. Replay trades with VIX 19+ on a day that trended against us: 9 trades, -$2,128 (everything else
is positive). But the day type is only known at the close, and 40 VIX / market filters were rejected 12-21. It describes the losses; you
can't filter on it.

## Rule bugs found (reported, not fixed)

1. **Fake exit prices in the live ledger.** The ATLAS rows (and the 12-22 50K LIT row) carry exit prices off the 0.25 tick
   (26512.69, 27884.05...). They are worked back from the booked model $, not a fill. The R on the dashboard then uses the lane's own
   entry with the model's $, so the numbers are mixed: 12-09 09:30 MACD shows -1.64R / -$155 where the fill-to-stop is about -$97.
   Where: `tools/trading_export.py` / `tools/live_trades.py` take `x` from the ledger; the PC books the model exit (`engine/account_b.py`
   `_close`, per DEC9_AUTOPSY section 1). Sizing reads the same book (LIVEGAP section 2).
2. **12-04 ATLAS funded "STOP (MOVED)".** The S/R stop was moved during the trade and hit at -0.12R, while the rule's stop was never
   touched and the target filled at 11:37. No rule moves an S/R stop except breakeven. Hand or bot? The record doesn't say: check the
   PC's 12-04 `fills.jsonl` / `thoughts.jsonl`.
3. **12-22 LIT: same signal, two fills 14.25 pts apart.** The 25K #2 filled at 27,912.75 (0.5 under the 04:10 open), the 50K at 27,927.00
   (13.75 over), so the 50K risked less per point but booked the same $. Check the PC's 12-22 order log (late send or market vs limit
   on the 50K).

## Honest bottom line

- Most of the money lost since Oct 28 was **good trades in a bad market** (labels "bad luck" + "bad context" = -$3,757 real) that the
  repo already tested filters for and couldn't fix without cutting the 2026 winners.
- The leaks we **can** fix are human and plumbing: hand closes (-$1,756 on one day), the per-signal fleet size (-$1,330 in the losing
  run, never tested as a cap), and the model-vs-fill book (a sizing risk).
- Next checkable step: test a per-signal fleet cap in the AEGIS fleet engine (leak 2). It is the only one of the five with no test yet.
