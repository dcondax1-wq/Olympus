# Weird days, live vs backtest, "need more" (night-weird, 2026-12-07)

Owner 2026-12-06: "We have been having weird days, we need more." Research only: nothing live, no sizing, no arming, no strategy change.

## Short answer

| Question | Answer |
|---|---|
| Did the bots trade like the backtest? | Yes when they were on and nobody touched them. The code check passes (live loop = backtest, 120/120 trades). |
| Where did money leak (Nov 1 - Dec 4)? | **$3,708 leaked**, almost all from hands on the trades and accounts that were not trading. Top: Dec 4 hand closes, **-$1,745**. |
| Were the days really weird? | **Yes, the market was.** Days were about twice as wide as normal (a 1-in-30 or rarer stretch). The bots' results were **not** unusual. |
| Is LIT broken? | No proof of that. 7 trades for -4.1R is a bad 5 weeks: about 1 five-week stretch in 6 since 2021 was as bad or worse. It is unusual only next to the hot 2026 it was tuned on. |
| Something new that adds trades? | **No survivor.** I tested 2 new ideas (8 versions, set before the run). Both failed the July-November check. Nothing goes to the owner. |

## 1. Live vs backtest, Nov 1 - Dec 4 2026

How I checked: I ran the backtest twin (tools/livegap.py: LIT = engine/lit.run_x with the live params; ATLAS = engine/second.run, the 3 live
members, one position) on the futures bars. Those are TradingView NQ1! plus the PC's NinjaTrader MNQ bars, and the Dec 4 bars were
pulled from the PC tonight with `tools/data_pull.py --latest`. I matched the twin against the PC's own trade log
(data/pc_days 12-03 / 12-04), the weekly review (tools/web_public/nq/week_review.json), the leak ledger (research/leaks/ledger.json)
and trades.json. `python -X utf8 -m tests.test_lit_live --quick` reports OK: day-end replay 120/120 identical, 489 intraday polls with
0 differences, and the paper LiveBot routes 1/1.

### Every twin trade and what the accounts did

| Day | Twin (backtest) | What live did | $ live minus twin | Why |
|---|---|---|---|---|
| Nov 3 | LIT long 15:39, +0.2R | 50K not armed (re-armed by hand that evening) | -$54 | not armed |
| Nov 6 | ATLAS EMA short, stop | ATLAS 25K -$169 vs -$173 | +$4 | fills |
| Nov 10-13 | 7 trades (LIT 2, ATLAS 5): 6 stops + 1 breakeven | **none: PC bot OFF Nov 9 15:55 -> Nov 15 20:39** | +$1,307 | missed, but they were losers (luck) |
| Nov 16 | LIT long, stop | 50K -$129.40 vs -$129.41 | $0 | match |
| Nov 17 | ATLAS EMA short, target +6.9R | +$1,792 vs +$1,788 | +$4 | match |
| Nov 18 | ATLAS MACD short, stop | -$113 vs -$117 | +$4 | match |
| Nov 20 | ATLAS EMA short, target +6.6R | +$514 vs +$512; Rapid size 0 by its 30% best-day rule | +$2 | match / by design |
| Nov 27 | ATLAS S/R long, target +2R | Rapid +$304 (match); **ATLAS funded + 25K #2 not sent: STARTUP DISARMED** | **-$605** | platform |
| Nov 30 | ATLAS MACD short 02:10, stop -1R | owner closed by hand in profit: 50K ~+$900, funded / 25K #2 ~+$180 each | +$1,814 | hand close (luck) |
| Dec 1 | ATLAS EMA long 03:00, breakeven | owner closed by hand: +$662 / +$333 / +$335 | +$1,302 | hand close (luck) |
| Dec 1 | LIT long 09:04, stop -1R | 50K + 25K #2 already in the ATLAS trade (one position, by rule); Rapid took it, -$102 = twin | $0 | by rule |
| Dec 2 | ATLAS MACD long 02:30, target +8R | 50K +$1,016, 25K #2 +$339, Rapid +$340 (match); **ATLAS funded: stop dragged to breakeven by hand, -$1** | **-$675** | hand move |
| Dec 2 | LIT long 05:34, +0.0R | blocked by the open ATLAS trade (by rule) | $0 | by rule |
| Dec 3 | LIT long 04:29, stop | 50K -$212.80 vs -$211.80, 25K #2 -$212.80 | -$1 | match |
| Dec 4 | ATLAS S/R long 10:15, **target hit 11:37, +2R** | owner closed 4 accounts by hand at 11:06 (+$61 / +$29 / +$20 / +$18) and moved the funded stop at 10:47 (-$16); **Rapid 50K #3: order acknowledged, 0 filled** | **-$1,745** and **-$582** | hand close; platform |

