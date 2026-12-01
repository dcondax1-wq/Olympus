# Owner targets (12-01): fixed 2 / 2.5 / 3 / 4R exits and two owner-style locks: RESULT

**Verdict: NO. 0 of 29 pass. Keep every target as it is (LIT and all three ATLAS members).**
Pre-registered in `DESIGN.md` (commit 72c0cef8e, pushed before any number). Code: `lit_run.py`, `atlas_run.py`,
`evidence.py`, `verdict.py`; numbers: `lit_results.json`, `atlas_results.json`, `evidence.json`, `verdict.json`. Paper only.

**Plain answer to "get your targets right":** the far targets cost money on the trades that turn around. They make
much more on the trades that keep going. In 2026, ATLAS trades that reached +3R and then came back to <= +0.5R cost
$18,060 (12 trades, at $500 a trade). The trades that went past +3R to the far target made $49,940 above +3R (28 trades).
Taking profit sooner, or locking it in, gives up more than it saves in Jan-Jun 2026, and in most rows also in Jul-Nov and 2021-25.

## How it was tested
- The live simulators for each member (EMA `second_ema.simulate`, MACD `second_md.sim_x`, S/R `second_sr._walk`, LIT
  `lit_edge.manage` on the live `lit_final` run). Each research copy with no rule was checked against live first:
  EMA 0 of 651, MACD 0 of 2,631 candidates, S/R 0 of 379, LIT 0 of 638 trades differ. Entries never change: same trades in
  every row.
- Data: NQ1! 1m and 5m. **The bars end 2026-11-27 13:10 ET.** The owner's 11-30 and 12-01 trades are not in the data.
- Costs: ATLAS uses $1.90 a micro, entry 12 ticks, market and stop exits 10 ticks, targets as limits. LIT adds 1 tick on
  entry and on non-target exits. A stress run adds 1 more tick on each side and gives the same ranking.
- Pick on Jan-Jun 2026. Check on Jul-Nov 27 2026 and on 2021-25. Holm over all 29 variants.
- Account models: 25K = the combined ATLAS book on the Builder 25K. Funded 25K pays out first at $1,350 profit.
  Zlarior 50K = LIT at the owner's sizing (two_week room_f 0.4 to session 80).

## 1. Live-era evidence: MFE before the exit (backtest twin, Sep 1 to Nov 27 2026, $500 a trade for ATLAS, LIT at its size)
| bot (trades Sep-Nov) | reached +2R | of those ended <= +0.5R (cost vs exiting at 2R) | ran past 2R (made above 2R) | reached +3R | ended <= +0.5R (cost vs 3R) | ran past 3R (made above 3R) |
|---|---:|---|---|---:|---|---|
| ATLAS EMA (21) | 10 | 4 (-$3,942) | 5 (+$7,718) | 8 | 3 (-$4,454) | 4 (+$5,433) |
| ATLAS MACD (15) | 5 | 2 (-$2,255) | 3 (+$3,489) | 3 | 1 (-$1,253) | 1 (+$2,500) |
| ATLAS S/R (12) | 6 | 0 (its target is 2R) | 0 | 0 | - | - |
| **ATLAS all (48)** | 21 | **6 (-$6,197)** | **8 (+$11,207)** | 11 | **4 (-$5,706)** | **5 (+$7,933)** |
| LIT (29) | 10 | 2 (-$489) | 8 (+$6,340) | 8 | 1 (-$313) | 7 (+$4,162) |
| ATLAS all, all of 2026 (196) | 82 | 18 (-$19,020) | 32 (+$64,826) | 46 | 12 (-$18,060) | 28 (+$49,940) |
| ATLAS all, 2021-25 (1,227) | 348 | 131 (-$153,232) | 98 (+$205,426) | 162 | 65 (-$107,242) | 88 (+$158,636) |

- The owner's complaint is real. Since Sep 1, these EMA trades reached +2.8R or more and then ended at breakeven: 09-04 (3.3R),
  09-25 (2.8R), 10-13 (6.6R) and 11-13 (3.1R). MACD on 09-18 reached 4.2R and finished at +0.5R.
- The far target still pays for them. These trades ran all the way to the target: EMA 10-20 (+5.8R), 11-17 (+6.9R) and
  11-20 (+6.7R), and MACD 10-27 (+8R). In the live era, capping ATLAS at 3R would have made **$1,055 less**. Capping at
  2R would have made **$4,646 less**. Capping LIT at 3R would have made $3,849 less.
- (Full per-trade list in `evidence.json`; +2.5R / +4R columns too.)

