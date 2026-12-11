**Verdict: REJECT. None of the 10 pre-registered skip rules passes, so the London EMA member stays as it is.**
**Why it loses:** the bad trades look like the good ones at entry. 4 in 5 trades lose, and 1 in 5 hits a ~5-6R target that pays for them. In the last 12 months that was 85 losers for -$28,624 against 20 targets for +$49,813.
**Last 12 months (Dec 1 2025 - Dec 9 2026):** 107 trades, 2.0 a week, PF 1.78, +$22,363 (+$1,765/month), max DD -$9,150 at $500 risk and the backtest cost. At the measured cost: PF 2.20, +$28,077.
**Dec 9 03:05 short (-$522 at $500 risk; -$764 real on 5 accounts):** a valid trade with no warning sign. It shorted after one big 1.56-ATR flush bar, got +0.39R at best, then drifted back to the stop in 50 min. The 15m MACD was still up, but that sign is also present in 86% of the winners.
**Not pre-registered:** entries in the 03:00 hour made +$24,621 in the 12 months, and entries from 04:00 to 09:30 made -$2,258 (2021-25: +$14,238 vs -$70,677). This fails the rule check (04-09h made +$5,117 in Jul-Dec), so it is a paper-shadow idea only.
**2021-25 is still a loss:** -$56,439 (PF 0.73) at the backtest cost and -$8,803 (PF 0.95) at the measured cost. The biggest losers there are tiny-stop trades where the cost of 37 micros turns a "$500" stop into -$958.

# WAVE 1211 lane atlas-ema: why ATLAS's London EMA pullback loses, trade by trade

Pre-registered in `DESIGN.md` (commit e2d30adf, before any per-trade result). Code: `ledger.py` (every trade + the shared
feature set), `analyze.py` (causes, rules, placebo, evals, bar-by-bar), `loser_lines.py` (one line per loser + the
post-hoc hour split). Data: `data/NQ_5m.csv` (TradingView NQ1!, 2021-11-01 .. 2026-12-03) + the PC's MNQ 5m pack bars Dec
3-9 appended (276 overlap bars, offset -0.03 pts, sd 0.31). The Dec 9 VIX (21.83) is backed out of the live trade's own
target, because `data/` VIX ends Dec 3. The ledger reproduces the AEGIS scorecard per year to the dollar (2022-2025, 2026 to
Dec 3 +$27,270), and the Dec 9 trade to the tick (03:05 short, stop 26,519, target 26,325.25).
Size: $500 risk a trade (live usd500: floor(500 / (stop pts x $2)) micros, 1-40). Costs: **bt** = engine/costs.py ATLAS
(12 ticks in / 10 out + $1.90); **meas** = the measured +4.9 ticks in / LIT's 2-tick exit + $1.90.

## 1. The member, every span (live rules)

| span | trades | /week | win % | PF bt / meas | net $ bt / meas | $/month bt | max DD bt | 25K eval (bt, $250 risk) | 50K eval (bt, $500 risk) |
|---|---|---|---|---|---|---|---|---|---|
| 12 months (Dec 1 25 - Dec 9 26) | 107 | 2.01 | 20.6 | 1.78 / 2.20 | +22,363 / +28,077 | +1,765 | -9,150 | pass 24% / fail 8% in 10 d; 53% / 32% in 30 d; median 12 d | 27% / 10%; 49% / 43%; median 9 d |
| 2026 H1 (pick half) | 60 | 2.34 | 20.0 | 1.98 / 2.45 | +15,276 / +18,437 | +2,506 | -4,764 | 34% / 11%; 68% / 29%; 11 d | 38% / 13%; 62% / 35%; 8 d |
| 2026 Jul 1 - Dec 9 | 38 | 1.64 | 26.3 | 2.32 / 2.78 | +11,472 / +13,067 | +2,077 | -2,791 | 21% / 1%; 49% / 17%; 13.5 d | 23% / 3%; 45% / 37%; 10 d |
| 2021-25 | 550 | 2.55 | 10.0 | 0.73 / 0.95 | -56,439 / -8,803 | -1,100 | -60,411 | 15% / 36%; 20% / 79%; 6 d | 16% / 40%; 20% / 79%; 5 d |

"Win %" counts $ > 0. A breakeven exit loses its costs, so it counts as a loser.

## 2. What a loss actually is (last 12 months, 85 losers, -$28,624)

| kind of loser | trades | $ (bt) | what happened |
|---|---|---|---|
| breakeven scratch | 41 | -3,693 | Reached +1R (median +1.45R, 11 of them +3R or more), came back to the BE stop, and paid only costs |
| never worked | 24 | -13,273 | Best excursion under +0.3R. Stopped within 3 bars in 45% of all stops |
| turned before +1R | 20 | -11,658 | Went +0.3 to +0.99R, then reversed to the full stop |
| **winners** | 20 targets + 2 flat | +49,813 + 1,173 | Median target hit at 5.6R (the VIX band); 13 of the 20 went past +5R |