Dec 4 twin $ uses each account's real entry fill (26,944.50-26,948.50; these fills were 8-12 points *better* than the model's 26,956.25).
5 accounts would have made $1,856 at the target and they booked $111. The Rapid #3 figure is 2 micros at the model entry.

### Leaks ranked by $ (money lost vs the backtest)

| # | Leak | Day | $ |
|---|---|---|---|
| 1 | Hand closes + hand-moved stop on the ATLAS S/R winner (5 accounts) | Dec 4 | **-$1,745** |
| 2 | ATLAS funded: stop dragged to breakeven, then the trade ran to +8R | Dec 2 | **-$675** |
| 3 | STARTUP DISARMED: ATLAS funded + 25K #2 missed a +2R S/R trade | Nov 27 | **-$605** |
| 4 | Rapid 50K #3: entry acknowledged, never filled (the account is not in accounts.json yet) | Dec 4 | **-$582** |
| 5 | 50K not armed at the 15:39 LIT signal | Nov 3 | -$54 |
| 6 | Late entry fills on ATLAS 25K (11-15 ticks, 3-4 s after the bar open) | Nov 6-20 | -$47 |
| | **Total leaked** | | **-$3,708** |
| | Luck the other way: bot off on 7 losers (+$1,307), hand closes Nov 30 / Dec 1 (+$3,116), fills / exits (+$96) | | **+$4,519** |

