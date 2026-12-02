# Strategy-learn 2026-12-02: how LIT and the ATLAS members really make their money (research only, nothing live changed)

Data: futures only (`data/` NQ 1m / 5m / 1d, VIX daily), 2021-11 .. 2026-11-30 (LIT engine bars end 2026-11-27, last LIT trade
in data 2026-11-16). Costs in (`engine/costs.py`). LIT at the live LIT size; ATLAS members at $500 risk a trade.
Trades = the live configs re-walked by the repo's identity-checked research copies (LIT: 0 of 638 exits differ from the stored
live run; MACD breakeven numbers reproduce `research/atlas/macd-be-2026-11-30` exactly). Rebuild:
`python -X utf8 research/strategy-learn-2026-12-02/run.py` (~25 s) then `hub.py` -> `strategies.json` (hub page data).
"Hindsight" columns use the day's own close: they explain, they cannot be traded.

## 1. The money per strategy
| Strategy | 2026 Jan-Jun $/mo (PF) | 2026 Jul-Nov $/mo (PF) | 2021-25 $/mo (PF) | Trades/wk | Win % (2026) |
|---|---|---|---|---|---|
| LIT | **$5,456** (4.74) | $1,698 (2.41) | -$85 (0.96) | 2.2-3.1 | 23-32% |
| EMA | $2,506 (1.98) | $2,316 (2.48) | -$1,100 (0.73) | 1.7-2.6 | 20-28% |
| MACD | $3,343 (3.21) | $480 (1.35) | -$182 (0.94) | 1.0-1.6 | 27-38% |
| S/R | $1,856 (3.32) | $438 (1.41) | -$225 (0.90) | 1.0-1.5 | 46-66% |
| ATLAS total | $7,705 (2.58) | $3,234 (1.81) | -$1,507 (0.83) | 3.7-5.6 | 33-36% |

All four make their money in 2026; in a 2021-25-like market every one is flat to losing (known: bad-case 2026-11-24).

## 2. When they make it (pre-trade facts; per-trade $, 2026 vs 2021-25)
- **The 03:00 ET hour is the engine of ATLAS.** ATLAS entries at 03:00-03:59: +$31.4k / +$11.5k / +$15.1k (Jan-Jun / Jul-Nov /
  2021-25); every other ATLAS hour together loses -$92k in 2021-25. EMA 03:00: 27 + 11 trades, +$19.96k / +$6.9k / +$14.2k.
  MACD 03:00: +$11.4k / +$4.6k / +$0.9k. (Size-up at 03:00 already tested: nearest miss, rejected 2026-11-18.)
- **EMA 04:00-04:59 loses in all three spans** (-$699 / -$2,012 / -$5,590; 15 / 7 / 112 trades). Post-hoc lead only (found by
  looking at 2026): needs a pre-registered test (pick Jan-Jun, check Jul-Nov + 2021-25, eval pass, Holm) before anyone acts.
  Nearby windows were rejected before (dead hours 05:30-07:00, 2026-11-24).
- **S/R: 10:00 ET wins in every span** (+$6.9k / +$1.0k / +$9.4k); 09:00 and 11:00 lose in 2021-25 (11:00 skip rejected 11-24, p 0.25).
- **LIT: London 02:00-08:00 = 100 of 127 trades in 2026**, $359 a trade; the 02:00 hour is +$9.9k / +$5.2k in 2026 but -$10.7k in
  2021-25 (skip rejected 11-24: costs $10.1k / $5.2k in 2026).
- **VIX band:** MACD lives in VIX 15-20 (2026 38 trades $753 each, 2021-25 PF 1.31); ATLAS loses at VIX < 15 in both spans
  (2026 15 trades PF 0.21, 2021-25 333 trades PF 0.64) but the VIX < 15 skip was rejected (2026-11-18: post-hoc, $ knife edge).
  LIT is best at VIX 25+ (PF 22 / 2.4).
- **Trend vs range (10-day efficiency ratio), weekday, gap:** no bucket that is bad in both 2026 and 2021-25 for LIT; gaps barely
  matter (most trades are before 09:30). S/R likes a mid gap (0.25-0.75%) *against* it: 2026 $494 a trade, 2021-25 PF 1.32.
- **Hindsight (not tradable):** the money is made on trend days *with* the trade: ATLAS $1,016 a trade (2026) / $456 (2021-25);
  trend days *against* the trade lose -$206 / -$453. Chop days are fine for LIT (2026 $547 a trade).

## 3. The 8R runners vs the stop-outs (all years)
| | LIT runners (5R+ target) | LIT full stops | ATLAS runners | ATLAS full stops |
|---|---|---|---|---|
| Trades | 24 (avg +$2,884) | 269 (avg -$421) | 90 (avg +$3,388) | 755 (avg -$598) |
| Minutes to +1R (median) | 13 | never (0.7% got there) | 8 | 21% got there |
| Heat before +1R (median) | **0.17R** | 1.16R | **0.33R** | 1.14R |
| Before 09:30 ET | 100% (21 London) | 87% | 96% (83 London) | 66% |
| Trend day with the trade (hindsight) | 21% | 10% | 48% | 14% |

Runners go our way at once (little heat, +1R inside ~10 minutes), in London, on days that trend our way. Stop-outs take 1R+ of
heat early. The pre-trade facts (VIX, 20-day trend, regime) look the same for runners and losers: no entry filter hides here.

