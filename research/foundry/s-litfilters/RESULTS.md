# s-litfilters RESULTS: where live LIT's edge comes from, and whether the market-study rules add to it

Research only (trading OFF; engine/ and live_model*.json untouched). PREREG a3556d40 (committed before any filter result).
Re-run: `python -X utf8 research/foundry/s-litfilters/run.py` (~10 s, cached candidates) -> results.json.
Base = live LIT (`tools/lit_final.run(live_model.json lit)`), 2021-11-08 .. 2026-12-22, live size, costs in ($1.90 RT,
+1 tick entry, 2-tick stop exits). Spans: H1 2026 Jan-Jun (pick) | H2 Jul 1-Oct 16 (check) | FRESH Oct 17-Dec 22 | 2021-25.
Sanity: 130 trades in 2026 to Dec 3, the same count as the AEGIS baseline.

## Verdict in one line
**No m-study rule passes the LIT rule.** They are RTH rules, and 2026 LIT trades almost only in London: 105 of 134 trades
(+$34,364 of +$39,472) enter 02:00-08:00 ET; only 10 enter after 10:00. The edge sits in four entry filters: the 1m CISD
confirmation, displacement, the inducement gate and the sweep depth.

## Live LIT (the line to beat)
| Span | Trades | /wk | PF | Net | $/month | Max DD | 2-wk pass / fail | 60-session pass |
|---|---|---|---|---|---|---|---|---|
| H1 Jan-Jun | 80 | 3.1 | 4.56 | +$31,640 | +$5,191 | -$2,247 | 32.8% / 2.5% | 82.5% |
| H2 Jul-Oct 16 | 40 | 2.6 | 2.82 | +$9,739 | +$2,622 | -$1,466 | 17.4% / 0% | 100% |
| FRESH Oct 17-Dec 22 | 14 | 1.5 | 0.01 | -$1,907 | -$852 | -$1,907 | 0% / 0% | - |
| 2021-25 | 512 | 2.4 | 0.96 | -$3,802 | -$74 | -$22,141 | 5.8% / 14.0% | 27.7% |

Latest losing run in the replay: **10 losers in a row, Nov 10 - Dec 21** (every FRESH trade but one lost).

## Part A - leave-one-out (remove one live filter, re-run the engine; $ change vs live)
| Live filter removed | H1 | H2 | FRESH | 2021-25 | Trades H1/H2 | Reading |
|---|---|---|---|---|---|---|
| cisd1m (1m CISD confirm) | -$15,583 | -$3,491 | -$2,532 | -$3,639 | 94/49 | **carries edge** (biggest; every span) |
| disp 0.8 ATR | -$6,573 | -$11,161 | +$5,693 | -$12,370 | 99/56 | **carries edge** (H1, H2, 2021-25; FRESH the other way) |
| idm_a inducement gate | -$4,716 | -$2,625 | -$1,439 | -$1,160 | 89/49 | **carries edge** (every span) |
| depth 0.5 ATR | -$1,969 | -$1,042 | -$4 | -$5,388 | 85/41 | **carries edge** (every span) |
| monday rule | -$2,177 | -$308 | -$469 | +$3,566 | 85/42 | 2026 only (2021-25 opposite) |
| be_r (breakeven at 1R) | -$3,376 | -$1,901 | -$479 | +$13,147 | 80/40 | 2026 only (2021-25 opposite, big) |
| window 02:00-15:30 | -$5,584 | +$890 | -$603 | -$9,809 | 83/46 | mixed (H2 disagrees) |
| max 1 trade/day | -$5,063 | +$2,354 | -$1 | -$6,181 | 99/50 | mixed (H2 disagrees) |
| max_rr 8R bank | +$4,116 | -$2,337 | $0 | +$8,343 | 80/40 | mixed (H1 + 2021-25 better without it) |
| t_check 15-min cut | -$619 | -$435 | -$219 | -$252 | 80/40 | noise (small, but same sign everywhere) |
| wk_stop | +$1,399 | -$238 | $0 | -$869 | 80/40 | noise |
| min/max stop 8-80 | -$623 | $0 | +$987 | -$4,371 | 83/40 | noise in 2026 |
| min_rr 1.5 | +$408 | +$125 | $0 | +$1,515 | 82/41 | noise |
| wait 6 bars | -$1 | -$147 | -$242 | -$9,014 | 82/41 | noise in 2026 (matters in 2021-25) |
| be_off +1.25 | -$493 | -$105 | -$20 | +$331 | 80/40 | noise |