The real money is lost in the 44 full stops (-$24,931) and won by 20 targets. That is the design: about 1 trade in 5 pays
about +$2.5k, and each full stop costs about -$570. More target hits do not explain 2026 vs 2021-25 by themselves (target share
26-30% in 2026, 7-14% in 2021-25), and neither does a single filter (section 3).

## 3. The pre-registered causes vs the winners (base rates)

A flag explains losses only if it is clearly more common among the losers than among the winners.

| flag at entry (DESIGN.md 3) | in losers / winners, 12 months | ratio | Fisher p | in losers / winners, 2021-25 | ratio | p |
|---|---|---|---|---|---|---|
| into a level < 1R | 28% / 32% | 0.89 | 0.73 | 35% / 56% | 0.62 | 1.00 |
| against the daily trend | 32% / 23% | 1.40 | 0.29 | 28% / 35% | 0.80 | 0.90 |
| against the 1h trend | 0 / 0 | - | - | 0 / 0 | - | - (the entry rule already rules it out) |
| chase > 1 ATR past EMA50 | 35% / 36% | 0.97 | 0.64 | 39% / 60% | 0.65 | 1.00 |
| stop < 1.5 x 5m ATR | 35% / 32% | 1.11 | 0.48 | **29% / 13%** | **2.25** | **0.006** |
| 5m ADX < 20 | 45% / 45% | 0.98 | 0.62 | 43% / 38% | 1.13 | 0.28 |
| VIX < 15 | 11% / 0% | - | 0.11 | 25% / 24% | 1.06 | 0.48 |
| news within 30 min | 1 trade | - | - | 6 trades, all losers | - | 0.53 |

In the last 12 months **no flag separates losers from winners**. Only one flag does in 2021-25: the noise stop (stop under 1.5
5m ATR). It is a cost effect, not a signal effect. At the backtest cost a 6.8-pt stop carries 37 micros, and 20 ticks of
slippage x 37 micros adds $370 to a $500 stop. All 10 of the biggest 2021-25 losers are 6.8-9.5-pt stops at -$816 to
-$958 (`LOSERS20.md`). Skipping these trades was already rejected (small stops, 12-10), and it is rejected again here
(K5, ATR-relative): it costs -$6,708 in 2026 H1.

The primary-cause tags in `ledger.csv.gz` / `LOSERS_12MO.md` describe each trade honestly. They do not prove a cause.
Every loser of the 12 months has its own line, with what happened bar-wise and every sign at entry, in `LOSERS_12MO.md`.
The 20 biggest 12-month losers and the 10 biggest of 2021-25 are read bar by bar (in R, no raw prices) in `LOSERS20.md`.
What reading them shows:
- 16 of the 20 biggest 12-month losers entered at **04:00-08:59**, not in the 03:00 hour.
- Most are small stops (8.8-31 pts), so they carry many micros and pay a big cost share.
- 14 of the 20 are "noise stop" trades: stopped in 1-6 bars after the stop sat inside one 5m ATR of the entry.
- Several shorted or bought straight after a large CISD bar, then gave it back (the Dec 9 pattern).

## 4. Pre-registered skip rules (picked on 2026 H1 only, bt cost; H2 = Jul 1-Dec 9)

| rule | trades removed H1 / H2 / 21-25 | H1 net (PF), live +15,276 (1.98) | H2 net bt / meas, live +11,472 / +13,067 | 2021-25 net bt / meas, live -56,439 / -8,803 | H1 eligible | placebo p / Holm |
|---|---|---|---|---|---|---|
| K1 into_level | 20 / 9 / 205 | +12,094 (PF 2.06) | +7,213 / +8,609 | -67,563 / -31,765 | no | 0.996 / 1.0 |
| K2 vs_daily | 18 / 12 / 155 | +9,570 (PF 1.91) | +10,438 / +11,563 | -46,161 / -10,814 | no | 0.6106 / 1.0 |
| K3 vs_1h | 0 / 0 / 0 | +15,276 (PF 1.98) | +11,472 / +13,067 | -56,439 / -8,803 | no | 1.0 / 1.0 |
| K4 chase | 24 / 13 / 227 | +10,743 (PF 2.12) | +8,792 / +10,072 | -65,445 / -31,545 | no | 0.9942 / 1.0 |
| K5 noise_stop | 20 / 14 / 149 | +8,568 (PF 2.0) | +6,076 / +6,753 | -15,693 / +12,180 | no | 0.0112 / 0.112 |
| K6 macd15 against | 48 / 28 / 440 | -1,566 (PF 0.47) | +124 / +366 | -13,915 / -6,224 | no | 0.6952 / 1.0 |
| K7 rsi1h exhausted | 5 / 4 / 49 | +13,678 (PF 1.91) | +9,564 / +10,978 | -53,218 / -9,897 | no | 0.6534 / 1.0 |
| K8 1h stack not with | 21 / 8 / 173 | +9,453 (PF 1.94) | +11,094 / +12,404 | -49,505 / -15,746 | no | 0.7796 / 1.0 |
| K9 vwap against | 19 / 11 / 145 | +7,195 (PF 1.7) | +7,151 / +8,204 | -31,912 / +805 | no | 0.2256 / 1.0 |
| K10 quiet london | 10 / 3 / 235 | +7,795 (PF 1.54) | +12,141 / +13,509 | -42,484 / -17,919 | no | 0.7614 / 1.0 |

