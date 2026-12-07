# Drive-T (opening-drive ORB) honest re-test + product fit, 2026-12-07

Paper and research only. No live file, no live config and no shadow rule was changed.
All numbers are for 1 MNQ micro with costs in: 1.45 NQ points round trip, which is $2.90 ($1.90 commission plus about 2 ticks of slippage).
NQ 5-minute futures bars run 2021-10 to 2026-12-03. The first 60 sessions are warm-up, so "2021-25" really means 2022-2025.
The rules were committed before any check-period number was printed (commit c5823239c, `retest.py` docstring).

## Verdict in one line
**Drive-T base is real but thin. The S3 extras do not survive an honest re-pick. No prop product turns it into real money.**
- Base: PF 1.19 / 1.84 / 1.25 in Jan-Jun 2026 / Jul-Nov 2026 / 2021-25. That is about $300 a month per micro over 2021-25 and $360-950 a month in 2026.
- S3 extras: when they are picked on Jan-Jun only, the check periods fall back to base level (PF 1.17-1.38).
- Product fit: at most about $40 a month per Builder 25K. Only the Builder 50K (already used by Zlarior) reaches $70-190 a month.
- Shadow: base and S3 are already frozen in the paper shadow (tools/shadow, forward since 2026-12-04, run daily by `pc_report`). No new lane was added.

## 1. Re-test: pick on Jan-Jun 2026 only, then check Jul-Nov 2026 and 2021-25 untouched
The menu had 50 variants. 12 base variants: threshold 0.10-0.25 ATR x stop 0.4-0.8 ATR. 36 management variants: 6 skip rules x 3 break-even settings x pyramid on/off. 2 size variants: tier on/off. Each was picked by its Jan-Jun net $ with at least 1.5 trades a week.

| version | how chosen | trades/wk | Jan-Jun 26 PF / $ (pick) | Jul-Nov 26 PF / $ / $/mo / DD (check) | 2021-25 PF / $ / $/mo / DD (check) |
|---|---|---|---|---|---|
| Drive-T base (0.15 ATR drive, 0.6 ATR stop, out 15:55) | build1, round numbers | 2.5 | 1.19 / $2,030 | **1.84** / $4,713 / $948 / -$935 | **1.25** / $13,574 / $299 / -$3,095 |
| S3 as published (skip reversed + BE 1R + pyramid) | after seeing ALL periods | 2.0 | 1.64 / $4,527 | 1.45 / $2,362 / $475 / -$1,131 | 1.48 / $19,061 / $420 / -$2,276 |
| A1: base re-picked on Jan-Jun (0.20 / 0.8) | Jan-Jun only | 2.0 | 1.30 / $2,581 | 1.61 / $3,436 / $691 / -$1,151 | 1.26 / $11,164 / $246 / -$3,046 |
| A2: + management on Jan-Jun (skip retrace > 25% + pyramid) | Jan-Jun only | 1.6 | **2.19** / $6,078 | 1.34 / $1,634 / $329 / -$1,329 | **1.17** / $5,935 / $131 / -$2,876 |
| A3: + tier 2x (picked) | Jan-Jun only | 1.6 | 2.39 / $11,370 | 1.67 / $4,559 / $917 / -$1,557 | 1.17 / $9,429 / $208 / -$5,306 |
| B2: textbook base + management on Jan-Jun | Jan-Jun only | 1.9 | 1.91 / $5,533 | 1.22 / $1,041 / $209 / -$1,385 | 1.26 / $10,176 / $224 / -$3,540 |
| B3: + tier 2x (picked) | Jan-Jun only | 1.9 | 2.12 / $10,537 | 1.38 / $2,692 / $541 / -$1,925 | 1.24 / $14,008 / $308 / -$6,700 |

What this says, in plain words:
- An honest Jan-Jun pick chooses "skip if the drive already gave back more than 25%" plus the pyramid. It looks great on the pick period (PF 2.2), then drops to PF 1.2-1.3 on the untouched data. That is no better than the plain base.
- By year, A3 lost money in 2024 (-$2,461) and B3 lost in 2025 (-$706). Base and S3 made money every year from 2022 to 2026.
- S3's better checks come from its rules being chosen after seeing those same checks. The honest version of the same idea does not repeat them.
- S3's own components (the 35% retrace cut, BE at 1R) are not what a blind pick finds. Treat S3's extra $120 a month over base as **unproven**.

**Deflation** (`retest_out.json`):
- Selection null: the whole pick pipeline was run on 200 random-direction placebos (same days, same management). The real Jan-Jun pick beats it only at p 0.08 (path A) and p 0.06 (path B). In other words, picking the best of 50 on 26 weeks finds about this much in noise 6-8% of the time.
- Deflated Sharpe ratio (DSR), full history:

| N trials | spread of trial Sharpes | base | S3 |
|---|---|---|---|
| 50 (this run) | sd 0.018 | 0.90 | 0.99 |
| 450 (all Drive-family variants tried 12-04 to 12-07) | sd 0.018 | 0.83 | 0.98 |
| 450 | sd 0.03 | 0.50 | 0.85 |
| 450 | sd 0.05 | 0.05 | 0.29 |

  The bar is 0.95. A realistic spread across that wider family (other sessions, the scan cells) is around 0.03-0.05. On that basis **neither clears the bar**.
- Fat tail: dropping the best 10 trades leaves PF 1.10 for base and 1.18 for S3. The money comes from about 10-20 trend days.
- What survives: the sign is right in every period and every year, and the check-period-only t-stats are 1.5-1.8. It is a real but small edge, and it should not be sized up.