## 2. The sweep ($ per month at a fixed size; live in the first row of each bot)
| bot / rule | Jan-Jun 2026 (pick) | Jul-Nov 2026 | 2021-25 | eval 2-week pass H1 / H2 | funded 25K paid in 3 mo (H1 / H2) | verdict |
|---|---:|---:|---:|---|---|---|
| **ATLAS all, live** | **$7,705** | **$3,459** | -$1,514 | 25K 57.1 / 40.4% | 97% / 39%, $1,754 / $473, 1st payout ~21 sessions | - |
| all 2R / 2.5R / 3R / 4R | $2,837 / 3,221 / 3,812 / 4,390 | $1,481 / 1,964 / 2,422 / 2,627 | -$2.3k to -$2.5k | 26-41 / 15-33% | 59-80% / 26-91%, $448-588 / $60-432 | NO |
| all lock +1.5R at +3R | $6,352 | $2,968 | -$1,832 | 48.7 / 40.4% | 92% / 63%, $1,270 / $445 | NO |
| all EMA20 exit after +2.5R | $5,435 | $2,620 | -$2,265 | 51.3 / 35.4% | 100% / 26%, $1,357 / $368 | NO |
| **EMA live** | **$2,506** | **$2,338** | -$1,106 | | | - |
| EMA 2R / 2.5R / 3R / 4R | $553 / 1,349 / 1,701 / 1,280 | $1,023 / 1,454 / 1,828 / 1,895 | -$1.4k to -$1.7k | | | NO |
| EMA lock +1.5R at +3R | $2,455 | $2,289 | -$1,177 | 54.6 / 40.4% | | NO |
| EMA EMA20 exit after +2.5R (Jan-Jun pick) | $2,792 | $2,110 | -$1,441 | 62.2 / 38.4% | 100% / 26% | NO |
| **MACD live** | **$3,343** | **$591** | -$183 | | | - |
| MACD 2R / 2.5R / 3R / 4R | $429 / 601 / 1,011 / 1,654 | -$71 / -97 / 91 / 305 | -$443 to -$654 | | | NO |
| MACD lock +1.5R at +3R | $2,042 | $149 | -$430 | | | NO |
| MACD EMA20 exit after +2.5R | $787 | -$19 | -$598 | | | NO |
| **S/R live (2R)** | **$1,856** | **$529** | -$226 | | | - |
| S/R 2.5R / 3R / 4R | $1,270 / 1,101 / 1,456 | $607 / 503 / 426 | -$197 / -343 / -255 | | | NO |
| S/R lock, EMA20 exit | same as live: its 2R target is hit before +2.5R | | | | | NO |
| **LIT live** | **$5,456** | **$1,714** | -$85 | 50K 42.9 / 33.3% | | - |
| LIT 2R / 2.5R / 3R / 4R | $1,773 / 2,174 / 2,562 / 3,045 | $603 / 970 / 1,186 / 1,326 | $11 / 43 / 298 / 166 | 30-40 / 14-33% | | NO |
| LIT lock +1.5R at +3R | $4,928 | $1,790 | $66 | 44.5 / 32.3% (eval $ -$6.9k H1) | | NO |
| LIT EMA20 exit after +2.5R | $4,652 | $1,659 | -$81 | 28.6 / 29.3% | | NO |

Trades per week do not change in any row (EMA 2.3 / 1.7, MACD 1.1 / 1.0, S/R 1.1 / 1.0, LIT 3.1 / 2.2 a week in H1 / H2).
After Holm, every p is 1.0. The best raw p is LIT 3R at 0.066, and that variant loses $2,894 a month in Jan-Jun.

## Plain words
- **Fixed 2-4R targets lose everywhere in 2026.** All three ATLAS members together make $7,705 a month in Jan-Jun now.
  With a 3R target they make $3,812, and $2,422 instead of $3,459 in Jul-Nov. ATLAS's money comes from a few 5-8R days, and
  a fixed target cuts those days off.
- **The owner-style locks come closest, but still lose.** "+1.5R once +3R" costs ATLAS $1,353 a month in Jan-Jun and $491 a
  month in Jul-Nov. The reason is that ATLAS trades often dip back to +1.5R before they run on to the target. On EMA alone
  the lock is about even ($2,455 vs $2,506, $2,289 vs $2,338). The "EMA20 close" exit is the only rule that wins Jan-Jun for
  one member: EMA +$286 a month. It then loses Jul-Nov (-$228) and 2021-25 (-$335).
- **Payout speed:** the faster payout only shows up in Jul-Nov. There, a closer target (EMA 4R, all 4R) makes days more even
  for the 50% consistency rule, and the funded 25K pays within 3 months more often (39% -> 91-100%). The $ paid in 3 months
  barely moves ($473 -> $432-569). In Jan-Jun the same rules pay less and later ($1,754 -> $588-1,216).
  So there is no real payout gain.
- **LIT:** fixed targets cost $2,400-3,700 a month in Jan-Jun. The only rule that helps 2021-25 is 3R (+$383 a month there),
  and it costs $2,894 a month in Jan-Jun and $528 a month in Jul-Nov. The lock costs $6,900 on the Jan-Jun 50K eval path.

## The owner's two trades (not in data/; worked out from his numbers)
| trade | live rule | 2R / 2.5R / 3R / 4R target | lock +1.5R at +3R | EMA20 exit after +2.5R |
|---|---|---|---|---|
| 11-30 MACD short 27,127, stop 27,166.75 (39.75 pts), ran ~+6.2R, then full stop | -1R | +2 / +2.5 / +3 / +4R | +1.5R | about +2-4R (bar unknown) |
| 12-01 long 27,176.25, stop 27,112.50 (63.75 pts), target 4.4R, owner out ~+2.6R | (his hand close +2.6R) | +2 / +2.5R; 3R (27,367.50) / 4R (27,431.25) only if touched, else as live | not armed | about +2R (bar unknown) |
These two days would have gone well with an early exit. But the same rules over all 196 ATLAS trades in 2026 make $1.4-4.9k a
month less. Two good days for a rule are what a fair coin gives. They are not proof.

## Card for the owner
None. No yes/no change to send. If he wants to act on his feeling, the honest card is **"no, keep the far targets"**.
In 2026 the reversals cost ~$18k and the runners paid ~$50k above +3R.
