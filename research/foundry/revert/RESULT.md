# Foundry lane REVERT (mean reversion + VWAP): 0 survivors of 10

**Plain words:** the 10 best-known published mean-reversion / VWAP rules, run exactly as their authors wrote them (no tuning),
all lose money on NQ over 2021-25. None passes the gauntlet. None comes close: no strategy is positive in all 4 periods,
every placebo p is 0.29 or worse (a coin-flip side does as well), and every deflated Sharpe is below 0.01 (0.95 needed).
Nothing here should go near LIT / ATLAS. Paper research only; nothing live changed.

- PREREG: `PREREG.md`, commit **b701e5b4** (committed before any run). Code: `strats.py` (rules), `run.py` (gauntlet).
- Variants: **30** (10 strategies x main + 2 neighbours). ES runs the 10 mains (no extra variants).
- Costs in: $1.90 per micro round trip + 1 tick every fill. $250 risk a trade, size follows the stop (1-40 micros), flat 15:55.
- Data: NQ 5m 2021-10..2026-12-17, ES 5m (exists only from 2025-04-14, so "ES 2021-25" = Apr-Dec 2025). 5m fills.
- Already rejected, NOT re-run (daily signals, new 1m data changes nothing): Connors RSI(2) (2026-12-07 RSI2_A/B, 11-17, 11-23),
  Connors 3-day high/low method (2026-12-07 PULL3_B).

## Numbers (main parameter set; $ at $250 risk a trade)
| # | Strategy (source) | trades/wk | 2021-25 PF / $ a month | 2026 H1 | 2026 Jul-Oct | Fresh Oct17-Dec17 | ES 2025 net | placebo side / time | DSR | 50K / 25K pass |
|---|---|---|---|---|---|---|---|---|---|---|
| S1 | VWAP 2-SD band fade | 4.05 | 0.72 / -995 | 0.71 / -916 | 0.57 / -1,476 | 1.5 / +1,287 | -8,047 | 0.97 / 0.93 | 0.000 | 9% / 17% |
| S2 | Opening gap full fill | 2.13 | 0.94 / -57 | 0.83 / -158 | 1.18 / +110 | 0.43 / -594 | -1,000 | 0.37 / 0.37 | 0.001 | 2% / 16% |
| S3 | Opening gap 50% fill | 2.13 | 0.76 / -178 | 0.58 / -321 | 1.4 / +133 | 0.42 / -461 | +105 | 0.59 / 0.69 | 0.000 | 0% / 1% |
| S4 | Bollinger Method III W-bottom / M-top | 3.83 | 0.94 / -108 | 0.87 / -227 | 1.1 / +164 | 1.48 / +963 | -2,726 | 0.83 / 0.46 | 0.005 | 16% / 25% |
| S5 | Overnight high/low fade at the open | 3.06 | 0.89 / -198 | 1.11 / +188 | 0.43 / -1,200 | 1.41 / +775 | -7,905 | 0.85 / 0.49 | 0.002 | 17% / 23% |
| S6 | Raschke Holy Grail | 2.37 | 0.68 / -470 | 1.08 / +92 | 1.05 / +65 | 1.73 / +918 | +5,287 | 0.53 / 0.79 | 0.001 | 8% / 14% |
| S7 | Raschke Turtle Soup | 0.27 | 0.4 / -152 | 0.58 / -116 | 1.1 / +20 | 0.0 / -360 | +1,332 | 0.86 / 0.70 | 0.000 | 0% / 3% |
| S8 | Raschke Turtle Soup Plus One | 0.11 | 0.32 / -43 | 10.05 / +93 | 0.0 / -417 | 0.58 / -44 | +450 | 0.97 / 0.90 | 0.000 | 0% / 0% |
| S9 | Raschke 80-20 | 0.65 | 0.79 / -127 | 0.0 / -680 | 0.55 / -145 | 0.0 / -172 | -244 | 0.41 / 0.53 | 0.004 | 11% / 11% |
| S10 | Prior-day close magnet | 1.44 | 0.99 / -5 | 0.6 / -235 | 2.58 / +673 | 0.23 / -1,354 | +706 | 0.30 / 0.29 | 0.009 | 9% / 26% |

Max drawdown 2021-25: S1 $55.5k, S6 $25.4k, S5 $12.0k, S9 $12.1k, S10 $10.2k, S3 $10.0k, S7 $9.5k, S2 $8.1k, S4 $7.1k, S8 $2.6k.
Neighbours (2021-25 net): every one of the 20 is negative too, so no "almost-right parameter" is hiding.
Correlation with live LIT / ATLAS days: all within -0.05..+0.05 (unrelated, but they also make no money).
Top-month share: not defined (every total is negative).

## The closest 3 and why they still fail
1. **S10 prior-day close magnet:** 2021-25 roughly flat (PF 0.99, -$5 a month) and great in Jul-Oct (PF 2.58), but loses 2026 H1
   (PF 0.60) and the fresh window (PF 0.23, -$1,354 a month). Placebo p 0.30 / 0.29: no better than random. 1.4 trades a week.
2. **S4 Bollinger Method III (W / M):** PF 0.94 / 0.87 / 1.10 / 1.48: loses 2021-25 and H1, ES loses -$2,726. Placebo 0.83 / 0.46.
3. **S6 Raschke Holy Grail:** positive in all three 2026 windows (PF 1.08 / 1.05 / 1.73) and on ES (+$5,287), but 2021-25 PF 0.68,
   -$23.7k (-$470 a month). The 2026 profit is the 2026 trend, not the rule (placebo 0.53 / 0.79).

## Re-tests on new data (pre-registered as such)
S1 VWAP 2-SD fade, S2 gap full fill, S5 overnight H/L fade were rejected before on NQ 5m; they are run here again only because
1-minute fills can change tight-stop fades. On 5m they fail even harder than before (S1 -$995 a month 2021-25). The 1m run on
the 1m bars that exist now (NQ 2025-12-29 onward) moves S1 by +$877 in the fresh window only; nowhere near enough.

## Re-run on the PC's 1-minute history (when data/nt_hist lands)
`python -X utf8 research/foundry/revert/run.py --fills 1m` -> `results_1m.json`, `run_1m.log` (signals from the same 5m bars,
fills / stops / targets on 1m bars from `data/nt_hist/<SYM>_1m.csv`, else `data/<SYM>_1m.csv`; 1m prices are aligned to the 5m
back-adjusted basis per roll segment; signals outside the 1m coverage are dropped, not faked). Same 30 variants.

## Honest limits
- Stop entries (Turtle Soup, 80-20, Holy Grail, Bollinger confirmation) fill at the next 5m open, not at the stop price; the 1m
  re-run fixes most of that.
- Day versions: Raschke's trailing stops and Connors' multi-day holds are replaced by flat 15:55 (MFFU: flat every day).
- Setups whose stop or target is already on the wrong side of the signal close are skipped (mechanical validity only).
- Eval odds bootstrap whole trading days (zero days included) from all periods, EOD trailing drawdown, no intraday breach check.