## 4. Do winners come back to entry before 8R? (the breakeven question; today's -$680)
Of the target winners, share that came back to the breakeven stop (entry + 1.25 pts) after first reaching +xR:
| | after +1R | after +2R | after +3R | after +5R |
|---|---|---|---|---|
| MACD (no BE live, 46 winners) | **26%** | 14% | 5% | 0% |
| S/R (2R target, 141 winners) | 25% | - | - | - |
| ATLAS all | 18% | 4% | 2% | 0% |
LIT / EMA already move to BE at +1R, so their winners by definition did not come back.
Once MACD is +1R, 54% of those trades still end at the full stop, which is why a BE feels right; but the winners it kills are
the 8R ones. Breakeven grid by each strategy's own simulator ($ a month, Jan-Jun / Jul-Nov / 2021-25):
| Rule | LIT | EMA | MACD | S/R* |
|---|---|---|---|---|
| no BE | $4,838 / $1,339 / $169 | $1,795 / $1,146 / -$1,146 | **$3,343 / $480 / -$182 (live)** | **$1,856 / $438 / -$225 (live)** |
| BE at +0.5R | $3,076 / $36 / -$531 | $923 / $900 / -$1,369 | $2,293 / $115 / -$461 | $1,121 / $175 / -$273 |
| BE at +1R | **$5,456 / $1,698 / -$85 (live)** | **$2,506 / $2,316 / -$1,100 (live)** | $1,967 / -$39 / -$29 | $985 / $504 / -$279 |
| BE at +2R | $4,748 / $1,506 / $40 | $2,697 / $1,710 / -$1,067 | $1,659 / $657 / $58 | - |
| BE at +3R | $4,717 / $1,479 / $208 | $2,545 / $1,430 / -$1,038 | $2,222 / $574 / $24 | - |
\* S/R by a 1m path replay (approximate). MACD over 2021-26 with BE at +1R: 28 winners cut (-$53.4k) vs 104 losers saved
(+$50.2k) = -$3.2k, and -$1,376 a month in Jan-Jun 2026. **Already tested and rejected for MACD** (docs/TESTED_AND_REJECTED.md,
2026-11-30, 0 of 6 BE / lock rules pass), LIT BE variants rejected (stops-targets-time 11-24, adv management). The live
rules are already the best rows in 2026 for LIT, EMA and MACD. Today's trade was one of the ~1 in 4 MACD 8R winners that dips
back to entry after +1R: a hand BE there costs the full 8R (~$680 on the funded at its size).

## 5. Losing streaks and recoveries
| | Max losers in a row (2026 H1 / H2 / 2021-25) | Worst streak $ (2026) | Median recovery from a $500+ dip (2026) | Longest 2026 recovery | Now (to Nov 30) |
|---|---|---|---|---|---|
| LIT | 12 / 7 / 25 | -$1,858 | 10-13 sessions | 22 sessions (Feb 16 - Mar 18, -$2,247) | -$875 since Oct 23 (26 sessions: longest of 2026, shallow) |
| EMA | 16 / 7 / 52 | -$4,764 | 16-17 | 56 (Jan 8 - Mar 27, -$4,764) | at a high (Nov 20) |
| MACD | 5 / 4 / 17 | -$3,107 | 21-71 | 71 (Jul 20 - Oct 27) | -$2,126 since Nov 10 (14 sessions); today's +8R (~+$3.4k at $500 risk) more than pays it back |
| S/R | 2 / 6 / 11 | -$2,760 | 14-47 | 47 (Aug 7 - Oct 13) | -$458 since Nov 11 |
| ATLAS total | 7 / 6 / 25 | -$2,424 | 4-6 | 43 (Aug 7 - Oct 7, -$5,367) | -$1,003 since Nov 27 |
With a 20-30% win rate, 7-12 losers in a row is normal in a GOOD year (12 for LIT in Jan-Jun 2026, its best half).

## 6. Live vs backtest since go-live (Oct 19 - Nov 30)
- Backtest twin over the live window: LIT 7 trades -$875 (1 small winner: a cold patch, inside the normal streaks above);
  EMA 10 trades +$5,716; MACD 7 trades +$708; S/R 6 trades -$61; ATLAS total +$6,363 at $500 risk.
- Where the bot traded, live = twin within a few $ (fills within $4, `research/missed-audit-2026-12-01`; 50K balance -$786 vs twin
  -$858 at LIT size to Nov 23, `research/livegap/LIVEGAP.json`). The gap is operations, not the strategy: misses Nov 1 - Dec 1 left
  -$659 on the table and dodged +$1,447 of losers (PC off Nov 9-15, torn state file, not armed); all fixed or in landing.
- Hands vs bot (owner closes, from the board / audits; approximate): Nov 30 LIT hand close ~+$1,260 where the twin later stopped
  (~+$1.5k for the hands); Dec 1 EMA hand close +$1,330 (twin result not in data yet); Dec 2 MACD funded BE $0 vs the bot's 8R
  (-$680). Too few to judge; the 5-year numbers say a habit of BE on MACD costs more than it saves.

## For the lead
- Nothing to change live. One post-hoc lead worth a proper pre-registered test: **EMA skip 04:00-04:59 ET** (bad in all 3 spans).
- Hub page can read `strategies.json` (per strategy: plain, money, hours best/worst with the 2021-25 check, regime tables,
  streaks + "now", runner profile, revisit, BE grid, since go-live). No account ids or names in it.