**0 of 10 is eligible.** Every rule lowers H1 net $, so there is no pick. Every 2026 skip throws away at least one 5-8R target.
10 variants were counted; Holm over 10.

## 5. Post-hoc lead (NOT pre-registered: I saw it while reading the hour table after the rules had failed)

Split by entry hour (bt cost; meas in brackets):

| span | 03:00-03:59 entries: n, net $, target % | 04:00-09:30 entries: n, net $, target % |
|---|---|---|
| 12 months | 43, **+24,621** (+26,465), 28% | 64, **-2,258** (+1,611), 12.5% |
| 2026 H1 | 27, +19,961, 30% | 33, -4,685, 9% |
| 2026 Jul-Dec 9 | 13, +6,355, 31% | 25, **+5,117**, 20% |
| 2022 / 2023 / 2024 / 2025 | -206 / +19,381 / -14,357 / +7,561 | -23,025 / -17,480 / -14,086 / -16,103 |
| 2021-25 | 196, +14,238 (+29,587), 14% | 354, **-70,677** (-38,390), 7% |

The later-hour trades lose in 2022, 2023, 2024, 2025 and 2026 H1. Removing them beats random removal of the same number
of trades: p 0.002 in 2021-25 and 0.005 in 2026 (x ~6 for the possible hour cut-offs, so about 0.01-0.03). "03:00 hour
only" would have run:

| span | trades/wk | PF | net $ | $/month | max DD | 25K pass / fail in 30 d | 50K pass / fail in 30 d |
|---|---|---|---|---|---|---|---|
| 12 months | 0.81 | 3.64 | +24,621 | +1,944 | -3,129 | 45% / 4% | 48% / 4% |
| 2026 Jul-Dec 9 | 0.56 | 3.14 | +6,355 | +1,151 | -1,279 | 24% / 0% | 24% / 0% |
| 2021-25 | 0.91 | 1.21 | +14,238 | +278 | -16,439 | 16% / 30% | 22% / 33% |

Under the brief's rules this is still a **rejection**:
- It is post-hoc.
- It fails the H2 check (Jul-Dec 2026 earns $5,117 less).
- It is from the same family as the rejected "dead hours" (11-24) and "London pause before 08:00" ideas.
- It cuts trades to 0.8 a week, against the owner's "trade more".

What it does say: the member's edge sits in the first London hour. The 04:00-09:30 trades have been break-even or worse in 5 of 7
half-year/year spans. Proposal: a **paper shadow tag only**. Log every EMA trade as 03h / later from Dec 10, and re-test
pre-registered after 40 new later-hour trades (about 6 months). No live change.

## 6. Dec 9 03:05 short, read bar by bar (in R from entry; `LOSERS20.md` method)
- 02:00-02:55: price rallied +1.1R against the 1h downtrend, up into the 5m EMA50, and swept the 02:10 swing high.
- 03:00: one 1.56-ATR down bar (the CISD) took price from -0.77R straight to the entry. The short went in at the 03:05
  open, AFTER the whole flush bar.
- 03:05-03:25: best +0.39R. 03:30-03:55: back up, stop hit on the 03:55 bar (11 bars).
- At entry: VIX 21.8, ADX5 23, stop 2.0 x ATR (not a noise stop), room to the overnight low 1.24R, 1h and daily trend down.
  15m MACD hist +0.31 was against the short (K6), but that sign is true in 79% of all trades (86% of the winners) and K6 loses everything.
- Verdict: a valid strategy loss, the same as the AEGIS autopsy. Nothing at entry flagged it that does not also flag the winners.
  It did enter in the first London hour (the good hour, section 5).

## Files
`DESIGN.md`, `ledger.py`, `analyze.py`, `loser_lines.py`, `ledger.csv.gz` (648 trades, shared feature columns + cause),
`results.json`, `posthoc_hour.json`, `posthoc_03h_stats.json`, `LOSERS_12MO.md`, `LOSERS20.md`, `summary.json`.
Nothing here touches the bot, `live_model*.json` or `second_model.json`.