## 2. Product fit (MFFU rules, owner prices, `productfit.py`)
Setup: 2,000 eval paths x 90 sessions, and a 12-month life of eval, then funded, then re-buy, after fees. "all" uses the 2022-26 trade pool and "2026" uses the 2026 pool.
A Drive-T stop is about 196 points, or **about $390 per micro**. That one fact decides most of this section.

| account (price) | size | eval pass / fail % (all) | median sessions to pass | $/month after fees, all / 2026 | note |
|---|---|---|---|---|---|
| Builder 25K ($63) | 1 micro (DLL $600 caps it at 1) | base 39 / 58, S3 46 / 45 | 35-40 | base $26 / $37, S3 $36 / $50 | one stop = 39% of the $1k room |
| **Builder 50K ($91.80)** | 2 micros | base 39 / 57, S3 45 / 44 | 38-42 | base $69 / $163, S3 $93 / $187 | best fit, but the one-Builder-50K cap is taken by Zlarior |
| Builder 50K | 3 micros | base 38 / 61, S3 45 / 50 | 31-36 | base $75 / $162, S3 $105 / $191 | more size gives more blowups, not more money |
| Rapid EOD 25K ($97.20) | 1 micro | base 22 / 69, S3 22 / 59 | 42-48 | base $0 / $37, S3 $27 / $58 | the 30% best-day rule kills trend-day profits |
| Rapid EOD 50K ($165) | 1-2 micros | base 18-22 / 35-69, S3 14-22 / 21-58 | 42-64 | base $16-23 / $99, S3 $32-72 / $106-136 | FOMC days forced flat at 13:55 (news ban) |

- **A dedicated Rapid EOD 25K is the worst fit.** It is about $0-27 a month on all history, with pass odds near 1 in 5.
- **A dedicated Builder 25K** makes about $26-36 a month on all history and $37-50 on 2026, with a 45-58% chance the eval fails first. That is not worth a slot.
- The only product that pays is the Builder 50K at 2 micros: about $70-105 a month on all history and $160-190 on 2026, eval pass in about 40 sessions. Buying it would mean giving up the Zlarior/LIT Builder 50K, which earns far more. **So no product fits.** This confirms the 12-05 money_book finding.

**With LIT / ATLAS** (separate accounts; LIT at $500 risk, ATLAS at $250, Drive-T 1 micro):
- Collisions: 31% of Drive-T trades (193 of 618) are open at the same time as a LIT or ATLAS trade. 103 are on the same side and 90 on the opposite side. 79% fall on a day LIT or ATLAS also trades.
- The 90 opposite-side trades net only -$522 in total. Skipping them (no hedging across your own accounts) costs nothing.
- Daily P&L correlation with LIT+ATLAS is 0.00-0.03. It diversifies.

| book | 2026 $/month / max DD / worst day | 2021-25 $/month / max DD |
|---|---|---|
| LIT + ATLAS | $6,578 / -$2,699 / -$985 | $318 / -$23,189 |
| + Drive-T base, 1 micro | $7,347 / -$4,406 / -$1,303 | $564 / -$22,412 |
| + Drive-T S3, 1 micro | $7,284 / -$4,406 / -$1,273 | $681 / -$19,853 |

In 2026, Drive-T adds about $700-770 a month at 1 micro but deepens the combined drawdown by about $1.7k. Never run it inside the LIT/ATLAS account. It holds until 15:55 and would block their entries.

## 3. Paper shadow
`drive_base` and `drive_s3` are already frozen in `tools/shadow/strategies.json` (v1, forward start 2026-12-04). The daily run is `pc_report` -> `tools/shadow/run_daily.py` on the PC, so a forward record is already building.
- The replay test passes on current data (`python -X utf8 -m tests.test_shadow`, 5 OK).
- I did **not** add the Jan-Jun-picked variants (A3/B3). They failed their own checks and add nothing over base, and adding a lane would mean a v2 registry.
- What to watch: S3 is the bet that the extras are real. If S3 does not beat base by Jun 2027 (about 50 forward trades each), drop S3's extras.

## 4. One more ORB-family idea: the 15-minute drive (`idea_d15.py`, pre-registered, 6 variants)
Rule: at 09:45, go with the 09:30-09:45 move if it is at least the threshold x ATR, then exit at 15:55. The Jan-Jun pick was threshold 0.15 with a 0.4 ATR stop.

| period | trades/wk | PF | net $ | $/month | max DD |
|---|---|---|---|---|---|
| Jan-Jun 26 (pick) | 1.95 | 1.41 | $2,629 | $464 | -$2,339 |
| Jul-Nov 26 (check) | 2.31 | 1.35 | $2,910 | $585 | -$2,124 |
| 2021-25 (check) | 1.94 | 1.31 | $13,202 | $291 | -$3,168 |

**Rejected.**
- 75% of its trades (361 of 481) fall on Drive-T days, on the same side. It is the same trade 15 minutes earlier.
- On its own days it loses: PF 0.89 / 0.18 / 0.49, -$12.3k in total.
- The random-direction placebo gives p 0.22 for Jul-Nov, which fails the bar (2021-25 p 0.03).
- Lead only, untested: "enter Drive-T days at 09:45 with a tighter stop". It needs its own pre-registration and is not proven here.

## Files
`drivelib.py` (engine on the shadow's market loader; reproduces build1/S3 exactly: 618 / $20,317 and 488 / $25,949), `retest.py` + `retest_out.json`, `productfit.py` + `productfit_log.txt` + `productfit_out.json`, `idea_d15.py` + `idea_d15_out.txt`, `evaluator.py` (copy of strat/portfolio, MFFU rules 12-02), `live/trades_{lit,atlas}.csv`, and `trades_{base,s3,a3,b3}.csv` (1 micro, evaluator format).
Variants tried this session: 56 (50 re-test + 6 idea 4).