## Part B - m-study rules as extra LIT filters (pre-registered; PASS = net $ and PF >= live in H1 AND H2)
| Variant | H1 n / PF / net | H2 n / PF / net | FRESH n / PF / net | 2021-25 n / PF / net | Of the 10-loss run, skipped | LIT rule |
|---|---|---|---|---|---|---|
| LIVE | 80 / 4.56 / +$31,640 | 40 / 2.82 / +$9,739 | 14 / 0.01 / -$1,907 | 512 / 0.96 / -$3,802 | - | - |
| R3 no fade into an open-drive | identical | identical | identical | 507 / 0.96 / -$3,978 | 0 | NO-OP in 2026 |
| R5 no 12:00-14:00 setups | 79 / 4.45 / +$30,727 | 38 / 2.73 / +$9,242 | identical | 491 / 0.96 / -$4,499 | 0 | **NO** (worse both halves) |
| R6 not after 1.1 ADR used (RTH) | identical | identical | identical | 497 / 0.95 / -$5,262 | 0 | NO-OP in 2026 |
| R6g 1.1x full-session range (mine) | 78 / 4.56 / +$30,881 | identical | identical | 488 / 0.94 / -$5,646 | 0 | **NO** |
| C1 only VIX-high + 0.05-0.10 ADR poke | 6 / 1.43 / +$340 | 0 trades | 3 / 0.00 / -$366 | 41 / 2.45 / +$7,244 | 8 | **NO** (kills 93% of trades) |
| ALL3 (R3+R5+R6) | 79 / 4.45 / +$30,727 | 38 / 2.73 / +$9,242 | identical | 480 / 0.94 / -$6,101 | 0 | **NO** |
| ALL3g (+R6g) | 77 / 4.46 / +$29,968 | 38 / 2.73 / +$9,242 | identical | 472 / 0.94 / -$6,461 | 0 | **NO** |
| ALL4 (ALL3+C1) | 6 / 1.43 / +$340 | 0 trades | 3 / 0.00 / -$366 | 40 / 2.61 / +$7,546 | 8 | **NO** |

$/month H1 / H2: live +$5,191 / +$2,622; R5 & ALL3 +$5,041 / +$2,488; ALL3g +$4,917 / +$2,488. 2-week eval pass H1: live
32.8%, R5 30.3%, ALL3g 29.4% (fail 2.5% all). The 4 lunch trades LIT took in 2026 made +$2,327: cutting them costs money.

## What it means (plain)
- LIT is not "a sweep". The sweep is the trigger; the money comes from the **1m confirmation candle (CISD)**, a **strong
  displacement**, an **inducement taken first** and a **deep enough sweep**. Remove any one and both 2026 halves lose money.
- The m-study rules are about New York hours. LIT works London. They can't help LIT, and the one that fires (lunch) cuts
  winners.
- C1 (VIX-high + small poke) looks good on 2021-25 (PF 2.45, 41 trades) but takes 6 trades in H1 and none in H2: dead for 2026.
- None of the rules would have skipped the Nov 10 - Dec 21 losing run (only C1, by skipping almost everything).
- Side note, not tested as a change (would need its own pre-registration): removing the displacement filter would have
  turned FRESH from -$1,907 into +$3,786, but it costs -$11,161 in H2 and -$12,370 in 2021-25. Not a candidate.

Nothing changes live without the owner. No yes/no card needed: nothing passed.