**What this means:** live ended about **$800 ahead** of the backtest, but only by luck. Hand interventions alone made +$3,116 on
Nov 30 / Dec 1 and lost -$2,420 on Dec 2 / Dec 4, a net of about +$700 from 5 days. That is too few to call it skill. The backtest says
holding pays: target hits are 12% of LIT trades but 88% of the winning $, and both lost hand-closes (Dec 2, Dec 4) were trades that
went on to the target. The process leaks with no luck in them (PC off Nov 9-15, STARTUP DISARMED, the unfilled Rapid #3 order) are
fixable without any strategy change. The bot OFF week skipped 7 losers this time; the next time it could skip a +8R winner.

Notes: Rapid #3's 0-fill has no cause in the PC log yet ("fill not reported yet", then nothing). It needs a look at the PC
(NinjaTrader order states for the account ending ...4). Hand-close $ are NinjaTrader's realized figures where the PC had them
(engine/hand_truth.py). The Nov 30 / Dec 1 numbers come from the leak ledger.

## 2. Were the days weird? (NQ RTH 09:30-16:00, Nov 2 - Dec 4 = 23 full days, vs 2021-25 and 2026 Jan-Oct)

| Measure | Recent 5 weeks | Normal 2021-25 | Normal 2026 Jan-Oct | How unusual |
|---|---|---|---|---|
| RTH range (median, % of price) | **1.99%** | 1.21% | 1.28% | 83rd-86th percentile; a 23-day average this high: p 0.03 (2021-25), p < 0.01 (2026) |
| Overnight range (18:00-09:30) | **1.98%** | 0.78% | 1.13% | 91st-95th percentile; p < 0.01 |
| Days wider than 2% | **48%** | 16.5% | 14.4% | about 3x normal |
| VXN (Nasdaq VIX) close | **30.5** | 22.0 | 23.8 | 96th percentile vs 2026 |
| Trend days (closed in the outer 30% of the range) | 35% | 27% | 22% | not significant on 23 days |
| Reversal days (close near the open) | 26% | 17% | 19% | not significant |
| Gap at the open | median -0.04% | +0.03% | +0.06% | normal |

**Verdict: the market really was abnormal.** It was a wide, fast, high-VXN market. Nov 5, 19, 20 and 25 each moved 4-6% in a session,
and Sunday Nov 22 to Monday rallied about 5% overnight. Day *shape* (trend vs reversal) and gaps were normal. It was the *size*
that was not.

**What it did to the bots (R = 1 unit of planned risk):**

| Bot | Recent 25 sessions | Normal 25 sessions | How unusual |
|---|---|---|---|
| LIT | **7 trades, -4.1R** (about -$890 at the 50K twin sizes) | 12 trades, +1.1R (2021-25 + 2026); +11.4R in 2026 alone | Trades: 5th percentile (fewer setups). Result: 16% of all 5-week windows since 2021 were this bad or worse, but only 1% of 2026 windows |
| ATLAS (3 members, one position) | **16 trades, +19.2R** | +2.9R (all years), +16.3R (2026) | Normal to good (57th-89th percentile) |

Honest reading: **LIT's last 5 weeks are within its normal 2021-25 variance, but they are the worst of 2026**, and LIT found fewer setups
than usual (1.4 a week vs the 2-4 rule). The run of 9 LIT trades since Oct 27 came to -6.1R, which happened in about 1.4% of 9-trade runs
since 2021. That window was chosen *because* it looks bad, so treat it as a warning, not proof. A wide, high-VXN market is
not a known LIT killer: in the past LIT made +0.33R a trade when prior-day VXN was above 30 (78 trades, PF 2.0), and +0.33R a trade
after 5 wide days (62 trades, PF 1.8). Only 6 LIT trades in 2026 came above VXN 30 (-0.35R a trade), which is too few to say anything.
ATLAS did well in the same weather. This matches the 12-04 anatomy: nothing in the market facts separates LIT's losers from luck.
Skip rules by VIX / VXN / range / news are already rejected (docs/TESTED_AND_REJECTED.md, 12-02 context edge + intermarket).

## 3. "Need more": new ideas, full protocol

First I checked docs/TESTED_AND_REJECTED.md. Every idea named in the brief is already rejected, so I did not redo any of them: a second LIT
window (Asia 18-02, 12-02 re-check), all-hours LIT / ATLAS (11-24 notime, dead hours), re-entry after a stopped sweep (11-22 lane D,
11-25 more trades), 2 trades a day, stacking, and loosened gates. So I pre-registered 2 NEW stand-alone ideas aimed at exactly these
wide days and committed them before any run (commit 0d960a7f2, 4 versions each). I ran them through the factory (pick on 2026 Jan-Jun,
check on Jul-Nov plus 2021-25, $250 risk, costs in, MFFU evals, direction-flip placebo, Holm):

| Idea | Picked version | Jan-Jun | Jul-Nov | 2021-25 | Trades/week | Verdict |
|---|---|---|---|---|---|---|
| bigday_failed_extension: the day after a very wide day, fade a failed push past its high/low | g 1.8, target = mid | -$242 (2 trades) | -$430 (2) | -$2,473, PF 0.30 | 0.1 | **NO** |
| wide_overnight_mid_revert: after a wide overnight, fade the close back through 09:30 toward the overnight middle | k 0.9, target = mid | +$1,325, PF 7.0 (5) | **-$887, PF 0.41 (9)** | +$3,830, PF 2.78 (32) | 0.2-0.4 | **NO** (loses the check half; Holm p 0.17; far under 2/week) |

**No survivor, so there is no proposal for the owner.** Both are logged in docs/TESTED_AND_REJECTED.md. Cards:
research/factory/{bigday_failed_extension,wide_overnight_mid_revert}/CARD.md, batch research/factory/_batch/weird-2026-12-07.md.

## What would actually add $ (no strategy change, for the lead / owner)
1. **Hands off open trades** (owner habit, his call): the 2 hand moves that cost money cost $2,420 this period, and the windfalls were
   luck. Optional bot-side idea for the lead: a phone confirm before a hand close that shows "the backtest holds: targets = 88% of the
   win $".
2. **Rapid 50K #3 0-fill on Dec 4** (bot fix, lead): find why NinjaTrader acknowledged and never filled the entry. Add the account
   to accounts.json.
3. **Bot uptime**: the Nov 9-15 OFF week and the Nov 27 STARTUP DISARMED are now guarded (hang guard, auto-resume, f80204f). Keep the
   weekly review's "Bot = backtest" line as the check.

## Files
- Scripts (re-runnable from the repo root): research/handoff/2026-12-07/weird/twins.py (Oct 27 -> now twins), twins_all.py (2021 ->),
  days.py (daily range / VXN table), perf.py (bots' 25-session windows vs history).
- Dec 4 bars come from `python -X utf8 tools/data_pull.py --latest`. The data/ CSVs were not committed here; the nightly pull lands them.
